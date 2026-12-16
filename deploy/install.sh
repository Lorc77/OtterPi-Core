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
USER="otterpi-gateway"
UNIT="/etc/systemd/system/otterpi-gateway.service"
PORT=8020

if [ "$(id -u)" -ne 0 ]; then
    echo "Als root ausfuehren: sudo bash deploy/install.sh" >&2
    exit 1
fi

echo "== Benutzer"
if ! id "$USER" >/dev/null 2>&1; then
    useradd --system --no-create-home --shell /usr/sbin/nologin "$USER"
    echo "   angelegt"
else
    echo "   vorhanden"
fi
usermod -aG systemd-journal "$USER"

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

echo "== ACLs (Heartbeat-Zugriff)"
# Die Datenbanken liegen im WAL-Modus. SQLite braucht Schreibrecht auf
# das Verzeichnis, um die -shm-Datei anzulegen - auch beim reinen Lesen.
# Die .sqlite3-Dateien selbst bleiben fuer den Dienst nur lesbar.
for dir in /var/lib/loggerpi-otterpi /var/lib/otterpi-smarthome; do
    if [ -d "$dir" ]; then
        setfacl -m "u:$USER:rwx" "$dir"
        echo "   $dir"
    else
        echo "   $dir fehlt - uebersprungen"
    fi
done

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