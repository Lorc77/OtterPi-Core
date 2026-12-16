#!/bin/bash

SCRIPT_VERSION="2.0"

# MeshCentral Zertifikatsmonitor
# Prüft cert.makki.route64.de
# erkennt Zertifikatswechsel dauerhaft


SIMULATE=0

if [ "$1" = "--simulate-mismatch" ]; then
    SIMULATE=1
fi


CERT_HOST="cert.makki.route64.de"
CERT_PORT="443"

STATE_DIR="/var/lib/meshcentral-cert-check"

EXT_HASH_FILE="$STATE_DIR/external_hash"
MC_HASH_FILE="$STATE_DIR/meshcentral_hash"
STATUS_FILE="$STATE_DIR/last_status"


log()
{
    echo "$(date '+%F %T') $1"
}

mkdir -p "$STATE_DIR"

log "MeshCentral Cert Check Version $SCRIPT_VERSION"


#
# CDN Zertifikat holen
#

EXTERNAL_HASH=$(timeout 10 bash -o pipefail -c '
    openssl s_client \
        -connect "$1:$2" \
        -servername "$1" \
        </dev/null 2>/dev/null \
    | openssl x509 -outform der 2>/dev/null \
    | sha384sum \
    | awk "{print \$1}"
' _ "$CERT_HOST" "$CERT_PORT")


if ! [[ "$EXTERNAL_HASH" =~ ^[a-fA-F0-9]{96}$ ]]; then
    log "WARN: CDN Zertifikat nicht abrufbar - Pruefung uebersprungen"
    exit 0
fi


#
# Zeitpunkt des letzten MeshCentral Starts
#

START_TIME=$(systemctl show meshcentral \
    -p ExecMainStartTimestamp \
    --value)


#
# MeshCentral Hash nach letztem Start suchen
#

if [ -n "$START_TIME" ]; then

    MC_HASH=$(journalctl -u meshcentral \
        --since "$START_TIME" \
        --no-pager \
        | grep "SHA384 cert hash" \
        | tail -1 \
        | awk '{print $NF}')

else

    MC_HASH=$(journalctl -u meshcentral \
        -n 100 \
        --no-pager \
        | grep "SHA384 cert hash" \
        | tail -1 \
        | awk '{print $NF}')

fi


if [ -z "$MC_HASH" ]; then
    log "WARN: kein MeshCentral Zertifikat gefunden"
    exit 1
fi


if [ "$SIMULATE" = "1" ]; then
    log "TESTMODUS: simuliere falsches MeshCentral Zertifikat"
    MC_HASH="111111111111"
fi


#
# Status speichern
#

echo "$EXTERNAL_HASH" > "$EXT_HASH_FILE"
echo "$MC_HASH" > "$MC_HASH_FILE"


#
# Vergleich
#

if [ "$EXTERNAL_HASH" = "$MC_HASH" ]; then

    echo "OK" > "$STATUS_FILE"

    log "OK: CDN und MeshCentral Zertifikat identisch"
    log "Hash: $EXTERNAL_HASH"

    exit 0

fi


#
# Unterschied erkannt
#

log "WARNUNG: Zertifikat unterschiedlich"
log "CDN:         $EXTERNAL_HASH"
log "MeshCentral: $MC_HASH"


#
# MeshCentral neu laden
#

log "Starte MeshCentral neu"

systemctl restart meshcentral


sleep 10


#
# neuen Hash holen
#

sleep 5

NEW_MC_HASH=$(journalctl -u meshcentral \
    -n 50 \
    --no-pager \
    | grep "SHA384 cert hash" \
    | tail -1 \
    | awk '{print $NF}')


if [ "$EXTERNAL_HASH" = "$NEW_MC_HASH" ]; then

    echo "$NEW_MC_HASH" > "$MC_HASH_FILE"

    log "OK nach Restart: Zertifikate synchron"

else

    log "FEHLER: MeshCentral nutzt weiterhin falsches Zertifikat"
    log "Aktuell: $NEW_MC_HASH"

fi
