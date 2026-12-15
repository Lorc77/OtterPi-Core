# Portal

Die Einstiegsseite. Was sie ist, wie sie gebaut ist – und dass sie
abgelöst wird.

## Zweck

Zentrale Übersicht: „Hier komme ich hin." Keine Diagnose, keine Zahlen.

## Dateien

| | |
|---|---|
| Pfad | `/var/www/makki/` |
| Datei | `index.html` |
| Vhost | `makki.route64.de` |
| Backups | `/var/www/makki/backups/` |
| Quelle | `src/index/index.html` |

## Aufbau

Drei Sektionen, Karten mit Icon, Untertitel und Buttons:

| Sektion | Inhalt |
|---|---|
| 🏢 Dienstlich · Zoology | ZOOLOGY-Einstiegsseite, Observer, BLAST, ThingSpeak, WeatherHub |
| 🏠 Privat | Foodster, SmartHome, Decalendar, OFB, Genealogie (geplant) |
| 🛡 Plattform | Systemstatus, Pi-hole, MeshCentral |

**Badges:** `LAN` markiert Dienste, die nur im lokalen Netz erreichbar
sind. `geplant` dimmt Karten, die es noch nicht gibt.

**Design:** dunkler Hintergrund (`otter2.png`), halbtransparente Karten,
responsive. Bewusst Appliance, nicht Enterprise.

## Was fehlt

**Der Zustand.** Die Kacheln sagen nicht, ob ein Dienst läuft. Genau das
soll das Gateway ändern – eine Lampe pro Karte, gespeist aus dem Register.

## Ablösung

Das Portal wird durch das Gateway ersetzt: eine Seite, die Kacheln und
Zustand verbindet, register-getrieben statt handgepflegt.

Siehe `entscheidungen/DECISIONS.md`, ADR-002, und
`plattform/statusseite.md`, Abschnitt „Der Plan".

Bis dahin bleibt `index.html` produktiv.