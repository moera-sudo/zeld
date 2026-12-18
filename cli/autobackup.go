// SPDX-License-Identifier: AGPL-3.0-or-later

// zeld autobackup: a systemd timer that runs zeld backup every day and keeps the newest copies.
package main

import (
	"errors"
	"fmt"
	"os"
	"os/exec"
	"os/user"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
)

const (
	backupUnit = "zeld-backup"
	// The password of scheduled backups, mode 0600 next to .env that is just as secret
	backupPasswordFile = "backup-password"
	defaultBackupTime  = "03:00"
	defaultBackupKeep  = 7
)

var timePattern = regexp.MustCompile(`^([01]\d|2[0-3]):[0-5]\d$`)

// timerScope is where the units live: system units for root, user units for everyone else
type timerScope struct {
	folder string
	user   bool
}

func (scope timerScope) systemctl(args ...string) *exec.Cmd {
	if scope.user {
		args = append([]string{"--user"}, args...)
	}
	return exec.Command("systemctl", args...)
}

func (scope timerScope) journalHint() string {
	if scope.user {
		return "journalctl --user -u " + backupUnit + " -n 50"
	}
	return "journalctl -u " + backupUnit + " -n 50"
}

func (scope timerScope) unitPath(suffix string) string {
	return filepath.Join(scope.folder, backupUnit+suffix)
}

func currentTimerScope() (timerScope, error) {
	if _, err := os.Stat("/run/systemd/system"); err != nil {
		return timerScope{}, errors.New("this server does not use systemd")
	}
	if os.Geteuid() == 0 {
		return timerScope{folder: "/etc/systemd/system"}, nil
	}
	home, err := os.UserHomeDir()
	if err != nil {
		return timerScope{}, err
	}
	return timerScope{folder: filepath.Join(home, ".config", "systemd", "user"), user: true}, nil
}

func runAutobackup(args []string) error {
	flags, dir := newFlags("autobackup", "autobackup [on|off|status] [--time HH:MM] [--keep N] [--output DIR]")
	at := flags.String("time", defaultBackupTime, "time of the daily backup, server time")
	keep := flags.Int("keep", defaultBackupKeep, "how many newest backups to keep")
	output := flags.String("output", "", "folder for the backups, e.g. a mounted disk, by default the backups folder")
	passwordFile := flags.String("password-file", "", "take the backup password from this file instead of asking")
	positional, err := parseArgs(flags, args)
	if err != nil {
		return err
	}
	if len(positional) > 1 {
		return errors.New("choose one of: on, off, status")
	}
	inst, err := findInstallation(*dir)
	if err != nil {
		return err
	}
	action := "status"
	if len(positional) == 1 {
		action = positional[0]
	}
	switch action {
	case "on":
		return enableAutobackup(inst, backupSchedule{*at, *keep, *output}, *passwordFile)
	case "off":
		return disableAutobackup()
	case "status":
		printAutobackup(inst, true)
		return nil
	default:
		return fmt.Errorf("unknown action %q, choose one of: on, off, status", action)
	}
}

type backupSchedule struct {
	at     string
	keep   int
	folder string
}

func (schedule backupSchedule) check(inst installation) (backupSchedule, error) {
	if !timePattern.MatchString(schedule.at) {
		return schedule, fmt.Errorf("%q is not a time, e.g. 03:00", schedule.at)
	}
	if schedule.keep < 1 {
		return schedule, errors.New("--keep must be at least 1")
	}
	if schedule.folder == "" {
		schedule.folder = filepath.Join(inst.dir, backupsFolder)
	}
	folder, err := filepath.Abs(schedule.folder)
	if err != nil {
		return schedule, err
	}
	schedule.folder = folder
	return schedule, os.MkdirAll(folder, 0o700)
}

func enableAutobackup(inst installation, schedule backupSchedule, passwordFile string) error {
	schedule, err := schedule.check(inst)
	if err != nil {
		return err
	}
	program, err := installedProgram()
	if err != nil {
		return err
	}
	savedPassword, err := saveBackupPassword(inst, passwordFile)
	if err != nil {
		return err
	}
	command := []string{program, "backup", "--dir", inst.dir, "--output", schedule.folder,
		"--password-file", savedPassword, "--keep", strconv.Itoa(schedule.keep)}
	scope, err := currentTimerScope()
	if err != nil {
		// Without systemd the same command goes to cron by hand
		warn("Auto-backup", err.Error())
		hour, minute, _ := strings.Cut(schedule.at, ":")
		hourNumber, _ := strconv.Atoi(hour)
		minuteNumber, _ := strconv.Atoi(minute)
		hint("Add this line with crontab -e:")
		fmt.Printf("  %d %d * * * %s\n", minuteNumber, hourNumber, strings.Join(command, " "))
		return nil
	}
	if err := writeBackupUnits(scope, inst, schedule, command); err != nil {
		return err
	}
	if err := scope.systemctl("daemon-reload").Run(); err != nil {
		return fmt.Errorf("systemctl daemon-reload failed: %w", err)
	}
	if output, err := scope.systemctl("enable", "--now", backupUnit+".timer").CombinedOutput(); err != nil {
		return fmt.Errorf("cannot start the timer: %s", strings.TrimSpace(string(output)))
	}
	ok("Auto-backup", "every day at "+schedule.at+", keeping "+strconv.Itoa(schedule.keep)+" newest in "+schedule.folder)
	if scope.user {
		keepUserTimersRunning()
	}
	return runFirstScheduledBackup(scope)
}

