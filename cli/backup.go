// SPDX-License-Identifier: AGPL-3.0-or-later

// zeld backup: one encrypted file with the database, the wallet files and the settings.
package main

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"time"
)

const (
	backupsFolder = "backups"
	backupPrefix  = "zeld-backup-"
	backupSuffix  = ".tar.age"
	// Added to the name of the backup that zeld update makes
	beforeUpdateSuffix = "-before-update"
)

func runBackup(args []string) error {
	flags, dir := newFlags("backup", "backup [--output FILE] [--password-file FILE] [--keep N]")
	output := flags.String("output", "", "file or existing folder for the backup, by default the backups folder of the installation")
	passwordFile := flags.String("password-file", "", "read the password from this file, for scheduled backups")
	keep := flags.Int("keep", 0, "delete older backups in the same folder, keeping this many, 0 keeps all")
	if err := parseNoArgs(flags, args); err != nil {
		return err
	}
	inst, err := findInstallation(*dir)
	if err != nil {
		return err
	}
	if !inst.isRunning("db") {
		return errors.New("the database is not running, start Zeld first: zeld start")
	}
	password, err := newBackupPassword(*passwordFile)
	if err != nil {
		return err
	}
	folder, target := backupTarget(inst, *output)
	if err := createBackup(inst, password, target); err != nil {
		return err
	}
	// Only folders with generated names are cleaned, a file chosen by name is never touched
	if folder != "" && *keep > 0 {
		removeOldBackups(folder, *keep)
	}
	fmt.Println()
	fmt.Println(yellow("!") + " Copy the backup to another place, a backup on the same disk dies together with it.")
	fmt.Println("  Keep the password separately, without it the backup cannot be restored.")
	return nil
}

// backupTarget returns the file to write and the folder of generated names, empty for a chosen file
func backupTarget(inst installation, output string) (folder, target string) {
	folder = output
	if folder == "" {
		folder = filepath.Join(inst.dir, backupsFolder)
	} else if info, err := os.Stat(output); err != nil || !info.IsDir() {
		return "", output
	}
	return folder, filepath.Join(folder, backupPrefix+time.Now().Format("2006-01-02-150405")+backupSuffix)
}

func createBackup(inst installation, password, target string) error {
	work, err := os.MkdirTemp(inst.dir, ".backup-")
	if err != nil {
		return err
	}
	// The work folder holds an unencrypted dump, it must disappear even after an error
	defer os.RemoveAll(work)

	settings, err := inst.settings()
	if err != nil {
		return err
	}
	entries := []archiveEntry{
		{filepath.Join(inst.dir, envFile), envName},
		{filepath.Join(inst.dir, composeFile), composeFile},
	}
	// **Important: the database first, then the wallet. The wallet copy is newer, so it knows every
	// payout the database knows and a restored Zeld never sends a payout twice
	dump := filepath.Join(work, databaseName)
	err = inst.composeToFile(dump, "exec", "-T", "db", "pg_dump", "-U", "postgres", "-d", "zeld", "--format=custom")
	if err != nil {
		bad("Database", err.Error())
		return errors.New("the backup was not created")
	}
	ok("Database", "saved")
	entries = append(entries, archiveEntry{dump, databaseName})

	walletEntries, err := copyWalletFiles(inst, work)
	if err != nil {
		bad("Wallet", err.Error())
		return errors.New("the backup was not created")
	}
	entries = append(entries, walletEntries...)

	info := manifest{
		Format:      backupFormat,
		ZeldVersion: valueOr(settings["ZELD_VERSION"], version),
		CreatedAt:   time.Now().UTC(),
		HasWallet:   len(walletEntries) > 0,
	}
	return saveArchive(target, password, info, entries)
}

// copyWalletFiles asks the wallet for a consistent copy and takes it out of the container
func copyWalletFiles(inst installation, work string) ([]archiveEntry, error) {
	hasWallet, err := inst.hasService("wallet")
	if err != nil {
		return nil, err
	}
	if !hasWallet {
		warn("Wallet", "not used by this installation, skipped")
		return nil, nil
	}
	// The running wallet copies its files itself and stays unlocked, a stopped one is run once for it
	running := inst.isRunning("wallet")
	snapshot := []string{"exec", "-T", "wallet", "zeld-wallet", "snapshot"}
	if !running {
		snapshot = []string{"run", "--rm", "--no-deps", "-T", "wallet", "zeld-wallet", "snapshot"}
	}
	if _, err := inst.composeOutput(append(snapshot, "create")...); err != nil {
		return nil, err
	}
	// The copy inside the volume is removed in any case, the archive is the only place for it
	defer inst.composeOutput(append(snapshot, "remove")...)
	local := filepath.Join(work, walletFolder)
	if _, err := inst.composeOutput("cp", "wallet:/data/snapshot", local); err != nil {
		return nil, err
	}
	var entries []archiveEntry
	for _, name := range walletFiles {
		path := filepath.Join(local, name)
		if _, err := os.Stat(path); err == nil {
			entries = append(entries, archiveEntry{path, walletFolder + "/" + name})
		}
	}
	if len(entries) == 0 {
		warn("Wallet", "not created yet, nothing to save")
	} else if running {
		ok("Wallet", "saved without stopping it, a payout in progress is not disturbed")
	} else {
		ok("Wallet", "saved")
	}
	return entries, nil
}

func saveArchive(target, password string, info manifest, entries []archiveEntry) error {
	if err := os.MkdirAll(filepath.Dir(target), 0o700); err != nil {
		return err
	}
	file, err := os.OpenFile(target, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o600)
	if err != nil {
		return fmt.Errorf("cannot create the backup file: %w", err)
	}
	err = writeArchive(file, password, info, entries)
	if closeErr := file.Close(); err == nil {
		err = closeErr
	}
	if err != nil {
		// A half-written backup looks real but cannot be restored
		os.Remove(target)
		return fmt.Errorf("cannot write the backup: %w", err)
	}
	ok("Settings", ".env and docker-compose.yml saved")
	size := uint64(0)
	if stat, err := os.Stat(target); err == nil {
		size = uint64(stat.Size())
	}
	fmt.Println()
	fmt.Printf("Backup saved: %s (%s)\n", bold(target), formatBytes(size))
	return nil
}

// removeOldBackups keeps the newest backups, names contain the time so they sort by age.
// Backups made before an update are the way back from it and are never removed here
func removeOldBackups(folder string, keep int) {
	entries, err := os.ReadDir(folder)
	if err != nil {
		return
	}
	var backups []string
	for _, entry := range entries {
		name := entry.Name()
		isRegular := !strings.HasSuffix(name, beforeUpdateSuffix+backupSuffix)
		if isRegular && strings.HasPrefix(name, backupPrefix) && strings.HasSuffix(name, backupSuffix) {
			backups = append(backups, name)
		}
	}
	slices.Sort(backups)
	for len(backups) > keep {
		if err := os.Remove(filepath.Join(folder, backups[0])); err == nil {
			fmt.Println("Removed an old backup: " + backups[0])
		}
		backups = backups[1:]
	}
}
