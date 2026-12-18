// SPDX-License-Identifier: AGPL-3.0-or-later

// Command zeld installs and manages Zeld on a company server.
package main

import (
	"errors"
	"flag"
	"fmt"
	"os"
)

// Set at build time: go build -ldflags "-X main.version=v0.1.0"
var version = "dev"

type command struct {
	name    string
	summary string
	run     func(args []string) error
}

func commands() []command {
	return []command{
		{"install", "Install Zeld on this server and start it", runInstall},
		{"status", "Show whether Zeld and its wallet are working", runStatus},
		{"logs", "Follow the logs: zeld logs [api|wallet|db]", runLogs},
		{"start", "Start Zeld", runStart},
		{"stop", "Stop Zeld, data is kept", runStop},
		{"restart", "Restart Zeld", runRestart},
		{"setup-code", "Print a new one-time code for the setup wizard", runSetupCode},
		{"certificate", "Save the HTTPS certificate to install on office computers", runCertificate},
		{"reset-password", "Set a new login password for the accountant", runResetPassword},
		{"backup", "Save an encrypted backup of all data", runBackup},
		{"autobackup", "Daily encrypted backups: zeld autobackup on|off|status", runAutobackup},
		{"restore", "Bring back Zeld from a backup: zeld restore FILE", runRestore},
		{"update", "Back up, then install the latest version", runUpdate},
		{"version", "Print the version of this program", runVersion},
	}
}

func main() {
	if len(os.Args) < 2 || isHelp(os.Args[1]) {
		printHelp()
		return
	}
	name := os.Args[1]
	for _, cmd := range commands() {
		if cmd.name == name {
			os.Exit(exitCode(cmd.run(os.Args[2:])))
		}
	}
	fail("Unknown command %q. Run zeld help to see all commands.", name)
	os.Exit(2)
}

// exitCode prints the error in a friendly way, the details were already shown by the command
func exitCode(err error) int {
	switch {
	case err == nil:
		return 0
	case errors.Is(err, flag.ErrHelp):
		return 0
	case errors.Is(err, errCancelled):
		fmt.Println("Cancelled, nothing was changed.")
		return 1
	default:
		fail("%s", err)
		return 1
	}
}

func isHelp(arg string) bool {
	return arg == "help" || arg == "-h" || arg == "--help"
}

func printHelp() {
	fmt.Printf("zeld %s: private salary payouts in Zcash\n\n", version)
	fmt.Println("Usage: zeld <command> [options]")
	fmt.Println()
	for _, cmd := range commands() {
		fmt.Printf("  %-16s %s\n", cmd.name, cmd.summary)
	}
	fmt.Println()
	fmt.Println("Every command accepts --dir to choose the installation folder.")
	fmt.Println("Run zeld <command> --help for the options of a command.")
}

func runVersion(args []string) error {
	fmt.Println("zeld", version)
	return nil
}
