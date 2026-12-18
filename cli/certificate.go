// SPDX-License-Identifier: AGPL-3.0-or-later

// zeld certificate: exports the own certificate authority of Caddy so office computers trust HTTPS by IP.
package main

import (
	"crypto/sha256"
	"crypto/x509"
	"encoding/pem"
	"errors"
	"fmt"
	"net"
	"os"
	"path/filepath"
	"strings"
)

const (
	caddyService = "caddy"
	// Where Caddy keeps the root of its internal authority, inside the caddy-data volume
	caddyRootCertificate = "/data/caddy/pki/authorities/local/root.crt"
)

func runCertificate(args []string) error {
	flags, dir := newFlags("certificate", "certificate [--output FILE]")
	output := flags.String("output", "", "where to save the certificate, by default the installation folder")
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
	host := settings["ZELD_HOST"]
	if net.ParseIP(host) == nil {
		ok("Certificate", "Zeld is opened by a domain with a Let's Encrypt certificate, nothing to install")
		return nil
	}
	exists, err := inst.hasService(caddyService)
	if err != nil {
		return err
	}
	if !exists {
		return errors.New("docker-compose.yml has no caddy service, HTTPS is configured outside Zeld")
	}
	certificate, err := copyRootCertificate(inst)
	if err != nil {
		return err
	}
	fingerprint, err := certificateFingerprint(certificate)
	if err != nil {
		return err
	}
	target := *output
	if target == "" {
		target = filepath.Join(inst.dir, "zeld-"+host+".crt")
	}
	// The certificate is public, only its private key that stays in Caddy is secret
	if err := os.WriteFile(target, certificate, 0o644); err != nil {
		return err
	}
	ok("Certificate", "saved to "+target)
	printCertificateSteps(fingerprint)
	return nil
}

func copyRootCertificate(inst installation) ([]byte, error) {
	work, err := os.MkdirTemp("", "zeld-certificate-")
	if err != nil {
		return nil, err
	}
	defer os.RemoveAll(work)
	local := filepath.Join(work, "root.crt")
	if _, err := inst.composeOutput("cp", caddyService+":"+caddyRootCertificate, local); err != nil {
		return nil, errors.New("Caddy has no certificate yet, start Zeld first: zeld start")
	}
	return os.ReadFile(local)
}

// certificateFingerprint is what people compare on the other computer to be sure the file is not replaced
func certificateFingerprint(content []byte) (string, error) {
	block, _ := pem.Decode(content)
	if block == nil || block.Type != "CERTIFICATE" {
		return "", errors.New("the file from Caddy is not a certificate")
	}
	certificate, err := x509.ParseCertificate(block.Bytes)
	if err != nil {
		return "", err
	}
	sum := sha256.Sum256(certificate.Raw)
	pairs := make([]string, len(sum))
	for i, b := range sum {
		pairs[i] = fmt.Sprintf("%02X", b)
	}
	return strings.Join(pairs, ":"), nil
}

func printCertificateSteps(fingerprint string) {
	fmt.Println()
	fmt.Println("Copy the file to every computer and phone that opens Zeld and install it as a trusted authority:")
	fmt.Println("  Windows   open the file, Install Certificate, Local Machine,")
	fmt.Println("            Place all certificates in: Trusted Root Certification Authorities")
	fmt.Println("  macOS     open the file, then in Keychain Access open it again, Trust, Always Trust")
	fmt.Println("  Linux     sudo cp FILE /usr/local/share/ca-certificates/ && sudo update-ca-certificates,")
	fmt.Println("            Firefox: Settings, Certificates, View Certificates, Authorities, Import")
	fmt.Println("  Android   Settings, Security, Encryption and credentials, Install a certificate, CA certificate")
	fmt.Println("  iPhone    open the file, install the profile in Settings, then General, About,")
	fmt.Println("            Certificate Trust Settings, turn it on")
	fmt.Println()
	fmt.Println("Before trusting it, check that the computer shows the same SHA-256 fingerprint:")
	fmt.Println("  " + bold(fingerprint))
	fmt.Println()
	fmt.Println(yellow("!") + " Install it only on computers of the company. Anyone with the key of this authority, which is")
	fmt.Println("  stored on the Zeld server, could imitate any site for these computers. Protect the server.")
}
