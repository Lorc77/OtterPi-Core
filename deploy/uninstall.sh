#!/usr/bin/env bash
# OtterPi-Core · Gateway entfernen
#
# Aufruf (als root):
#   sudo bash deploy/uninstall.sh
#
# Entfernt Dienst, Unit, Verzeichnis und Wrapper. Die Datenbanken der
# Observer werden nicht angefasst.

set -euo pipefail

TARGET="/opt/otterpi-gateway"
UNIT="/etc/systemd/system/otterpi-gateway.service"
WRAPPER="/usr/local/sbin/otterpi-core-update"

if [ "$(id -u)" -ne 0 ]; then
    echo "Als root ausfuehren: sudo bash deploy/uninstall.sh" >&2
    exit 1
fi

echo "== Dienst"
systemctl stop otterpi-gateway.service 2>/dev/null || true
systemctl disable otterpi-gateway.service 2>/dev/null || true

echo "== Unit"
rm -f "$UNIT"
systemctl daemon-reload

echo "== Wrapper"
rm -f "$WRAPPER"

echo "== Verzeichnis"
rm -rf "$TARGET"

echo "Fertig. Die Datenbanken der Observer sind unberuehrt."