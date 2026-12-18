// SPDX-License-Identifier: AGPL-3.0-or-later

package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestSystemdQuote(t *testing.T) {
	cases := map[string]string{
		"/opt/zeld":         "/opt/zeld",
		"/home/a b/zeld":    `"/home/a b/zeld"`,
		`/x/"quoted"`:       `"/x/\"quoted\""`,
		"/x/100%":           `"/x/100%%"`,
		"/x/$HOME":          `"/x/$$HOME"`,
		`/x/back\slash dir`: `"/x/back\\slash dir"`,
	}
	for input, expected := range cases {
		if quoted := systemdQuote(input); quoted != expected {
			t.Errorf("systemdQuote(%q) = %s, want %s", input, quoted, expected)
		}
	}
}

func TestBackupScheduleCheck(t *testing.T) {
	inst := installation{dir: t.TempDir()}
	schedule, err := backupSchedule{at: "03:00", keep: 7}.check(inst)
	if err != nil || schedule.folder != filepath.Join(inst.dir, backupsFolder) {
		t.Errorf("default schedule: %+v, %v", schedule, err)
	}
	for _, bad := range []backupSchedule{{at: "3:00", keep: 1}, {at: "24:00", keep: 1}, {at: "03:00", keep: 0}} {
		if _, err := bad.check(inst); err == nil {
			t.Errorf("%+v was accepted", bad)
		}
	}
}

func TestUnitSettingReadsZeldLines(t *testing.T) {
	path := filepath.Join(t.TempDir(), "zeld-backup.service")
	os.WriteFile(path, []byte("[Service]\nX-ZeldInstallation=/opt/zeld\nX-ZeldBackups=/mnt/disk\n"), 0o600)
	if value := unitSetting(path, "X-ZeldBackups"); value != "/mnt/disk" {
		t.Errorf("X-ZeldBackups = %q", value)
	}
	if value := unitSetting(path, "X-Missing"); value != "" {
		t.Errorf("a missing key gave %q", value)
	}
}

func TestBackupTarget(t *testing.T) {
	inst := installation{dir: t.TempDir()}
	folder, target := backupTarget(inst, "")
	if folder != filepath.Join(inst.dir, backupsFolder) || filepath.Dir(target) != folder {
		t.Errorf("default: %s %s", folder, target)
	}
	disk := t.TempDir()
	if folder, target := backupTarget(inst, disk); folder != disk || filepath.Dir(target) != disk {
		t.Errorf("existing folder: %s %s", folder, target)
	}
	file := filepath.Join(disk, "my.tar.age")
	if folder, target := backupTarget(inst, file); folder != "" || target != file {
		t.Errorf("chosen file: %q %s", folder, target)
	}
}
