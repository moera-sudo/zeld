// SPDX-License-Identifier: AGPL-3.0-or-later

// zeld install: asks two or three questions, writes the settings and starts Zeld.
package main

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
)

// Startup includes database migrations and the first wallet start, so it is allowed to be slow
const startTimeoutSeconds = 600

type installOptions struct {
	dir         string
	domain      string
	ip          string
	port        int
	composeFrom string
	yes         bool
}

func runInstall(args []string) error {
	flags, dir := newFlags("install", "install [options]")
	options := installOptions{}
	flags.StringVar(&options.domain, "domain", "", "domain for HTTPS, e.g. pay.example.com")
	flags.StringVar(&options.ip, "ip", "", "IP address employees open when there is no domain, found automatically")
	flags.IntVar(&options.port, "port", 443, "HTTPS port of the web app when there is no domain")
	flags.StringVar(&options.composeFrom, "compose", "", "use this docker-compose.yml instead of the release one")
	flags.BoolVar(&options.yes, "yes", false, "do not ask questions, use the options and defaults")
	if err := parseNoArgs(flags, args); err != nil {
		return err
	}
	options.dir = *dir

	fmt.Println(bold("Installing Zeld " + version + " (Zcash testnet)"))
	fmt.Println()
	if err := checkInstallRequirements(); err != nil {
		return err
	}
	target, err := chooseInstallDir(options)
	if err != nil {
		return err
	}
	settings, err := chooseAccess(options)
	if err != nil {
		return err
	}
	settings.version = version

	fmt.Println()
	fmt.Println("Zeld will be installed to " + bold(target) + " and opened at " + bold(settings.publicURL))
	if !options.yes {
		proceed, err := confirm("Install now?", true)
		if err != nil {
			return err
		}
		if !proceed {
			return errCancelled
		}
	}
	fmt.Println()
	if err := writeInstallation(target, settings, options.composeFrom); err != nil {
		return err
	}
	return startNewInstallation(installation{dir: target}, settings)
}

func checkInstallRequirements() error {
	dockerVersion, composeVersion, err := checkDocker()
	var problem dockerProblem
	if errors.As(err, &problem) {
		bad("Docker", problem.reason)
		hint("%s", problem.fix)
		return errors.New("fix the problem above and run zeld install again")
	}
	ok("Docker", dockerVersion+", compose "+composeVersion)
	return nil
}

func defaultInstallDir() string {
	if os.Geteuid() == 0 {
		return systemDir
	}
	home, err := os.UserHomeDir()
	if err != nil {
		return systemDir
	}
	return filepath.Join(home, "zeld")
}

func chooseInstallDir(options installOptions) (string, error) {
	dir := options.dir
	if dir == "" {
		dir = defaultInstallDir()
		if !options.yes {
			answer, err := ask("Installation folder", dir)
			if err != nil {
				return "", err
			}
			dir = answer
		}
	}
	dir, err := filepath.Abs(dir)
	if err != nil {
		return "", err
	}
	for _, name := range []string{composeFile, envFile} {
		if _, err := os.Stat(filepath.Join(dir, name)); err == nil {
			return "", fmt.Errorf("%s already has %s. Zeld is installed there: use zeld status or zeld start", dir, name)
		}
	}
	return dir, nil
}

func chooseAccess(options installOptions) (installSettings, error) {
	useDomain := options.domain != ""
	if !useDomain && !options.yes {
		fmt.Println()
		choice, err := choose("How will employees open Zeld?", []string{
			"Only inside the office network or VPN, by IP (simplest, HTTPS with an own certificate)",
			"By a domain name with automatic HTTPS (recommended for remote employees)",
		})
		if err != nil {
			return installSettings{}, err
		}
		useDomain = choice == 1
	}
	if useDomain {
		return chooseDomain(options)
	}
	return chooseIPAccess(options)
}

func chooseDomain(options installOptions) (installSettings, error) {
	for {
		input := options.domain
		if input == "" {
			answer, err := ask("Domain name, e.g. pay.example.com", "")
			if err != nil {
				return installSettings{}, err
			}
			input = answer
		}
		domain, err := normalizeDomain(input)
		if err != nil {
			bad("Domain", err.Error())
			if options.yes || options.domain != "" {
				return installSettings{}, errors.New("pass a valid --domain")
			}
			continue
		}
		if err := checkDomain(domain, options.yes); err != nil {
			return installSettings{}, err
		}
		return installSettings{host: domain, httpPort: 80, httpsPort: 443, publicURL: "https://" + domain}, nil
	}
}

