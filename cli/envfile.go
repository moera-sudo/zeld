// SPDX-License-Identifier: AGPL-3.0-or-later

// Creates and reads the .env file of an installation, including the generated secrets.
package main

import (
	"bufio"
	"crypto/rand"
	"encoding/base64"
	"encoding/hex"
	"fmt"
	"os"
	"strings"
	"time"
)

// installSettings are the answers given during zeld install
type installSettings struct {
	version string
	// Domain name or IP address, Caddy issues the HTTPS certificate for it
	host string
	// True for an IP address: Caddy signs the certificate with its own authority, not Let's Encrypt
	ownCertificate bool
	httpPort       int
	httpsPort      int
	publicURL      string
}

type envLine struct {
	key, value, comment string
}

func randomHex(bytes int) string {
	buffer := make([]byte, bytes)
	rand.Read(buffer)
	return hex.EncodeToString(buffer)
}

// fernetKey is the format of FIELD_ENCRYPTION_KEYS: 32 random bytes in URL-safe base64
func fernetKey() string {
	buffer := make([]byte, 32)
	rand.Read(buffer)
	return base64.URLEncoding.EncodeToString(buffer)
}

func envLines(settings installSettings) []envLine {
	return []envLine{
		{"ZELD_VERSION", settings.version, "Version of the Docker images, zeld update changes it"},
		{"ZELD_HOST", settings.host, hostComment(settings)},
		{"ZELD_HTTPS_PORT", fmt.Sprint(settings.httpsPort), "Port of the web app"},
		{"ZELD_HTTP_PORT", fmt.Sprint(settings.httpPort), "Plain HTTP port, it only redirects to HTTPS"},
		{"ZELD_PUBLIC_URL", settings.publicURL, "Address employees open, used in invite links"},
		{"CORS_ORIGINS", settings.publicURL, ""},
		{"ENVIRONMENT", "production", ""},
		{"LOG_LEVEL", "INFO", ""},
		{"WALLET_BACKEND", "http", "The real wallet on testnet"},
		{"COMPOSE_PROFILES", "wallet", ""},
		{"POSTGRES_PASSWORD", randomHex(24), "Secrets below are generated, do not change them"},
		{"JWT_SECRET", randomHex(32), ""},
		{"WALLET_TOKEN", randomHex(32), ""},
		{"FIELD_ENCRYPTION_KEYS", fernetKey(),
			"!Critically dangerous: without this key the encrypted data in the database cannot be read"},
	}
}

func hostComment(settings installSettings) string {
	if settings.ownCertificate {
		return "IP address of the server, HTTPS with the own certificate of Caddy: zeld certificate"
	}
	return "Domain of the server, HTTPS with a free Let's Encrypt certificate"
}

func renderEnv(lines []envLine, created time.Time) string {
	var text strings.Builder
	text.WriteString("# Zeld settings, created by zeld install on " + created.Format("2006-01-02") + "\n")
	text.WriteString("# **Important: keep this file secret and include it in every backup\n")
	for _, line := range lines {
		if line.comment != "" {
			text.WriteString("\n# " + line.comment + "\n")
		}
		text.WriteString(line.key + "=" + line.value + "\n")
	}
	return text.String()
}

// writeEnvFile never replaces an existing file: losing the old secrets would lose the data
func writeEnvFile(path string, settings installSettings) error {
	file, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o600)
	if err != nil {
		return err
	}
	if _, err := file.WriteString(renderEnv(envLines(settings), time.Now())); err != nil {
		file.Close()
		return err
	}
	return file.Close()
}

func readEnvFile(path string) (map[string]string, error) {
	file, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer file.Close()
	values := map[string]string{}
	scanner := bufio.NewScanner(file)
	for scanner.Scan() {
		line := strings.TrimSpace(scanner.Text())
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		key, value, found := strings.Cut(line, "=")
		if !found {
			continue
		}
		values[strings.TrimSpace(key)] = strings.Trim(strings.TrimSpace(value), `"'`)
	}
	return values, scanner.Err()
}

// setEnvValue changes one line of .env and keeps everything else, the file is replaced in one step
func setEnvValue(path, key, value string) error {
	content, err := os.ReadFile(path)
	if err != nil {
		return err
	}
	lines := strings.Split(string(content), "\n")
	found := false
	for i, line := range lines {
		if name, _, isSetting := strings.Cut(line, "="); isSetting && strings.TrimSpace(name) == key {
			lines[i] = key + "=" + value
			found = true
		}
	}
	if !found {
		lines = append(lines[:len(lines)-1], key+"="+value, "")
	}
	temporary := path + ".new"
	if err := os.WriteFile(temporary, []byte(strings.Join(lines, "\n")), 0o600); err != nil {
		return err
	}
	return os.Rename(temporary, path)
}
