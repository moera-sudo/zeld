// SPDX-License-Identifier: AGPL-3.0-or-later

package main

import (
	"net"
	"testing"
)

func TestNormalizeDomain(t *testing.T) {
	accepted := map[string]string{
		"pay.example.com":          "pay.example.com",
		"  PAY.Example.COM ":       "pay.example.com",
		"https://pay.example.com/": "pay.example.com",
		"http://zeld.acme.kz":      "zeld.acme.kz",
	}
	for input, want := range accepted {
		got, err := normalizeDomain(input)
		if err != nil || got != want {
			t.Errorf("normalizeDomain(%q) = %q, %v, want %q", input, got, err, want)
		}
	}
	for _, input := range []string{"", "localhost", "192.168.1.10", "pay example.com", "-bad.example.com",
		"pay.example.com:8443", "pay.example.com/path"} {
		if _, err := normalizeDomain(input); err == nil {
			t.Errorf("normalizeDomain(%q) accepted a bad domain", input)
		}
	}
}

func TestPortInUse(t *testing.T) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	port := listener.Addr().(*net.TCPAddr).Port
	if !portInUse(port) {
		t.Error("a listening port was reported as free")
	}
	listener.Close()
	if portInUse(port) {
		t.Error("a closed port was reported as used")
	}
}

func TestFormatBytes(t *testing.T) {
	if got := formatBytes(5 << 30); got != "5.0 GB" {
		t.Errorf("got %q", got)
	}
	if got := formatBytes(300 << 20); got != "300 MB" {
		t.Errorf("got %q", got)
	}
}

func TestVersionPattern(t *testing.T) {
	for _, good := range []string{"v0.1.0", "v1.20.3", "v0.2.0-rc.1"} {
		if !versionPattern.MatchString(good) {
			t.Errorf("%q was refused", good)
		}
	}
	for _, bad := range []string{"dev", "0.1.0", "v1", "v0.1.0/../x", "latest"} {
		if versionPattern.MatchString(bad) {
			t.Errorf("%q was accepted", bad)
		}
	}
}

func TestNormalizeIP(t *testing.T) {
	if ip, err := normalizeIP(" 192.168.1.10 "); err != nil || ip != "192.168.1.10" {
		t.Errorf("normalizeIP = %q, %v", ip, err)
	}
	for _, input := range []string{"", "pay.example.com", "127.0.0.1", "0.0.0.0", "::1", "300.1.1.1"} {
		if _, err := normalizeIP(input); err == nil {
			t.Errorf("normalizeIP(%q) accepted a bad address", input)
		}
	}
}
