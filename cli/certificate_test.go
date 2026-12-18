// SPDX-License-Identifier: AGPL-3.0-or-later

package main

import (
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/sha256"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/pem"
	"fmt"
	"math/big"
	"testing"
	"time"
)

func TestCertificateFingerprint(t *testing.T) {
	key, _ := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	template := &x509.Certificate{SerialNumber: big.NewInt(1), Subject: pkix.Name{CommonName: "test"},
		NotBefore: time.Now(), NotAfter: time.Now().Add(time.Hour)}
	der, err := x509.CreateCertificate(rand.Reader, template, template, &key.PublicKey, key)
	if err != nil {
		t.Fatal(err)
	}
	content := pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: der})
	fingerprint, err := certificateFingerprint(content)
	sum := sha256.Sum256(der)
	if err != nil || fingerprint[:5] != fmt.Sprintf("%02X:%02X", sum[0], sum[1]) || len(fingerprint) != 95 {
		t.Errorf("fingerprint %q, %v", fingerprint, err)
	}
	if _, err := certificateFingerprint([]byte("not a certificate")); err == nil {
		t.Error("garbage was accepted as a certificate")
	}
}
