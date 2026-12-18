// SPDX-License-Identifier: AGPL-3.0-or-later

// GitHub releases: the latest version and docker-compose.yml of a version.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"regexp"
	"time"
)

// GitHub repository with releases, docker-compose.yml of each version is attached to its release
const releaseRepository = "moera-sudo/zeld"

var versionPattern = regexp.MustCompile(`^v\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$`)

var httpClient = http.Client{Timeout: time.Minute}

func download(url string, limit int64) ([]byte, error) {
	response, err := httpClient.Get(url)
	if err != nil {
		return nil, fmt.Errorf("cannot download %s: %w", url, err)
	}
	defer response.Body.Close()
	if response.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("cannot download %s: %s", url, response.Status)
	}
	return io.ReadAll(io.LimitReader(response.Body, limit))
}

// loadComposeFile reads a local file or downloads the one attached to the release of the version
func loadComposeFile(from, release string) ([]byte, error) {
	if from != "" {
		return os.ReadFile(from)
	}
	if !versionPattern.MatchString(release) {
		return nil, errors.New("this is a development build, pass --compose with a docker-compose.yml")
	}
	url := fmt.Sprintf("https://github.com/%s/releases/download/%s/%s", releaseRepository, release, composeFile)
	return download(url, 1<<20)
}

func latestVersion() (string, error) {
	body, err := download(fmt.Sprintf("https://api.github.com/repos/%s/releases/latest", releaseRepository), 1<<20)
	if err != nil {
		return "", err
	}
	var release struct {
		TagName string `json:"tag_name"`
	}
	if err := json.Unmarshal(body, &release); err != nil || !versionPattern.MatchString(release.TagName) {
		return "", errors.New("cannot read the latest version from GitHub")
	}
	return release.TagName, nil
}
