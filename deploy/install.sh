#!/usr/bin/env bash
# OtterPi-Core · Gateway installieren
#
# Aufruf (als root, aus dem Repo-Wurzelverzeichnis):
#   sudo bash deploy/install.sh
#
# Idempotent: kann mehrfach laufen.

set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="/opt/otterpi-gateway"
USER="makki"
UNIT="/etc/systemd/system/otterpi-gateway.service"
PORT=8020

if [ "$(id -u)" -ne 0 ]; then
    echo "Als root ausfuehren: sudo bash deploy/install.sh" >&2
    exit 1
fi

echo "== Benutzer"
usermod -aG systemd-journal makki
echo "   makki in systemd-journal"

echo "== Verzeichnis"
install -d -m 755 "$TARGET" "$TARGET/src/gateway" \
    "$TARGET/src/utilities" "$TARGET/registry" "$TARGET/deploy"

echo "== Dateien"
cp -r "$REPO/src/gateway/." "$TARGET/src/gateway/"
find "$TARGET/src/gateway" -name __pycache__ -type d -prune -exec rm -rf {} +
cp "$REPO/src/utilities/validate_registry.py" "$TARGET/src/utilities/"
cp "$REPO/registry/"*.toml "$TARGET/registry/"
cp -r "$REPO/deploy/." "$TARGET/deploy/"
cp "$REPO/VERSION" "$TARGET/VERSION"
chown -R root:root "$TARGET"
chmod -R a+rX "$TARGET"
chmod a+x "$TARGET/deploy/"*.sh

# Keine ACLs. Der Dienst laeuft als makki - derselbe User wie die
# Observer, die die Datenbanken schreiben. Ein Fremduser mit ACLs
# erzeugt -shm/-wal-Dateien mit falschem Besitzer und legt die
# Observer lahm. Siehe src/README.md, "Warum der Dienst als makki laeuft".

echo "== Unit"
install -m 644 "$REPO/deploy/otterpi-gateway.service" "$UNIT"
systemctl daemon-reload
systemctl enable otterpi-gateway.service
systemctl restart otterpi-gateway.service

echo "== Wrapper"
ln -sfn "$TARGET/deploy/update.sh" /usr/local/sbin/otterpi-core-update
echo "   /usr/local/sbin/otterpi-core-update"

echo "== Health"
code=""
for _ in 1 2 3 4 5; do
    code=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:$PORT/" || true)
    [ "$code" = "200" ] && break
    sleep 1
done
if [ "$code" = "200" ]; then
    echo "   OK ($code) - Version $(cat "$TARGET/VERSION")"
else
    echo "   FEHLER ($code) - journalctl -u otterpi-gateway" >&2
    exit 1
fi

echo "Fertig."