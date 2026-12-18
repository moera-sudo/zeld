// SPDX-License-Identifier: AGPL-3.0-or-later

// Backup passwords: typed without echo or read from a file for scheduled backups.
package main

import (
	"errors"
	"fmt"
	"os"
	"os/exec"
	"os/signal"
	"strings"
	"syscall"
)

// A backup holds the keys to all data, a short password would make it easy to guess
const minBackupPasswordLength = 12

// setEcho turns showing typed characters on or off, stty is present on every Linux and macOS
func setEcho(on bool) {
	mode := "-echo"
	if on {
		mode = "echo"
	}
	cmd := exec.Command("stty", mode)
	cmd.Stdin = os.Stdin
	cmd.Run()
}

// readSecret reads one line without showing it on the screen
func readSecret(prompt string) (string, error) {
	fmt.Print(prompt)
	if !isTerminal(os.Stdin) {
		return readLine()
	}
	setEcho(false)
	// Ctrl+C must not leave the terminal without echo
	interrupted := make(chan os.Signal, 1)
	signal.Notify(interrupted, os.Interrupt, syscall.SIGTERM)
	go func() {
		if _, received := <-interrupted; received {
			setEcho(true)
			fmt.Println()
			os.Exit(130)
		}
	}()
	defer func() {
		signal.Stop(interrupted)
		close(interrupted)
		setEcho(true)
		fmt.Println()
	}()
	return readLine()
}

func readPasswordFile(path string) (string, error) {
	content, err := os.ReadFile(path)
	if err != nil {
		return "", fmt.Errorf("cannot read the password file: %w", err)
	}
	password, _, _ := strings.Cut(string(content), "\n")
	return strings.TrimSpace(password), nil
}

// newBackupPassword asks twice, so a typo cannot make the backup impossible to open
func newBackupPassword(passwordFile string) (string, error) {
	if passwordFile != "" {
		password, err := readPasswordFile(passwordFile)
		if err == nil && len(password) < minBackupPasswordLength {
			err = fmt.Errorf("the password in %s is shorter than %d characters", passwordFile, minBackupPasswordLength)
		}
		return password, err
	}
	fmt.Println("The backup is encrypted with a password. Without it the backup cannot be restored.")
	for {
		password, err := readSecret("Backup password: ")
		if err != nil {
			return "", err
		}
		if len(password) < minBackupPasswordLength {
			fmt.Printf("Use at least %d characters, a few random words work well.\n", minBackupPasswordLength)
			continue
		}
		repeated, err := readSecret("Repeat the password: ")
		if err != nil {
			return "", err
		}
		if repeated == password {
			return password, nil
		}
		fmt.Println("The passwords do not match, try again.")
	}
}

func existingBackupPassword(passwordFile string) (string, error) {
	if passwordFile != "" {
		return readPasswordFile(passwordFile)
	}
	password, err := readSecret("Backup password: ")
	if err == nil && password == "" {
		err = errors.New("the password is empty")
	}
	return password, err
}
