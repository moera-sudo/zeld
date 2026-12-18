// SPDX-License-Identifier: AGPL-3.0-or-later

// Backup archive: a tar file encrypted with a password by age (https://age-encryption.org).
package main

import (
	"archive/tar"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"slices"
	"time"

	"filippo.io/age"
)

// Version of the archive layout, restore refuses layouts it does not know
const backupFormat = 1

// Names inside the archive
const (
	manifestName = "manifest.json"
	databaseName = "database.dump"
	envName      = "env"
	walletFolder = "wallet"
)

// Only these files are accepted from an archive, so a crafted one cannot write anywhere else
var walletFiles = []string{"seed.age", "zeld.sqlite", "wallet.sqlite"}

type manifest struct {
	Format      int       `json:"format"`
	ZeldVersion string    `json:"zeld_version"`
	CreatedAt   time.Time `json:"created_at"`
	HasWallet   bool      `json:"has_wallet"`
}

// archiveEntry is a file on disk and its name inside the archive
type archiveEntry struct {
	path, name string
}

func allowedArchiveName(name string) bool {
	if slices.Contains([]string{manifestName, databaseName, envName, composeFile}, name) {
		return true
	}
	folder, file := filepath.Split(name)
	return folder == walletFolder+"/" && slices.Contains(walletFiles, file)
}

func writeArchive(output io.Writer, password string, info manifest, entries []archiveEntry) error {
	recipient, err := age.NewScryptRecipient(password)
	if err != nil {
		return err
	}
	encrypted, err := age.Encrypt(output, recipient)
	if err != nil {
		return err
	}
	archive := tar.NewWriter(encrypted)
	manifestJSON, err := json.MarshalIndent(info, "", "  ")
	if err != nil {
		return err
	}
	if err := addBytes(archive, manifestName, manifestJSON); err != nil {
		return err
	}
	for _, entry := range entries {
		if err := addFile(archive, entry); err != nil {
			return fmt.Errorf("cannot add %s: %w", entry.name, err)
		}
	}
	if err := archive.Close(); err != nil {
		return err
	}
	// Close writes the end of the encrypted stream, without it the archive is broken
	return encrypted.Close()
}

func addBytes(archive *tar.Writer, name string, content []byte) error {
	header := &tar.Header{Name: name, Mode: 0o600, Size: int64(len(content)), ModTime: time.Now()}
	if err := archive.WriteHeader(header); err != nil {
		return err
	}
	_, err := archive.Write(content)
	return err
}

func addFile(archive *tar.Writer, entry archiveEntry) error {
	file, err := os.Open(entry.path)
	if err != nil {
		return err
	}
	defer file.Close()
	info, err := file.Stat()
	if err != nil {
		return err
	}
	header := &tar.Header{Name: entry.name, Mode: 0o600, Size: info.Size(), ModTime: info.ModTime()}
	if err := archive.WriteHeader(header); err != nil {
		return err
	}
	_, err = io.Copy(archive, file)
	return err
}

var errWrongPassword = errors.New("wrong backup password, or the file is not a Zeld backup")

// readArchive decrypts the archive into a folder and returns its manifest
func readArchive(path, password, destination string) (manifest, error) {
	var info manifest
	file, err := os.Open(path)
	if err != nil {
		return info, err
	}
	defer file.Close()
	identity, err := age.NewScryptIdentity(password)
	if err != nil {
		return info, err
	}
	decrypted, err := age.Decrypt(file, identity)
	if err != nil {
		return info, errWrongPassword
	}
	archive := tar.NewReader(decrypted)
	for {
		header, err := archive.Next()
		if errors.Is(err, io.EOF) {
			break
		}
		if err != nil {
			return info, fmt.Errorf("the backup is damaged: %w", err)
		}
		if header.Typeflag != tar.TypeReg || !allowedArchiveName(header.Name) {
			return info, fmt.Errorf("the backup has an unexpected entry %q", header.Name)
		}
		if err := extractFile(archive, filepath.Join(destination, header.Name)); err != nil {
			return info, err
		}
	}
	manifestJSON, err := os.ReadFile(filepath.Join(destination, manifestName))
	if err != nil {
		return info, errors.New("the backup has no manifest")
	}
	if err := json.Unmarshal(manifestJSON, &info); err != nil {
		return info, fmt.Errorf("the backup manifest is damaged: %w", err)
	}
	if info.Format != backupFormat {
		return info, fmt.Errorf("the backup format %d is not supported, update zeld", info.Format)
	}
	for _, required := range []string{databaseName, envName, composeFile} {
		if _, err := os.Stat(filepath.Join(destination, required)); err != nil {
			return info, fmt.Errorf("the backup has no %s", required)
		}
	}
	return info, nil
}

func extractFile(source io.Reader, path string) error {
	if err := os.MkdirAll(filepath.Dir(path), 0o700); err != nil {
		return err
	}
	file, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_TRUNC, 0o600)
	if err != nil {
		return err
	}
	if _, err := io.Copy(file, source); err != nil {
		file.Close()
		return err
	}
	return file.Close()
}
