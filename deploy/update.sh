#!/usr/bin/env bash
# OtterPi-Core · Gateway aktualisieren
#
# Aufruf (als root):
#   sudo bash deploy/update.sh
#
# Klont das Repo frisch nach /tmp, ruft install.sh auf, raeumt auf.

set -euo pipefail

REPO_URL="${CORE_REPO:-https://github.com/Lorc77/OtterPi-Core.git}"
BRANCH="${CORE_BRANCH:-main}"
TMP="$(mktemp -d /tmp/otterpi-core-update.XXXXXX)"

if [ "$(id -u)" -ne 0 ]; then
    echo "Als root ausfuehren: sudo bash deploy/update.sh" >&2
    exit 1
fi

cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT

echo "== Klonen ($BRANCH)"
git clone --depth 1 --branch "$BRANCH" "$REPO_URL" "$TMP/repo"

echo "== Installieren"
bash "$TMP/repo/deploy/install.sh"

echo "Fertig."