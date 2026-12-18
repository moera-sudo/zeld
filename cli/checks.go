// SPDX-License-Identifier: AGPL-3.0-or-later

// Checks of the server: Docker, free ports, network addresses, DNS and disk space.
package main

import (
	"bytes"
	"errors"
	"fmt"
	"net"
	"os/exec"
	"regexp"
	"strings"
	"syscall"
	"time"
)

// dockerProblem explains why Docker cannot be used and what to do about it
type dockerProblem struct {
	reason, fix string
}

func (problem dockerProblem) Error() string { return problem.reason }

// checkDocker returns the versions of the Docker server and the compose plugin
func checkDocker() (dockerVersion, composeVersion string, err error) {
	if _, err := exec.LookPath("docker"); err != nil {
		return "", "", dockerProblem{"Docker is not installed",
			"Install Docker Engine: https://docs.docker.com/engine/install/"}
	}
	dockerVersion, err = commandOutput("docker", "version", "--format", "{{.Server.Version}}")
	if err != nil {
		if strings.Contains(err.Error(), "permission denied") {
			return "", "", dockerProblem{"No permission to use Docker",
				"Run zeld with sudo, or add your user to the docker group and sign in again"}
		}
		return "", "", dockerProblem{"Docker is not running", "Start it: sudo systemctl start docker"}
	}
	composeVersion, err = commandOutput("docker", "compose", "version", "--short")
	if err != nil {
		return "", "", dockerProblem{"Docker Compose plugin is missing",
			"Install it: https://docs.docker.com/compose/install/linux/"}
	}
	return dockerVersion, composeVersion, nil
}

func commandOutput(name string, args ...string) (string, error) {
	var stdout, stderr bytes.Buffer
	cmd := exec.Command(name, args...)
	cmd.Stdout, cmd.Stderr = &stdout, &stderr
	if err := cmd.Run(); err != nil {
		return "", fmt.Errorf("%s: %s", err, strings.TrimSpace(stderr.String()))
	}
	return strings.TrimSpace(stdout.String()), nil
}

// portInUse connects instead of listening, so ports below 1024 can be checked without root
func portInUse(port int) bool {
	conn, err := net.DialTimeout("tcp", fmt.Sprintf("127.0.0.1:%d", port), 500*time.Millisecond)
	if err != nil {
		return false
	}
	conn.Close()
	return true
}

// localIPs are the IPv4 addresses of this server, without the loopback one
func localIPs() []net.IP {
	var ips []net.IP
	addresses, err := net.InterfaceAddrs()
	if err != nil {
		return nil
	}
	for _, address := range addresses {
		network, isIP := address.(*net.IPNet)
		if isIP && !network.IP.IsLoopback() && network.IP.To4() != nil {
			ips = append(ips, network.IP)
		}
	}
	return ips
}

// lanIP picks the address other computers of the office network most likely use
func lanIP() string {
	// The address of the route to the internet, Docker bridges are private too but nobody reaches them.
	// A UDP dial sends no packets
	if conn, err := net.Dial("udp", "1.1.1.1:80"); err == nil {
		ip := conn.LocalAddr().(*net.UDPAddr).IP
		conn.Close()
		if ip.IsPrivate() {
			return ip.String()
		}
	}
	ips := localIPs()
	for _, ip := range ips {
		if ip.IsPrivate() {
			return ip.String()
		}
	}
	if len(ips) > 0 {
		return ips[0].String()
	}
	return "127.0.0.1"
}

// normalizeIP accepts an IPv4 address of this server or of the router in front of it
func normalizeIP(input string) (string, error) {
	ip := net.ParseIP(strings.TrimSpace(input))
	if ip == nil || ip.To4() == nil {
		return "", errors.New("this does not look like an IPv4 address, e.g. 192.168.1.10")
	}
	if ip.IsLoopback() || ip.IsUnspecified() {
		return "", errors.New("other computers cannot open this address, use the address of the server in the network")
	}
	return ip.String(), nil
}

// firstFreePort returns the first port from the list that no program uses, or 0
func firstFreePort(ports ...int) int {
	for _, port := range ports {
		if !portInUse(port) {
			return port
		}
	}
	return 0
}

var domainPattern = regexp.MustCompile(`^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$`)

// normalizeDomain accepts what people usually paste: a URL, upper case or a trailing slash
func normalizeDomain(input string) (string, error) {
	domain := strings.ToLower(strings.TrimSpace(input))
	domain = strings.TrimPrefix(strings.TrimPrefix(domain, "https://"), "http://")
	domain = strings.TrimSuffix(domain, "/")
	if !domainPattern.MatchString(domain) {
		return "", errors.New("this does not look like a domain name, e.g. pay.example.com")
	}
	return domain, nil
}

// domainPointsHere resolves the domain and tells whether one of its addresses belongs to this server.
// Behind NAT the public address is not on any interface, so false is only a warning.
func domainPointsHere(domain string) (addresses []string, pointsHere bool, err error) {
	addresses, err = net.LookupHost(domain)
	if err != nil {
		return nil, false, err
	}
	for _, address := range addresses {
		for _, ip := range localIPs() {
			if ip.Equal(net.ParseIP(address)) {
				return addresses, true, nil
			}
		}
	}
	return addresses, false, nil
}

func freeDiskBytes(dir string) (uint64, error) {
	var stats syscall.Statfs_t
	if err := syscall.Statfs(dir, &stats); err != nil {
		return 0, err
	}
	return stats.Bavail * uint64(stats.Bsize), nil
}

func formatBytes(bytes uint64) string {
	const gigabyte = 1 << 30
	const megabyte = 1 << 20
	switch {
	case bytes >= gigabyte:
		return fmt.Sprintf("%.1f GB", float64(bytes)/gigabyte)
	case bytes >= megabyte:
		return fmt.Sprintf("%d MB", bytes/megabyte)
	default:
		return fmt.Sprintf("%d KB", bytes>>10)
	}
}
