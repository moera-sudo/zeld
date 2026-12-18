// SPDX-License-Identifier: AGPL-3.0-or-later

// Terminal output and questions: colored step marks and prompts with defaults.
package main

import (
	"bufio"
	"errors"
	"fmt"
	"os"
	"strings"
)

var errCancelled = errors.New("cancelled")

var stdin = bufio.NewReader(os.Stdin)

// Colors are used only in a real terminal, NO_COLOR turns them off (https://no-color.org)
var useColor = isTerminal(os.Stdout) && os.Getenv("NO_COLOR") == ""

func isTerminal(file *os.File) bool {
	info, err := file.Stat()
	return err == nil && info.Mode()&os.ModeCharDevice != 0
}

func paint(code, text string) string {
	if !useColor {
		return text
	}
	return "\033[" + code + "m" + text + "\033[0m"
}

func green(text string) string  { return paint("32", text) }
func yellow(text string) string { return paint("33", text) }
func red(text string) string    { return paint("31", text) }
func bold(text string) string   { return paint("1", text) }

// The printed width of every label in check lines, so results form a column
const labelWidth = 28

func label(text string) string {
	if len(text) >= labelWidth {
		return text + " "
	}
	return text + " " + strings.Repeat(".", labelWidth-len(text)-1) + " "
}

func ok(name, result string)   { fmt.Println(label(name) + green("✓ "+result)) }
func warn(name, result string) { fmt.Println(label(name) + yellow("! "+result)) }
func bad(name, result string)  { fmt.Println(label(name) + red("✗ "+result)) }

// hint prints what the user can do about the line above
func hint(format string, args ...any) {
	fmt.Println("  " + fmt.Sprintf(format, args...))
}

func fail(format string, args ...any) {
	fmt.Fprintln(os.Stderr, red("Error: ")+fmt.Sprintf(format, args...))
}

func readLine() (string, error) {
	line, err := stdin.ReadString('\n')
	if err != nil && line == "" {
		// Ctrl+D or a closed input: treat it as a refusal, never as consent
		return "", errCancelled
	}
	return strings.TrimSpace(line), nil
}

// ask returns the answer, or the default when the user just presses Enter
func ask(question, fallback string) (string, error) {
	if fallback != "" {
		fmt.Printf("%s [%s]: ", question, fallback)
	} else {
		fmt.Printf("%s: ", question)
	}
	answer, err := readLine()
	if err != nil {
		return "", err
	}
	if answer == "" {
		return fallback, nil
	}
	return answer, nil
}

func confirm(question string, fallback bool) (bool, error) {
	options := "y/N"
	if fallback {
		options = "Y/n"
	}
	for {
		fmt.Printf("%s [%s]: ", question, options)
		answer, err := readLine()
		if err != nil {
			return false, err
		}
		switch strings.ToLower(answer) {
		case "":
			return fallback, nil
		case "y", "yes":
			return true, nil
		case "n", "no":
			return false, nil
		}
		fmt.Println("Please answer y or n.")
	}
}

// choose shows numbered options and returns the index of the chosen one, Enter picks the first
func choose(question string, options []string) (int, error) {
	fmt.Println(question)
	for i, option := range options {
		fmt.Printf("  %d) %s\n", i+1, option)
	}
	for {
		answer, err := ask("Choose", "1")
		if err != nil {
			return 0, err
		}
		for i := range options {
			if answer == fmt.Sprint(i+1) {
				return i, nil
			}
		}
		fmt.Printf("Please enter a number from 1 to %d.\n", len(options))
	}
}
