// SPDX-License-Identifier: AGPL-3.0-or-later

// zeld update: backup, new version of docker-compose.yml and images, migrations, health check.
package main

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"time"
)

func runUpdate(args []string) error {
	flags, dir := newFlags("update", "update [--version vX.Y.Z] [--password-file FILE] [--no-backup]")
	target := flags.String("version", "", "version to install, the latest release when empty")
	passwordFile := flags.String("password-file", "", "password for the backup made before the update")
	noBackup := flags.Bool("no-backup", false, "skip the backup, only if you have a fresh one")
	composeFrom := flags.String("compose", "", "use this docker-compose.yml instead of the release one")
	yes := flags.Bool("yes", false, "do not ask for confirmation")
	if err := parseNoArgs(flags, args); err != nil {
		return err
	}
	inst, err := findInstallation(*dir)
	if err != nil {
		return err
	}
	settings, err := inst.settings()
	if err != nil {
		return err
	}
	current := settings["ZELD_VERSION"]
	next, err := chooseVersion(*target)
	if err != nil {
		return err
	}
	if next == current && *composeFrom == "" {
		ok("Version", current+" is the latest, nothing to update")
		return nil
	}
	compose, err := loadComposeFile(*composeFrom, next)
	if err != nil {
		return err
	}
	fmt.Printf("Zeld will be updated from %s to %s.\n", bold(valueOr(current, "unknown")), bold(next))
	if !*yes {
		proceed, err := confirm("Update now?", true)
		if err != nil {
			return err
		}
		if !proceed {
			return errCancelled
		}
	}
	fmt.Println()
	if err := backupBeforeUpdate(inst, *passwordFile, *noBackup); err != nil {
		return err
	}
	if err := switchVersion(inst, compose, next); err != nil {
		return err
	}
	fmt.Println("Downloading the new version and restarting Zeld...")
	// Images of the new version are missing, so they are downloaded. The API applies database
	// migrations when it starts, --wait waits for its health check. Compose does not notice a changed
	// inline config like the Caddyfile, so every container is created again
	err = inst.compose("up", "-d", "--pull", "missing", "--remove-orphans", "--force-recreate", "--wait",
		"--wait-timeout", strconv.Itoa(startTimeoutSeconds))
	if err != nil {
		return rollbackHint(err)
	}
	ok("Zeld", "updated to "+next)
	hint("The accountant unlocks the wallet in the web app again, until then payouts wait.")
	if version != next {
		hint("This zeld program is %s, download %s from GitHub Releases too.", version, next)
	}
	return nil
}

func chooseVersion(requested string) (string, error) {
	if requested != "" {
		if !versionPattern.MatchString(requested) {
			return "", fmt.Errorf("%q is not a version, e.g. v0.2.0", requested)
		}
		return requested, nil
	}
	latest, err := latestVersion()
	if err != nil {
		return "", fmt.Errorf("%w. Pass --version to choose it yourself", err)
	}
	return latest, nil
}

func backupBeforeUpdate(inst installation, passwordFile string, skip bool) error {
	if skip {
		warn("Backup", "skipped with --no-backup")
		return nil
	}
	if !inst.isRunning("db") {
		return errors.New("the database is not running, so no backup can be made. Run zeld start first")
	}
	// The password of scheduled backups is used when it is saved, the update then asks nothing
	saved := filepath.Join(inst.dir, backupPasswordFile)
	if _, err := os.Stat(saved); err == nil && passwordFile == "" {
		passwordFile = saved
	}
	// Migrations cannot be undone, the backup is the way back if the new version fails
	password, err := newBackupPassword(passwordFile)
	if err != nil {
		return err
	}
	name := backupPrefix + time.Now().Format("2006-01-02-150405") + beforeUpdateSuffix + backupSuffix
	return createBackup(inst, password, filepath.Join(inst.dir, backupsFolder, name))
}

// switchVersion keeps the previous docker-compose.yml next to the new one
func switchVersion(inst installation, compose []byte, next string) error {
	path := filepath.Join(inst.dir, composeFile)
	if err := os.Rename(path, path+".previous"); err != nil {
		return err
	}
	if err := os.WriteFile(path, compose, 0o644); err != nil {
		return err
	}
	if err := setEnvValue(filepath.Join(inst.dir, envFile), "ZELD_VERSION", next); err != nil {
		return err
	}
	ok("Configuration", "switched to "+next)
	return nil
}

func rollbackHint(err error) error {
	hint("The update did not finish. See zeld logs. To go back, restore the backup made before the update:")
	hint("zeld restore <the newest file in the backups folder ending with -before-update.tar.age>")
	return err
}