// installedProgram is the path the timer runs, a temporary build would disappear
func installedProgram() (string, error) {
	program, err := os.Executable()
	if err == nil {
		program, err = filepath.EvalSymlinks(program)
	}
	if err != nil {
		return "", fmt.Errorf("cannot find the zeld program: %w", err)
	}
	if strings.HasPrefix(program, os.TempDir()) || strings.Contains(program, "go-build") {
		return "", errors.New("zeld runs from a temporary folder, put it to /usr/local/bin first")
	}
	return program, nil
}

// saveBackupPassword keeps an existing password, so old and new backups open with the same one
func saveBackupPassword(inst installation, passwordFile string) (string, error) {
	saved := filepath.Join(inst.dir, backupPasswordFile)
	if _, err := os.Stat(saved); err == nil && passwordFile == "" {
		ok("Backup password", "the saved one is used, "+saved)
		return saved, nil
	}
	password, err := newBackupPassword(passwordFile)
	if err != nil {
		return "", err
	}
	temporary := saved + ".new"
	if err := os.WriteFile(temporary, []byte(password+"\n"), 0o600); err != nil {
		return "", err
	}
	if err := os.Rename(temporary, saved); err != nil {
		return "", err
	}
	ok("Backup password", "saved to "+saved)
	fmt.Println(yellow("!") + " Write the password down somewhere else too: if the server dies, this file dies with it")
	fmt.Println("  and the backups cannot be opened without the password.")
	return saved, nil
}

func writeBackupUnits(scope timerScope, inst installation, schedule backupSchedule, command []string) error {
	if err := os.MkdirAll(scope.folder, 0o755); err != nil {
		return err
	}
	quoted := make([]string, len(command))
	for i, arg := range command {
		quoted[i] = systemdQuote(arg)
	}
	home, _ := os.UserHomeDir()
	service := strings.Join([]string{
		"# Created by zeld autobackup on, remove with zeld autobackup off",
		"[Unit]",
		"Description=Zeld encrypted backup",
		"After=docker.service",
		"",
		"[Service]",
		"Type=oneshot",
		"Environment=NO_COLOR=1",
		"Environment=" + systemdQuote("HOME="+home),
		"ExecStart=" + strings.Join(quoted, " "),
		"X-ZeldInstallation=" + inst.dir,
		"X-ZeldBackups=" + schedule.folder,
		"",
	}, "\n")
	timer := strings.Join([]string{
		"# Created by zeld autobackup on, remove with zeld autobackup off",
		"[Unit]",
		"Description=Daily Zeld backup",
		"",
		"[Timer]",
		"OnCalendar=*-*-* " + schedule.at + ":00",
		// A server that was off at that time makes the backup when it starts
		"Persistent=true",
		"RandomizedDelaySec=5min",
		"",
		"[Install]",
		"WantedBy=timers.target",
		"",
	}, "\n")
	if err := os.WriteFile(scope.unitPath(".service"), []byte(service), 0o644); err != nil {
		return err
	}
	return os.WriteFile(scope.unitPath(".timer"), []byte(timer), 0o644)
}

