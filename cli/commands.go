// SPDX-License-Identifier: AGPL-3.0-or-later

// Everyday commands: logs, start, stop, restart, setup-code and reset-password.
package main

import (
	"errors"
	"fmt"
	"strconv"
	"strings"
)

// openInstallation parses the options of a command without arguments and finds the installation
func openInstallation(name string, args []string) (installation, error) {
	flags, dir := newFlags(name, name+" [--dir DIR]")
	if err := parseNoArgs(flags, args); err != nil {
		return installation{}, err
	}
	return findInstallation(*dir)
}

func runLogs(args []string) error {
	flags, dir := newFlags("logs", "logs [--tail N] [--no-follow] [api|wallet|db]")
	tail := flags.Int("tail", 100, "number of last lines to show")
	noFollow := flags.Bool("no-follow", false, "print and exit instead of following new lines")
	positional, err := parseArgs(flags, args)
	if err != nil {
		return err
	}
	inst, err := findInstallation(*dir)
	if err != nil {
		return err
	}
	composeArgs := []string{"logs", "--tail", strconv.Itoa(*tail)}
	if !*noFollow {
		composeArgs = append(composeArgs, "--follow")
	}
	if len(positional) > 1 {
		return errors.New("choose one service or none")
	}
	if len(positional) == 1 {
		service := positional[0]
		if err := checkServiceName(inst, service); err != nil {
			return err
		}
		composeArgs = append(composeArgs, service)
	}
	return inst.compose(composeArgs...)
}

func checkServiceName(inst installation, service string) error {
	exists, err := inst.hasService(service)
	if err != nil || exists {
		return err
	}
	output, _ := inst.composeOutput("config", "--services")
	return fmt.Errorf("unknown service %q, choose one of: %s", service, strings.Join(strings.Fields(string(output)), ", "))
}

func runStart(args []string) error {
	inst, err := openInstallation("start", args)
	if err != nil {
		return err
	}
	fmt.Println("Starting Zeld...")
	if err := inst.compose("up", "-d", "--wait", "--wait-timeout", strconv.Itoa(startTimeoutSeconds)); err != nil {
		hint("See what went wrong: zeld logs")
		return err
	}
	ok("Zeld", "started")
	hint("After every start the accountant unlocks the wallet in the web app, until then payouts wait.")
	return nil
}

func runStop(args []string) error {
	inst, err := openInstallation("stop", args)
	if err != nil {
		return err
	}
	// The wallet finishes a payout it is creating, its stop_grace_period allows that
	fmt.Println("Stopping Zeld, a payout in progress is finished first, this may take up to a minute...")
	if err := inst.compose("stop"); err != nil {
		return err
	}
	ok("Zeld", "stopped, data is kept")
	return nil
}

func runRestart(args []string) error {
	inst, err := openInstallation("restart", args)
	if err != nil {
		return err
	}
	fmt.Println("Restarting Zeld...")
	if err := inst.compose("restart"); err != nil {
		return err
	}
	ok("Zeld", "restarted")
	hint("The accountant unlocks the wallet in the web app again, until then payouts wait.")
	return nil
}

// errAlreadySetUp means the setup wizard is finished, so no code is needed
var errAlreadySetUp = errors.New("zeld is already set up, a setup code is not needed")

// newSetupCode asks the API for a fresh code, the previous one stops working
func newSetupCode(inst installation) (string, error) {
	output, err := inst.composeOutput("exec", "-T", "api", "python", "-m", "src.cli", "setup-code")
	if err != nil {
		return "", err
	}
	text := strings.TrimSpace(string(output))
	code, found := strings.CutPrefix(text, "Setup code: ")
	if !found {
		return "", errAlreadySetUp
	}
	return code, nil
}

func runSetupCode(args []string) error {
	inst, err := openInstallation("setup-code", args)
	if err != nil {
		return err
	}
	code, err := newSetupCode(inst)
	if errors.Is(err, errAlreadySetUp) {
		fmt.Println("Zeld is already set up. To sign in without the password use zeld reset-password.")
		return nil
	}
	if err != nil {
		hint("Is Zeld running? Check with zeld status.")
		return err
	}
	fmt.Println("Setup code: " + bold(code))
	hint("Enter it on the first page of the setup wizard. The previous code no longer works.")
	return nil
}

func runResetPassword(args []string) error {
	inst, err := openInstallation("reset-password", args)
	if err != nil {
		return err
	}
	fmt.Println("This sets a new login password for the accountant and signs out every device.")
	fmt.Println("The wallet password stays the same.")
	// The API asks for the password itself, so it never passes through this program
	return inst.compose("exec", "api", "python", "-m", "src.cli", "reset-accountant-password")
}