// checkDomain warns about DNS and busy ports, HTTPS certificates cannot be issued without them
func checkDomain(domain string, yes bool) error {
	addresses, pointsHere, err := domainPointsHere(domain)
	switch {
	case err != nil:
		warn("DNS", "the domain is not found yet")
		hint("Create an A record for %s with the public IP of this server.", domain)
	case pointsHere:
		ok("DNS", "points to this server")
	default:
		warn("DNS", "points to "+strings.Join(addresses, ", "))
		hint("This is fine if the server is behind a router that forwards ports 80 and 443 here.")
	}
	portsFree := true
	for _, port := range []int{80, 443} {
		if portInUse(port) {
			bad(fmt.Sprintf("Port %d", port), "already used by another program")
			portsFree = false
		}
	}
	if !portsFree {
		hint("HTTPS needs ports 80 and 443. Stop the other web server or install by IP on another port.")
		return errors.New("ports 80 and 443 must be free")
	}
	ok("Ports 80, 443", "free")
	if err != nil && !yes {
		proceed, err := confirm("Continue anyway? The certificate is issued once DNS works", false)
		if err != nil {
			return err
		}
		if !proceed {
			return errCancelled
		}
	}
	return nil
}

func chooseIPAccess(options installOptions) (installSettings, error) {
	ip, err := chooseIP(options)
	if err != nil {
		return installSettings{}, err
	}
	port, err := chooseHTTPSPort(options)
	if err != nil {
		return installSettings{}, err
	}
	// The plain HTTP port only redirects to HTTPS, any free one will do
	httpPort := firstFreePort(80, 8080, 8081, 8000)
	if httpPort == 0 {
		return installSettings{}, errors.New("ports 80, 8080, 8081 and 8000 are all used, free one of them")
	}
	url := "https://" + ip
	if port != 443 {
		url += ":" + strconv.Itoa(port)
	}
	settings := installSettings{host: ip, ownCertificate: true, httpPort: httpPort, httpsPort: port, publicURL: url}
	return settings, nil
}

// chooseIP asks for the address, because the certificate is issued for exactly this address
func chooseIP(options installOptions) (string, error) {
	input := valueOr(options.ip, lanIP())
	for {
		if !options.yes && options.ip == "" {
			answer, err := ask("IP address of this server that employees open", input)
			if err != nil {
				return "", err
			}
			input = answer
		}
		ip, err := normalizeIP(input)
		if err == nil {
			ok("IP address", ip)
			hint("The address must not change: reserve it for this server in the router (DHCP reservation).")
			return ip, nil
		}
		bad("IP address", err.Error())
		if options.yes || options.ip != "" {
			return "", errors.New("pass a valid --ip")
		}
		input = lanIP()
	}
}

func chooseHTTPSPort(options installOptions) (int, error) {
	port := options.port
	for {
		if !options.yes {
			answer, err := ask("HTTPS port", strconv.Itoa(port))
			if err != nil {
				return 0, err
			}
			port, err = strconv.Atoi(answer)
			if err != nil || port < 1 || port > 65535 {
				fmt.Println("Please enter a number from 1 to 65535.")
				port = options.port
				continue
			}
		}
		if portInUse(port) {
			bad(fmt.Sprintf("Port %d", port), "already used by another program")
			if options.yes {
				return 0, errors.New("choose another --port")
			}
			port = 8443
			continue
		}
		ok(fmt.Sprintf("Port %d", port), "free")
		return port, nil
	}
}

func writeInstallation(dir string, settings installSettings, composeFrom string) error {
	// Only the owner may read the folder, .env inside holds the keys to the data
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return fmt.Errorf("cannot create %s: %w", dir, err)
	}
	compose, err := loadComposeFile(composeFrom, version)
	if err != nil {
		return err
	}
	if err := os.WriteFile(filepath.Join(dir, composeFile), compose, 0o644); err != nil {
		return err
	}
	ok("Configuration", "docker-compose.yml")
	if err := writeEnvFile(filepath.Join(dir, envFile), settings); err != nil {
		return err
	}
	ok("Secrets", "generated into .env")
	return nil
}

func startNewInstallation(inst installation, settings installSettings) error {
	fmt.Println("Downloading and starting Zeld, the first start takes a few minutes...")
	// Only missing images are downloaded, so locally built ones work too
	err := inst.compose("up", "-d", "--pull", "missing", "--wait", "--wait-timeout", strconv.Itoa(startTimeoutSeconds))
	if err != nil {
		hint("See what went wrong: zeld logs. After fixing it run zeld start.")
		return err
	}
	ok("Zeld", "started")
	code, err := newSetupCode(inst)
	if err != nil {
		warn("Setup code", "not received, run zeld setup-code")
	}

	fmt.Println()
	fmt.Println(bold("Zeld is ready."))
	fmt.Println("1. Open " + bold(settings.publicURL) + " in a browser.")
	if settings.ownCertificate {
		fmt.Println("   The browser warns about the certificate until its authority is installed on the computer:")
		fmt.Println("   run " + bold("zeld certificate") + " and follow the steps. Then the warning disappears.")
	}
	if code != "" {
		fmt.Println("2. Enter the setup code: " + bold(code))
	}
	fmt.Println()
	fmt.Println(yellow("!") + " Back up " + filepath.Join(inst.dir, envFile) + " now and keep it secret:")
	fmt.Println("  without it the encrypted data cannot be read, even from a database backup.")
	fmt.Println()
	fmt.Println("Useful commands: zeld status, zeld logs, zeld stop, zeld start")
	return nil
}