// systemdQuote wraps an argument in double quotes when it has spaces or quotes
func systemdQuote(value string) string {
	if !strings.ContainsAny(value, " \t\"'\\%$") {
		return value
	}
	escaped := strings.NewReplacer(`\`, `\\`, `"`, `\"`, `%`, `%%`, `$`, `$$`).Replace(value)
	return `"` + escaped + `"`
}

// keepUserTimersRunning asks systemd to keep user timers when nobody is logged in
func keepUserTimersRunning() {
	current, err := user.Current()
	if err == nil {
		err = exec.Command("loginctl", "enable-linger", current.Username).Run()
	}
	if err != nil {
		warn("Auto-backup", "runs only while this user is logged in")
		hint("Ask an administrator to run: sudo loginctl enable-linger %s", valueOr(os.Getenv("USER"), "USER"))
	}
}

func runFirstScheduledBackup(scope timerScope) error {
	fmt.Println("Making the first backup now to check that everything works...")
	// A oneshot unit returns when the backup finishes
	if err := scope.systemctl("start", backupUnit+".service").Run(); err != nil {
		bad("First backup", "failed")
		hint("See why: %s", scope.journalHint())
		return errors.New("the timer is on, but the backup does not work yet")
	}
	ok("First backup", "done")
	fmt.Println()
	fmt.Println(yellow("!") + " Copy backups to another place regularly, or pass --output with a mounted disk:")
	fmt.Println("  a backup on the same disk dies together with it.")
	return nil
}

func disableAutobackup() error {
	scope, err := currentTimerScope()
	if err != nil {
		return err
	}
	if _, err := os.Stat(scope.unitPath(".timer")); err != nil {
		ok("Auto-backup", "already off")
		return nil
	}
	scope.systemctl("disable", "--now", backupUnit+".timer").Run()
	for _, suffix := range []string{".timer", ".service"} {
		if err := os.Remove(scope.unitPath(suffix)); err != nil && !os.IsNotExist(err) {
			return err
		}
	}
	scope.systemctl("daemon-reload").Run()
	ok("Auto-backup", "off, the backups made so far are kept")
	hint("The saved backup password stays in the installation folder, the old backups need it.")
	return nil
}

// unitProperties reads systemctl show output: one Key=value per line
func unitProperties(scope timerScope, unit string, names ...string) map[string]string {
	output, err := scope.systemctl("show", unit, "--property", strings.Join(names, ",")).Output()
	values := map[string]string{}
	if err != nil {
		return values
	}
	for _, line := range strings.Split(string(output), "\n") {
		if key, value, found := strings.Cut(line, "="); found {
			values[key] = value
		}
	}
	return values
}

// unitSetting reads one of the X-Zeld lines written by writeBackupUnits
func unitSetting(path, key string) string {
	content, err := os.ReadFile(path)
	if err != nil {
		return ""
	}
	for _, line := range strings.Split(string(content), "\n") {
		if value, found := strings.CutPrefix(line, key+"="); found {
			return value
		}
	}
	return ""
}

// printAutobackup shows the timer and the last run, a problem is a warning and not a failure.
// verbose adds the newest backup and hints
func printAutobackup(inst installation, verbose bool) {
	scope, err := currentTimerScope()
	if err != nil {
		if verbose {
			warn("Auto-backup", err.Error()+", use cron: zeld autobackup on prints the line")
		}
		return
	}
	servicePath := scope.unitPath(".service")
	if unitSetting(servicePath, "X-ZeldInstallation") != inst.dir {
		warn("Auto-backup", "off")
		hint("Turn it on: zeld autobackup on")
		return
	}
	timer := unitProperties(scope, backupUnit+".timer", "ActiveState", "NextElapseUSecRealtime")
	service := unitProperties(scope, backupUnit+".service", "Result", "ExecMainExitTimestamp", "ActiveState")
	if timer["ActiveState"] != "active" {
		warn("Auto-backup", "configured, but the timer is "+valueOr(timer["ActiveState"], "unknown"))
		hint("Turn it on again: zeld autobackup on")
		return
	}
	next := valueOr(timer["NextElapseUSecRealtime"], "unknown")
	switch {
	case service["ActiveState"] == "activating":
		ok("Auto-backup", "a backup is running now")
	case service["ExecMainExitTimestamp"] == "":
		ok("Auto-backup", "on, the first run "+next)
	case service["Result"] == "success":
		ok("Auto-backup", "last run "+service["ExecMainExitTimestamp"]+" succeeded, next "+next)
	default:
		warn("Auto-backup", "last run "+service["ExecMainExitTimestamp"]+" failed, next "+next)
		hint("See why: %s", scope.journalHint())
	}
	if verbose {
		printNewestBackup(unitSetting(servicePath, "X-ZeldBackups"))
	}
}

func printNewestBackup(folder string) {
	entries, err := os.ReadDir(folder)
	if err != nil {
		return
	}
	count, newest := 0, ""
	for _, entry := range entries {
		name := entry.Name()
		if strings.HasPrefix(name, backupPrefix) && strings.HasSuffix(name, backupSuffix) {
			count++
			newest = max(newest, name)
		}
	}
	if count == 0 {
		warn("Backups", "none yet in "+folder)
		return
	}
	ok("Backups", fmt.Sprintf("%d in %s, the newest %s", count, folder, newest))
}
