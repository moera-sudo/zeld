// SPDX-License-Identifier: AGPL-3.0-or-later

package main

import (
	"os"
	"path/filepath"
	"testing"
)

func makeInstallation(t *testing.T, files ...string) string {
	t.Helper()
	dir := t.TempDir()
	for _, name := range files {
		if err := os.WriteFile(filepath.Join(dir, name), nil, 0o600); err != nil {
			t.Fatal(err)
		}
	}
	return dir
}

func TestFindInstallationByFlag(t *testing.T) {
	dir := makeInstallation(t, composeFile, envFile)
	inst, err := findInstallation(dir)
	if err != nil || inst.dir != dir {
		t.Errorf("got %q, %v", inst.dir, err)
	}
}

func TestFindInstallationNeedsBothFiles(t *testing.T) {
	dir := makeInstallation(t, composeFile)
	if _, err := findInstallation(dir); err == nil {
		t.Error("a folder without .env was accepted")
	}
}

func TestFindInstallationFromEnvironment(t *testing.T) {
	dir := makeInstallation(t, composeFile, envFile)
	t.Setenv("ZELD_DIR", dir)
	t.Chdir(t.TempDir())
	inst, err := findInstallation("")
	if err != nil || inst.dir != dir {
		t.Errorf("got %q, %v", inst.dir, err)
	}
}

func TestParseServicesBothFormats(t *testing.T) {
	lines := []byte(`{"Service":"api","State":"running","Health":"healthy","ExitCode":0}
{"Service":"db","State":"exited","Health":"","ExitCode":1}`)
	array := []byte(`[{"Service":"api","State":"running","Health":"healthy","ExitCode":0},` +
		`{"Service":"db","State":"exited","Health":"","ExitCode":1}]`)
	for _, output := range [][]byte{lines, array} {
		services, err := parseServices(output)
		if err != nil || len(services) != 2 || services[1].Service != "db" || services[1].ExitCode != 1 {
			t.Errorf("got %+v, %v", services, err)
		}
	}
	if services, err := parseServices([]byte("  \n")); err != nil || services != nil {
		t.Errorf("empty output: %+v, %v", services, err)
	}
}

func TestOptionsAfterArguments(t *testing.T) {
	flags, dir := newFlags("logs", "logs")
	tail := flags.Int("tail", 100, "")
	positional, err := parseArgs(flags, []string{"api", "--tail", "3", "--dir", "/srv/zeld"})
	if err != nil || len(positional) != 1 || positional[0] != "api" || *tail != 3 || *dir != "/srv/zeld" {
		t.Errorf("got %v, tail %d, dir %q, %v", positional, *tail, *dir, err)
	}
}

func TestUnexpectedArgumentIsRejected(t *testing.T) {
	flags, _ := newFlags("status", "status")
	if err := parseNoArgs(flags, []string{"extra"}); err == nil {
		t.Error("an unexpected argument was accepted")
	}
}
