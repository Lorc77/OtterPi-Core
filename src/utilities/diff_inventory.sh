#!/bin/bash
# diff_inventory.sh <pre-file> <post-file>
# Compares key sections of two inventory files, with noise reduction.
set -euo pipefail

PRE="$1"
POST="$2"

SECTIONS=(
  "RUNNING SERVICES"
  "ENABLED SERVICES"
  "FAILED UNITS"
  "TIMERS"
  "LISTENING PORTS"
)

extract() {
  local file="$1"
  local section="$2"
  awk -v sec="=== $section ===" '
    $0 == sec { flag=1; next }
    /^=== / && flag { flag=0 }
    flag
  ' "$file"
}

normalize() {
  local section="$1"
  local content="$2"
  case "$section" in
    "LISTENING PORTS")
      # PIDs ändern sich nach Reboot → entfernen
      echo "$content" | sed -E 's/pid=[0-9]+,?//g'
      ;;
    "TIMERS")
      # Timestamps ändern sich → nur Timer-Namen behalten
      echo "$content" | awk 'NR>1 && NF>0 {print $NF}'
      ;;
    *)
      echo "$content"
      ;;
  esac
}

for sec in "${SECTIONS[@]}"; do
  echo "### $sec"
  diff \
    <(normalize "$sec" "$(extract "$PRE" "$sec")") \
    <(normalize "$sec" "$(extract "$POST" "$sec")") \
    || true
  echo
done
