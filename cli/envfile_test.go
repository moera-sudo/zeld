// SPDX-License-Identifier: AGPL-3.0-or-later

package main

import (
	"encoding/base64"
	"os"
	"path/filepath"
	"testing"
)

func testSettings() installSettings {
	return installSettings{version: "v0.1.0", host: "pay.example.com", httpPort: 80, httpsPort: 443,
		publicURL: "https://pay.example.com"}
}

func TestEnvFileRoundTrip(t *testing.T) {
	path := filepath.Join(t.TempDir(), envFile)
	if err := writeEnvFile(path, testSettings()); err != nil {
		t.Fatal(err)
	}
	values, err := readEnvFile(path)
	if err != nil {
		t.Fatal(err)
	}
	expected := map[string]string{
		"ZELD_VERSION":     "v0.1.0",
		"ZELD_HOST":        "pay.example.com",
		"ZELD_HTTPS_PORT":  "443",
		"ZELD_HTTP_PORT":   "80",
		"ZELD_PUBLIC_URL":  "https://pay.example.com",
		"ENVIRONMENT":      "production",
		"WALLET_BACKEND":   "http",
		"COMPOSE_PROFILES": "wallet",
	}
	for key, value := range expected {
		if values[key] != value {
			t.Errorf("%s = %q, want %q", key, values[key], value)
		}
	}
	for _, secret := range []string{"POSTGRES_PASSWORD", "JWT_SECRET", "WALLET_TOKEN", "FIELD_ENCRYPTION_KEYS"} {
		if len(values[secret]) < 32 {
			t.Errorf("%s is too short: %d characters", secret, len(values[secret]))
		}
	}
}

func TestEnvFileIsPrivateAndNeverReplaced(t *testing.T) {
	path := filepath.Join(t.TempDir(), envFile)
	if err := writeEnvFile(path, testSettings()); err != nil {
		t.Fatal(err)
	}
	info, err := os.Stat(path)
	if err != nil {
		t.Fatal(err)
	}
	if info.Mode().Perm() != 0o600 {
		t.Errorf("mode is %v, want 0600", info.Mode().Perm())
	}
	before, _ := os.ReadFile(path)
	if err := writeEnvFile(path, testSettings()); err == nil {
		t.Error("an existing .env was replaced, its secrets would be lost")
	}
	after, _ := os.ReadFile(path)
	if string(before) != string(after) {
		t.Error("an existing .env was changed")
	}
}

func TestSecretsAreRandom(t *testing.T) {
	first, second := envLines(testSettings()), envLines(testSettings())
	for i := range first {
		if first[i].key == "JWT_SECRET" && first[i].value == second[i].value {
			t.Error("two installations got the same secret")
		}
	}
}

func TestFernetKeyFormat(t *testing.T) {
	// The API reads it with cryptography.fernet: 32 bytes in URL-safe base64 with padding
	decoded, err := base64.URLEncoding.DecodeString(fernetKey())
	if err != nil || len(decoded) != 32 {
		t.Errorf("bad key: %v, %d bytes", err, len(decoded))
	}
}

func TestReadEnvFileSkipsCommentsAndQuotes(t *testing.T) {
	path := filepath.Join(t.TempDir(), envFile)
	content := "# comment\n\nA=1\nB = \"two\"\nbroken line\nC='three=3'\n"
	if err := os.WriteFile(path, []byte(content), 0o600); err != nil {
		t.Fatal(err)
	}
	values, err := readEnvFile(path)
	if err != nil {
		t.Fatal(err)
	}
	if values["A"] != "1" || values["B"] != "two" || values["C"] != "three=3" || len(values) != 3 {
		t.Errorf("unexpected values: %v", values)
	}
}

func TestSetEnvValueChangesOneLine(t *testing.T) {
	path := filepath.Join(t.TempDir(), envFile)
	if err := writeEnvFile(path, testSettings()); err != nil {
		t.Fatal(err)
	}
	before, _ := readEnvFile(path)
	if err := setEnvValue(path, "ZELD_VERSION", "v0.2.0"); err != nil {
		t.Fatal(err)
	}
	if err := setEnvValue(path, "NEW_SETTING", "1"); err != nil {
		t.Fatal(err)
	}
	after, _ := readEnvFile(path)
	if after["ZELD_VERSION"] != "v0.2.0" || after["NEW_SETTING"] != "1" {
		t.Errorf("values not changed: %v", after)
	}
	for key, value := range before {
		if key != "ZELD_VERSION" && after[key] != value {
			t.Errorf("%s changed", key)
		}
	}
	info, _ := os.Stat(path)
	if info.Mode().Perm() != 0o600 {
		t.Errorf("mode is %v", info.Mode().Perm())
	}
}
