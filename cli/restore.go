// SPDX-License-Identifier: AGPL-3.0-or-later

// zeld restore: brings back Zeld from a backup, on the same server or on a new one.
package main

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"time"
)

// Generated passwords are hex, anything else is refused instead of being put into SQL
var postgresPasswordPattern = regexp.MustCompile(`^[0-9a-f]{16,128}$`)

func runRestore(args []string) error {
	flags, dir := newFlags("restore", "restore BACKUP_FILE [--dir DIR] [--password-file FILE] [--yes]")
	passwordFile := flags.String("password-file", "", "read the password from this file")
	yes := flags.Bool("yes", false, "do not ask for confirmation")
	positional, err := parseArgs(flags, args)
	if err != nil {
		return err
	}
	if len(positional) != 1 {
		return errors.New("pass the backup file: zeld restore /path/to/zeld-backup.tar.age")
	}
	backup := positional[0]
	if _, err := os.Stat(backup); err != nil {
		return err
	}
	target, err := restoreTarget(*dir)
	if err != nil {
		return err
	}
	if err := os.MkdirAll(target, 0o700); err != nil {
		return err
	}
	inst := installation{dir: target}
	installed := isInstalled(target)

	password, err := existingBackupPassword(*passwordFile)
	if err != nil {
		return err
	}
	work, err := os.MkdirTemp(target, ".restore-")
	if err != nil {
		return err
	}
	// The work folder holds the decrypted backup, it must disappear even after an error
	defer os.RemoveAll(work)
	info, err := readArchive(backup, password, work)
	if err != nil {
		return err
	}
	ok("Backup", fmt.Sprintf("Zeld %s from %s", info.ZeldVersion, info.CreatedAt.Local().Format("2006-01-02 15:04")))
	if !info.HasWallet {
		warn("Wallet", "the backup has no wallet files")
	}
	if !*yes {
		if err := confirmRestore(target, installed); err != nil {
			return err
		}
	}
	fmt.Println()
	return restoreBackup(inst, installed, work, info)
}

// restoreTarget is the existing installation or, on a new server, the default folder
func restoreTarget(flagDir string) (string, error) {
	if inst, err := findInstallation(flagDir); err == nil {
		return inst.dir, nil
	}
	if flagDir != "" {
		return filepath.Abs(flagDir)
	}
	return defaultInstallDir(), nil
}

func confirmRestore(target string, installed bool) error {
	fmt.Println()
	if installed {
		fmt.Println(red("!") + " All current data in " + target + " is replaced by the backup.")
		fmt.Println("  Payouts made after the backup disappear from Zeld, but the money has left:")
		fmt.Println("  check them in the wallet history before paying anyone again.")
	} else {
		fmt.Println("Zeld will be restored into " + target + ".")
	}
	proceed, err := confirm("Restore now?", false)
	if err != nil {
		return err
	}
	if !proceed {
		return errCancelled
	}
	return nil
}

func restoreBackup(inst installation, installed bool, work string, info manifest) error {
	if installed {
		// The wallet must not write while its files are replaced
		if err := inst.compose("stop", "api", "wallet"); err != nil {
			return err
		}
		ok("Zeld", "stopped")
	}
	if err := restoreSettings(inst, installed, work); err != nil {
		return err
	}
	if err := restoreDatabase(inst, work); err != nil {
		bad("Database", err.Error())
		return errors.New("restore stopped, run it again after fixing the problem")
	}
	ok("Database", "restored")
	if info.HasWallet {
		if err := restoreWallet(inst, work); err != nil {
			bad("Wallet", err.Error())
			return errors.New("restore stopped, run it again after fixing the problem")
		}
		ok("Wallet", "restored")
	}
	if err := inst.compose("up", "-d", "--wait", "--wait-timeout", fmt.Sprint(startTimeoutSeconds)); err != nil {
		hint("See what went wrong: zeld logs")
		return err
	}
	ok("Zeld", "started")
	fmt.Println()
	fmt.Println(bold("Zeld is restored."))
	fmt.Println("The wallet is locked: the accountant unlocks it with the wallet password valid at backup time.")
	return nil
}

// restoreSettings puts back .env with the keys to the restored data, the current one is kept aside
func restoreSettings(inst installation, installed bool, work string) error {
	envPath := filepath.Join(inst.dir, envFile)
	if installed {
		aside := envPath + ".before-restore-" + time.Now().Format("2006-01-02-150405")
		if err := os.Rename(envPath, aside); err != nil {
			return err
		}
		ok("Old settings", "kept in "+filepath.Base(aside))
	}
	for name, destination := range map[string]string{envName: envPath, composeFile: filepath.Join(inst.dir, composeFile)} {
		content, err := os.ReadFile(filepath.Join(work, name))
		if err != nil {
			return err
		}
		if err := os.WriteFile(destination, content, 0o600); err != nil {
			return err
		}
	}
	ok("Settings", "restored")
	return nil
}

func restoreDatabase(inst installation, work string) error {
	settings, err := inst.settings()
	if err != nil {
		return err
	}
	password := settings["POSTGRES_PASSWORD"]
	if !postgresPasswordPattern.MatchString(password) {
		return errors.New("POSTGRES_PASSWORD in the backup is not a generated one")
	}
	if err := inst.compose("up", "-d", "--wait", "db"); err != nil {
		return err
	}
	// On a reused database volume the old password stays, the restored .env must match it
	statements := []string{
		"ALTER USER postgres WITH PASSWORD '" + password + "'",
		"DROP DATABASE IF EXISTS zeld WITH (FORCE)",
		"CREATE DATABASE zeld",
	}
	for _, statement := range statements {
		_, err := inst.composeOutput("exec", "-T", "db", "psql", "-U", "postgres", "-d", "postgres",
			"-v", "ON_ERROR_STOP=1", "-c", statement)
		if err != nil {
			return err
		}
	}
	return inst.composeFromFile(filepath.Join(work, databaseName),
		"exec", "-T", "db", "pg_restore", "-U", "postgres", "-d", "zeld", "--no-owner", "--exit-on-error")
}

// restoreWallet copies the files into the stopped wallet volume, the wallet puts them in place itself
func restoreWallet(inst installation, work string) error {
	run := []string{"run", "--rm", "--no-deps", "-T", "--user", "0", "wallet", "zeld-wallet", "snapshot"}
	if _, err := inst.composeOutput("create", "wallet"); err != nil {
		return err
	}
	if _, err := inst.composeOutput(append(run, "remove")...); err != nil {
		return err
	}
	if _, err := inst.composeOutput("cp", filepath.Join(work, walletFolder), "wallet:/data/snapshot"); err != nil {
		return err
	}
	_, err := inst.composeOutput(append(run, "restore")...)
	return err
}
