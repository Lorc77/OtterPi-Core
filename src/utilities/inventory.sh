#!/bin/bash
# inventory.sh <label>
# Dumps system state to ~/inventory/<label>-YYYYMMDD-HHMM.txt
set -euo pipefail

LABEL="${1:-inventory}"
OUT="$HOME/inventory/${LABEL}-$(date +%Y%m%d-%H%M).txt"
mkdir -p "$HOME/inventory"

{
  echo "=== DATE ==="; date -Iseconds; echo
  echo "=== HOST / OS ==="; hostname; cat /etc/os-release; uname -a; echo
  echo "=== UPTIME / LOAD ==="; uptime; echo
  echo "=== MEMORY ==="; free -h; echo
  echo "=== DISK ==="; lsblk; echo; df -h; echo
  echo "=== RUNNING SERVICES ==="; systemctl list-units --type=service --state=running --no-pager; echo
  echo "=== ENABLED SERVICES ==="; systemctl list-unit-files --type=service --state=enabled --no-pager; echo
  echo "=== FAILED UNITS ==="; systemctl --failed --no-pager; echo
  echo "=== TIMERS ==="; systemctl list-timers --all --no-pager; echo
  echo "=== LISTENING PORTS ==="; sudo ss -tulpn; echo
  echo "=== PROCESSES (top by mem) ==="; ps aux --sort=-%mem | head -40; echo
  echo "=== DOCKER ==="; docker ps 2>/dev/null || echo "no docker"; echo
  echo "=== CRON ==="; crontab -l 2>/dev/null || echo "no user crontab"; ls -la /etc/cron.d/ /etc/cron.daily/ /etc/cron.hourly/ 2>/dev/null; echo
  echo "=== MOUNTS ==="; mount | grep -v -E 'proc|sys|dev|tmpfs|cgroup|run'; echo
  echo "=== NETWORK ==="; ip -brief a; echo
} | tee "$OUT"

echo
echo "Saved to: $OUT"
