// SPDX-License-Identifier: AGPL-3.0-or-later

// zeld status: services, wallet, setup progress and disk space, without amounts or addresses.
package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"slices"
	"strings"
)

// Below this the database and the wallet may stop writing, which can break a payout record
const lowDiskBytes = 2 << 30

// serviceState is one line of docker compose ps
type serviceState struct {
	Service  string
	State    string
	Health   string
	ExitCode int
}

// serverStatus is printed by python -m src.cli status inside the api container
type serverStatus struct {
	SetupStep   *string `json:"setup_step"`
	WalletError *string `json:"wallet_error"`
	Wallet      *struct {
		Connected     bool `json:"connected"`
		Initialized   bool `json:"initialized"`
		Locked        bool `json:"locked"`
		Synced        bool `json:"synced"`
		ChainHeight   int  `json:"chain_height"`
		ScannedHeight int  `json:"scanned_height"`
	} `json:"wallet"`
}

var errNotHealthy = errors.New("some parts of Zeld are not working, see above")

func runStatus(args []string) error {
	flags, dir := newFlags("status", "status [--dir DIR]")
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
	fmt.Println(bold("Zeld "+valueOr(settings["ZELD_VERSION"], "(development)")) + " in " + inst.dir)
	fmt.Println()

	healthy := printServices(inst)
	if healthy {
		healthy = printServerStatus(inst) && healthy
	}
	healthy = printDisk(inst.dir) && healthy
	printAutobackup(inst, false)
	if url := settings["ZELD_PUBLIC_URL"]; url != "" {
		fmt.Println()
		fmt.Println("Open " + bold(url))
	}
	if !healthy {
		return errNotHealthy
	}
	return nil
}

func valueOr(value, fallback string) string {
	if value == "" {
		return fallback
	}
	return value
}

// parseServices accepts both formats of docker compose ps: one JSON object per line or an array
func parseServices(output []byte) ([]serviceState, error) {
	output = bytes.TrimSpace(output)
	if len(output) == 0 {
		return nil, nil
	}
	var services []serviceState
	if output[0] == '[' {
		err := json.Unmarshal(output, &services)
		return services, err
	}
	for _, line := range bytes.Split(output, []byte("\n")) {
		var service serviceState
		if err := json.Unmarshal(line, &service); err != nil {
			return nil, err
		}
		services = append(services, service)
	}
	return services, nil
}

// printServices returns false when a service that should run does not run
func printServices(inst installation) bool {
	expected, err := inst.composeOutput("config", "--services")
	if err != nil {
		bad("Configuration", err.Error())
		return false
	}
	output, err := inst.composeOutput("ps", "--all", "--format", "json")
	if err != nil {
		bad("Docker", err.Error())
		return false
	}
	services, err := parseServices(output)
	if err != nil {
		bad("Docker", "cannot read the list of services: "+err.Error())
		return false
	}
	healthy := true
	for _, name := range strings.Fields(string(expected)) {
		index := slices.IndexFunc(services, func(s serviceState) bool { return s.Service == name })
		if index < 0 {
			bad(name, "not started")
			healthy = false
			continue
		}
		healthy = printService(services[index]) && healthy
	}
	if !healthy {
		hint("Start Zeld: zeld start. If it keeps failing, see zeld logs.")
	}
	return healthy
}

func printService(service serviceState) bool {
	switch {
	case service.State == "exited" && service.ExitCode == 0:
		bad(service.Service, "stopped")
		return false
	case service.State != "running":
		bad(service.Service, fmt.Sprintf("%s (exit code %d)", service.State, service.ExitCode))
		return false
	case service.Health == "unhealthy":
		bad(service.Service, "running, but not healthy")
		return false
	case service.Health == "starting":
		warn(service.Service, "starting")
		return true
	default:
		ok(service.Service, "running")
		return true
	}
}

func printServerStatus(inst installation) bool {
	output, err := inst.composeOutput("exec", "-T", "api", "python", "-m", "src.cli", "status")
	var status serverStatus
	if err == nil {
		err = json.Unmarshal(bytes.TrimSpace(output), &status)
	}
	if err != nil {
		warn("Wallet", "the API did not answer yet")
		return true
	}
	fmt.Println()
	if status.Wallet == nil {
		bad("Wallet", "not reachable ("+valueOr(deref(status.WalletError), "unknown error")+")")
		hint("See zeld logs wallet.")
		return false
	}
	printSetup(deref(status.SetupStep))
	return printWallet(status)
}

func deref(value *string) string {
	if value == nil {
		return ""
	}
	return *value
}

func printSetup(step string) {
	if step == "completed" {
		ok("Setup", "completed")
		return
	}
	warn("Setup", "not finished, current step: "+strings.ReplaceAll(step, "_", " "))
	if step == "company" {
		hint("Open Zeld in a browser and enter the setup code. Lost it? Run zeld setup-code.")
	} else {
		hint("Open Zeld in a browser and sign in as the accountant to continue.")
	}
}

func printWallet(status serverStatus) bool {
	wallet := status.Wallet
	healthy := true
	if wallet.Connected {
		ok("Zcash network", "connected")
	} else {
		bad("Zcash network", "cannot reach lightwalletd")
		hint("Check the internet connection of the server.")
		healthy = false
	}
	if !wallet.Initialized {
		warn("Wallet", "not created yet, the setup wizard creates it")
		return healthy
	}
	if wallet.Synced {
		ok("Wallet sync", fmt.Sprintf("block %d", wallet.ScannedHeight))
	} else {
		warn("Wallet sync", fmt.Sprintf("block %d of %d", wallet.ScannedHeight, wallet.ChainHeight))
	}
	if wallet.Locked {
		warn("Wallet", "locked, payouts wait")
		hint("The accountant unlocks it in the web app with the wallet password.")
	} else {
		ok("Wallet", "unlocked")
	}
	return healthy
}

func printDisk(dir string) bool {
	fmt.Println()
	free, err := freeDiskBytes(dir)
	if err != nil {
		warn("Disk", "cannot check free space")
		return true
	}
	if free < lowDiskBytes {
		bad("Disk", formatBytes(free)+" free")
		hint("Free some space: the database and the wallet need room to write payout records.")
		return false
	}
	ok("Disk", formatBytes(free)+" free")
	return true
}
