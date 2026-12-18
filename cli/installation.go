// SPDX-License-Identifier: AGPL-3.0-or-later

// Finds the installation folder and runs docker compose inside it.
package main

import (
	"bytes"
	"errors"
	"flag"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"strings"
)

const (
	composeFile = "docker-compose.yml"
	envFile     = ".env"
	// Used by install when the user does not choose another folder
	systemDir = "/opt/zeld"
)

// installation is a folder with docker-compose.yml and .env created by zeld install
type installation struct {
	dir string
}

// newFlags creates the options of a command, every command accepts --dir
func newFlags(name, usage string) (*flag.FlagSet, *string) {
	flags := flag.NewFlagSet("zeld "+name, flag.ContinueOnError)
	dir := flags.String("dir", "", "installation folder, found automatically when empty")
	flags.Usage = func() {
		fmt.Fprintf(flags.Output(), "Usage: zeld %s\n\nOptions:\n", usage)
		flags.PrintDefaults()
	}
	return flags, dir
}

// parseArgs allows options after other arguments too, e.g. zeld logs api --tail 10
func parseArgs(flags *flag.FlagSet, args []string) ([]string, error) {
	var positional []string
	for {
		if err := flags.Parse(args); err != nil {
			return nil, err
		}
		args = flags.Args()
		if len(args) == 0 {
			return positional, nil
		}
		positional = append(positional, args[0])
		args = args[1:]
	}
}

func parseNoArgs(flags *flag.FlagSet, args []string) error {
	positional, err := parseArgs(flags, args)
	if err != nil {
		return err
	}
	if len(positional) > 0 {
		return fmt.Errorf("unexpected argument %q, see zeld %s --help", positional[0],
			strings.TrimPrefix(flags.Name(), "zeld "))
	}
	return nil
}

func isInstalled(dir string) bool {
	for _, name := range []string{composeFile, envFile} {
		if _, err := os.Stat(filepath.Join(dir, name)); err != nil {
			return false
		}
	}
	return true
}

// candidateDirs lists where Zeld may be installed, in the order they are checked
func candidateDirs(flagDir string) []string {
	if flagDir != "" {
		return []string{flagDir}
	}
	var dirs []string
	if fromEnv := os.Getenv("ZELD_DIR"); fromEnv != "" {
		dirs = append(dirs, fromEnv)
	}
	if current, err := os.Getwd(); err == nil {
		dirs = append(dirs, current)
	}
	dirs = append(dirs, systemDir)
	if home, err := os.UserHomeDir(); err == nil {
		dirs = append(dirs, filepath.Join(home, "zeld"))
	}
	return dirs
}

func findInstallation(flagDir string) (installation, error) {
	for _, dir := range candidateDirs(flagDir) {
		if isInstalled(dir) {
			absolute, err := filepath.Abs(dir)
			if err != nil {
				return installation{}, err
			}
			return installation{dir: absolute}, nil
		}
	}
	if flagDir != "" {
		return installation{}, fmt.Errorf("zeld is not installed in %s", flagDir)
	}
	return installation{}, errors.New(
		"zeld is not installed here. Run zeld install, or pass --dir with the installation folder")
}

func (inst installation) composeCommand(args ...string) *exec.Cmd {
	base := []string{"compose", "--project-directory", inst.dir, "-f", filepath.Join(inst.dir, composeFile)}
	return exec.Command("docker", append(base, args...)...)
}

// compose runs docker compose with the terminal attached, so the user sees its progress
func (inst installation) compose(args ...string) error {
	cmd := inst.composeCommand(args...)
	cmd.Stdin, cmd.Stdout, cmd.Stderr = os.Stdin, os.Stdout, os.Stderr
	if err := cmd.Run(); err != nil {
		return fmt.Errorf("docker compose %s failed: %w", strings.Join(args, " "), err)
	}
	return nil
}

// composeOutput runs docker compose quietly and returns what it printed
func (inst installation) composeOutput(args ...string) ([]byte, error) {
	var stdout, stderr bytes.Buffer
	cmd := inst.composeCommand(args...)
	cmd.Stdout, cmd.Stderr = &stdout, &stderr
	if err := cmd.Run(); err != nil {
		message := strings.TrimSpace(stderr.String())
		if message == "" {
			message = err.Error()
		}
		return stdout.Bytes(), fmt.Errorf("docker compose %s: %s", args[0], message)
	}
	return stdout.Bytes(), nil
}

// composeToFile saves what docker compose prints into a file, e.g. a database dump
func (inst installation) composeToFile(path string, args ...string) error {
	file, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_TRUNC, 0o600)
	if err != nil {
		return err
	}
	defer file.Close()
	var stderr bytes.Buffer
	cmd := inst.composeCommand(args...)
	cmd.Stdout, cmd.Stderr = file, &stderr
	if err := cmd.Run(); err != nil {
		return fmt.Errorf("docker compose %s: %s", args[0], valueOr(strings.TrimSpace(stderr.String()), err.Error()))
	}
	return nil
}

// composeFromFile sends a file to docker compose as input, e.g. a dump to restore
func (inst installation) composeFromFile(path string, args ...string) error {
	file, err := os.Open(path)
	if err != nil {
		return err
	}
	defer file.Close()
	var stderr bytes.Buffer
	cmd := inst.composeCommand(args...)
	cmd.Stdin, cmd.Stderr = file, &stderr
	if err := cmd.Run(); err != nil {
		return fmt.Errorf("docker compose %s: %s", args[0], valueOr(strings.TrimSpace(stderr.String()), err.Error()))
	}
	return nil
}

// hasService tells whether the compose file defines a service for the active profiles
func (inst installation) hasService(name string) (bool, error) {
	output, err := inst.composeOutput("config", "--services")
	if err != nil {
		return false, err
	}
	return slices.Contains(strings.Fields(string(output)), name), nil
}

// isRunning tells whether the container of a service is running now
func (inst installation) isRunning(name string) bool {
	output, err := inst.composeOutput("ps", "--status", "running", "--services")
	return err == nil && slices.Contains(strings.Fields(string(output)), name)
}

func (inst installation) settings() (map[string]string, error) {
	return readEnvFile(filepath.Join(inst.dir, envFile))
}
