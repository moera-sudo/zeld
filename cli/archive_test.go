// SPDX-License-Identifier: AGPL-3.0-or-later

package main

import (
	"archive/tar"
	"bytes"
	"errors"
	"os"
	"path/filepath"
	"testing"
	"time"

	"filippo.io/age"
)

const testPassword = "correct horse battery staple"

func writeTestBackup(t *testing.T, extra ...archiveEntry) string {
	t.Helper()
	source := t.TempDir()
	var entries []archiveEntry
	for _, name := range []string{envName, composeFile, databaseName, "wallet/seed.age"} {
		path := filepath.Join(source, filepath.Base(name))
		if err := os.WriteFile(path, []byte("content of "+name), 0o600); err != nil {
			t.Fatal(err)
		}
		entries = append(entries, archiveEntry{path, name})
	}
	backup := filepath.Join(t.TempDir(), "backup.tar.age")
	file, err := os.Create(backup)
	if err != nil {
		t.Fatal(err)
	}
	info := manifest{Format: backupFormat, ZeldVersion: "v0.1.0", CreatedAt: time.Now(), HasWallet: true}
	if err := writeArchive(file, testPassword, info, append(entries, extra...)); err != nil {
		t.Fatal(err)
	}
	file.Close()
	return backup
}

func TestArchiveRoundTrip(t *testing.T) {
	backup := writeTestBackup(t)
	destination := t.TempDir()
	info, err := readArchive(backup, testPassword, destination)
	if err != nil {
		t.Fatal(err)
	}
	if info.ZeldVersion != "v0.1.0" || !info.HasWallet {
		t.Errorf("unexpected manifest: %+v", info)
	}
	content, err := os.ReadFile(filepath.Join(destination, "wallet/seed.age"))
	if err != nil || string(content) != "content of wallet/seed.age" {
		t.Errorf("wallet file: %q, %v", content, err)
	}
}

func TestArchiveIsEncrypted(t *testing.T) {
	content, err := os.ReadFile(writeTestBackup(t))
	if err != nil {
		t.Fatal(err)
	}
	if bytes.Contains(content, []byte("content of")) || bytes.Contains(content, []byte(manifestName)) {
		t.Error("the backup contains readable data")
	}
}

func TestArchiveWrongPassword(t *testing.T) {
	_, err := readArchive(writeTestBackup(t), "wrong password here", t.TempDir())
	if !errors.Is(err, errWrongPassword) {
		t.Errorf("got %v", err)
	}
}

func TestArchiveRefusesUnexpectedPaths(t *testing.T) {
	for _, name := range []string{"../escape", "/etc/passwd", "wallet/../../env", "wallet/other.txt", "extra"} {
		if allowedArchiveName(name) {
			t.Errorf("%q was allowed", name)
		}
	}
	// A crafted archive with a path outside the folder is rejected before anything is written there
	var buffer bytes.Buffer
	recipient, _ := age.NewScryptRecipient(testPassword)
	encrypted, _ := age.Encrypt(&buffer, recipient)
	archive := tar.NewWriter(encrypted)
	addBytes(archive, "../escape", []byte("x"))
	archive.Close()
	encrypted.Close()
	backup := filepath.Join(t.TempDir(), "crafted.tar.age")
	os.WriteFile(backup, buffer.Bytes(), 0o600)
	parent := t.TempDir()
	destination := filepath.Join(parent, "work")
	if _, err := readArchive(backup, testPassword, destination); err == nil {
		t.Error("a crafted archive was accepted")
	}
	if _, err := os.Stat(filepath.Join(parent, "escape")); err == nil {
		t.Error("a file was written outside the work folder")
	}
}

func TestRemoveOldBackupsKeepsNewest(t *testing.T) {
	folder := t.TempDir()
	names := []string{"zeld-backup-2026-12-01-000000.tar.age", "zeld-backup-2026-12-02-000000.tar.age",
		"zeld-backup-2026-12-03-000000.tar.age", "notes.txt", "zeld-backup-2026-11-30-000000-before-update.tar.age"}
	for _, name := range names {
		os.WriteFile(filepath.Join(folder, name), nil, 0o600)
	}
	removeOldBackups(folder, 2)
	left, _ := os.ReadDir(folder)
	// The backup made before an update is older than all, but it is the way back and stays
	if len(left) != 4 || left[0].Name() != "notes.txt" || left[1].Name() != names[4] || left[2].Name() != names[1] {
		t.Errorf("left: %v", left)
	}
}
