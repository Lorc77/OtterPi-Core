# Entscheidungen

Warum etwas so ist. Eine Entscheidung, die nicht hier steht, ist keine
Entscheidung – sie ist eine Absicht.

**Status:** `entschieden` · `offen` · `verworfen`

---

## ADR-001 · Core dokumentiert den Server, nicht die Anwendungen

**Status:** entschieden · 2026-12-14

**Kontext:** Die alte Doku (01–26) vermischte Serverbetrieb mit
Anwendungswissen. Ergebnis: drei Backup-Dokumente, drei
Zertifikatsdokumente, fünf Fassungen derselben Architektur.

**Entscheidung:** Core beschreibt Maschine, Plattform und Betrieb.
Anwendungen erscheinen nur als Steckbrief – wo, welcher Port, welche
Unit, welche Daten. Interna bleiben im Projekt-Repo.

**Alternativen:** Alles zentral sammeln. Verworfen, weil die Kopie
niemand pflegt und still veraltet.

**Konsequenzen:** Core bleibt klein. Jedes Projekt muss für sich
lebensfähig bleiben. Die Grenze steht im README unter „Nicht zuständig".

---

## ADR-002 · Ein Guss: Gateway und Statusseite werden eine Seite

**Status:** entschieden · 2026-12-14 · **umgesetzt 2026-12-19**

**Kontext:** Portal (`index.html`) und Statusseite (`status.cgi`) sind
unabhängig voneinander entstanden. Beide pflegen eine eigene
Dienstliste, beide sind unvollständig, keine kennt die andere.

**Entscheidung:** Eine Seite, ein Register, ein CSS, ein Deploy. Das
Portal wird die Startseite, die Statusseite die Tiefe darunter.

**Alternativen:** Getrennt lassen. Verworfen – zwei Listen, zwei
Wahrheiten, doppelte Pflege.

**Konsequenzen:** `index.html` und `status.cgi` sind abgelöst.
`fcgiwrap` ist deinstalliert, `/var/www/status` enthält nur noch den
ACME-Webroot. Der Gateway bedient beide Vhosts (`makki.route64.de` und
`status.makki.route64.de`). Siehe `plattform/statusseite.md`.

---

## ADR-003 · Drei Etagen: Gateway, System, Diagnose

**Status:** entschieden · 2026-12-14

**Kontext:** Eine Seite, die alles zeigt, zeigt nichts. Die alte
Statusseite hat acht gleichrangige Karten.

**Entscheidung:** Drei Ebenen mit klarer Aufgabe.
1. **Gateway** – Kacheln mit Lämpchen, öffentlich
2. **System** – die Maschine: Hardware, Netz, Leistung, Kühlung, RAM, SD
3. **Diagnose** – nur was nicht grün ist

**Konsequenzen:** Tabs sind Etagen, keine Gleichrangigen. Die Startseite
ist das Gateway, nicht die Diagnose.

---

## ADR-004 · Rein lesend

**Status:** entschieden · 2026-12-14

**Kontext:** Aktionen aus der Oberfläche (Dienst neu starten, Backup
auslösen) brauchen sudo, können das System lahmlegen und öffnen einen
zweiten Angriffsweg.

**Entscheidung:** Die Seite liest nur. Keine Aktionen, kein sudo.

**Alternativen:** Aktionen mit Bestätigungsdialog. Verworfen – Risiko
größer als Nutzen.

**Konsequenzen:** Kein „Dienst neu starten" aus dem Browser. Wer
eingreifen will, nutzt SSH.

---

## ADR-005 · Lampe ja, Detail nein

**Status:** entschieden · 2026-12-14

**Kontext:** Das Gateway ist öffentlich. Details wie „letzter Batch vor
12 min" verraten Betriebsrhythmus und Datenlage.

**Entscheidung:** Öffentlich nur der Zustand als Lampe. Zahlen erst in
der System- und Diagnose-Etage.

**Konsequenzen:** Die Kachel bleibt ruhig. Wer mehr will, geht eine
Etage tiefer.

---

## ADR-006 · Vier Zustände, gelb heißt „läuft, tut aber nichts"

**Status:** entschieden · 2026-12-14 · ergänzt 2026-12-16

**Kontext:** `systemctl is-active` sagt nichts darüber, ob ein Dienst
seine Arbeit tut. Ein Prozess kann laufen und seit Tagen keine Daten
liefern.

**Entscheidung:** Vier Zustände.
- **grün** – läuft und arbeitet
- **gelb** – läuft, aber auffällig: Heartbeat zu alt, Bind-Adresse
  weicht ab, oder ein weicher Check schlägt fehl
- **rot** – läuft nicht, oder ein harter Check schlägt fehl
- **grau** – nicht prüfbar: keine Unit, keine Checks, oder der Dienst
  liegt auf einem anderen Knoten

**Konsequenzen:** Das Register braucht `heartbeat`,
`heartbeat_target`, `max_age` — aber nur dort, wo ein Takt existiert.
Web-Anwendungen, die auf Klicks warten, haben keinen Heartbeat; sie
werden über Unit, Port und HTTP geprüft. Gelb ist die interessante
Farbe, grau ist die ehrliche.

---

## ADR-007 · Register in TOML, drei Feldgruppen, Prüftypen statt Shell

**Status:** entschieden · 2026-12-14

**Kontext:** Drei Verbraucher – Gateway, Statusseite, Doku – pflegten
drei Listen mit unterschiedlichem Inhalt.

**Entscheidung:** Ein Register in TOML. Drei Feldgruppen mit je genau
einem Abnehmer: **Darstellung** (Gateway), **Prüfung** (Statusseite),
**Betrieb** (Doku). Prüfungen werden als Typ benannt – `file_age`,
`log_age`, `sqlite_max`, `http` –, nicht als Kommando.

**Alternativen:** YAML (nicht in der Standardbibliothek), JSON (keine
Kommentare), Markdown-Tabellen (nicht maschinenlesbar).

**Konsequenzen:** Keine Shell in der Konfiguration. Ein neuer Dienst ist
eine Zeile. Tippfehler fallen nur auf, wenn der Audit unbekannte Felder
meldet.

---

## ADR-008 · Soll und Ist getrennt, der Audit findet die Differenz

**Status:** entschieden · 2026-12-14

**Kontext:** Dokumentation verrottet, weil nichts ihr widerspricht.

**Entscheidung:** Das Register ist der Soll-Zustand, die Inventur der
Ist-Zustand. Der Audit meldet drei Dinge:
- **Waise** – läuft, steht nicht im Register
- **Geist** – steht im Register, existiert nicht
- **Tippfehler** – unbekanntes Feld

**Konsequenzen:** `audit_registry.py` ist kein Komfort, sondern der
Grund, warum die Doku aktuell bleibt.

---

## ADR-009 · Knoten, Geräte, Dienste – Core kennt die Wege, nicht die Messwerte

**Status:** entschieden · 2026-12-14

**Kontext:** Der LoggerPi und seine Laborgeräte sind Infrastruktur. Die
einzelnen Sensoren sind Anwendungsdaten.

**Entscheidung:** Drei Ebenen.
- **Knoten** – Maschinen (otterpi, observer)
- **Geräte** – Freezer, Memmert, AtmoWEB, WeatherHub-Gateway, Fritzbox, CDN
- **Dienste** – was auf den Knoten läuft

Sensoren bleiben in den Projekten.

**Konsequenzen:** Core spiegelt keine Messdaten. Ein neuer Knoten ist
ein Eintrag, kein Umbau.

---

## ADR-010 · Öffentlich nur das Gateway

**Status:** entschieden · 2026-12-14

**Kontext:** Heute schützt jeder Dienst sich selbst – `.htpasswd`,
Rate-Limits, IP-Filter.

**Entscheidung:** Öffentlich ist nur das Gateway. Die Tiefe liegt hinter
LAN, später VPN. Das Register trägt dafür `access`
(`public` / `lan` / `vpn` / `meshcentral`).

**Konsequenzen:** Mit VPN entfallen `.htpasswd` und Rate-Limits für
interne Dienste. Bis dahin bleibt alles, wie es ist.

---

## ADR-011 · Ideen-Inbox mit Datum, Lebenszyklus beim Sichten

**Status:** entschieden · 2026-12-14

**Kontext:** Gute Gedanken entstehen im falschen Moment und gehen
verloren. Struktur beim Erfassen verhindert das Erfassen.

**Entscheidung:** Eine Datei, eine Zeile, ein Datum. Keine Struktur.
Beim Sichten: `idee` → `geplant` → `entschieden` → `verworfen` (mit Grund).

**Konsequenzen:** Erfassen kostet nichts. Das Alter ist das Signal,
nicht der Status. „Verworfen mit Grund" ist wertvoller als „vergessen".

---

## ADR-012 · Quad9 statt Unbound

**Status:** entschieden · 2026-09

**Kontext:** Ein rekursiver Resolver wäre ein weiterer Dauerdienst auf
einem 1-GB-System.

**Entscheidung:** Pi-hole nutzt Quad9 mit Filterung und DNSSEC, ohne
ECS. Unbound bleibt draußen.

**Konsequenzen:** Ein Dienst weniger. Abhängigkeit von einem
Fremdanbieter. Jederzeit neu bewertbar.

---

## ADR-013 · Kein Datenbank-Monitoring, keine Historie

**Status:** entschieden · 2026-09

**Kontext:** Das Dashboard sollte nicht zum Monitoring-System ausgebaut
werden.

**Entscheidung:** Wenige aussagekräftige Werte statt vieler Messwerte.
Keine InfluxDB, kein Grafana, keine historische Datenspeicherung.

**Konsequenzen:** Das Journal ist die einzige Historie. Deshalb ist
seine Größe relevant – siehe offene Fragen.

---

## ADR-014 · nginx-Konfigurationen bleiben außerhalb des Repos

**Status:** entschieden · 2026-12-14

**Kontext:** Konfigurationen enthalten Namen, Pfade und teils
Zugangsdaten.

**Entscheidung:** nginx-Configs werden von Hand gepflegt, nicht
versioniert. Das Register dokumentiert die Soll-Vhosts, damit sie
prüfbar sind.

**Konsequenzen:** Ein Neuaufbau holt sie nicht aus Git. Dafür liegt
keine Angriffsfläche im Repo.

---

## ADR-015 · Alte Doku wird archiviert, nicht gelöscht

**Status:** entschieden · 2026-12-14

**Kontext:** 26 Dokumente mit Redundanz – aber auch mit Wissen
(Lüftersteuerung, Clone-Verfahren, Vorfallbericht).

**Entscheidung:** `docs/archiv/` behält 01–26 unverändert. Die neue
Struktur steht daneben.

**Konsequenzen:** Nichts geht verloren. Das Archiv ist ausdrücklich
nicht mehr gültig.

---

## ADR-016 · GUI bleibt bis auf weiteres auf beiden Knoten installiert

**Status:** entschieden · 2026-12-15

**Kontext:** Beide Knoten sind ohne Monitor nutzbar. Der einzige
Fernzugang ist SSH (Otter) bzw. MeshCentral (beide). Fällt beides aus,
gibt es keinen Weg mehr hinein.

**Entscheidung:** Desktop und Display-Manager bleiben installiert –
als **letzter Zugangsweg** mit Monitor und Tastatur.

**Konsequenzen:** Mehr Pakete, mehr laufende Dienste, mehr
Angriffsfläche. Bewusst akzeptiert: Der Wert eines physischen
Rettungswegs ist höher.

---

## ADR-017 · Journal persistent statt volatile

**Status:** entschieden · 2026-12-15

**Kontext:** Raspberry Pi OS liefert
`/usr/lib/systemd/journald.conf.d/40-rpi-volatile-storage.conf` mit
`Storage=volatile` – das Journal liegt im RAM und ist nach jedem Reboot
weg. Auf dem Otter bedeutete das: 11 Stunden Historie, und bis zu 92 MB
RAM belegt.

**Entscheidung:** Override in `/etc/systemd/journald.conf.d/zz-otterpi.conf`
mit `Storage=persistent`, `SystemMaxUse=300M`. Der Logger bleibt, wie er
ist – dort ist es bereits persistent.

**Alternativen:** Volatile lassen. Verworfen, weil eine Diagnose ohne
Historie nur den aktuellen Boot kennt – und weil das Journal im RAM
Speicher kostet, den die Dienste brauchen.

**Konsequenzen:** 11–30 MB Schreiblast pro Tag auf der SD-Karte
(4–11 GB/Jahr). Dafür 10–27 Tage Historie und bis zu 92 MB freier RAM.
Die 300 MB statt 100 MB sind bewusst gewählt: Der Zertifikatsmonitor
liest den MeshCentral-Hash aus dem Journal und braucht mindestens vier
Tage Reichweite – bei 100 MB wären es nur 3–9 Tage gewesen.
Die Paket-Datei in `/usr/lib` bleibt unangetastet und kommt bei Updates
zurück – der Override in `/etc` gewinnt trotzdem.

**Wichtig:** Der Override heißt `zz-otterpi.conf`, nicht `99-…`.
`syslog.conf` sortiert alphabetisch **nach** `99-`, aber **vor** `zz-`.
Mit `99-` hätte `ForwardToSyslog=yes` gewonnen.

---

## ADR-018 · Das System-Node bleibt installiert

**Status:** entschieden · 2026-12-15

**Kontext:** Debian Trixie liefert Node 20.19.2 als Paket. MeshCentral
braucht Node 24, das parallel unter `/opt/node-v24.22.1` liegt. Die
Frage: Soll das System-Node weg?

**Entscheidung:** Es bleibt. Beide Nodes existieren nebeneinander, mit
klarer Zuständigkeit: `/usr/bin/node` für Debian-Pakete,
`/opt/node-current` für MeshCentral.

**Alternativen:**
- *Entfernen* – würde 154 Pakete mitnehmen (`npm`, `handlebars`,
  `terser`, `webpack`, `eslint` und den ganzen `node-*`-Baum).
  Verworfen: 50 MB Gewinn gegen ein echtes Risiko.
- *Node 24 über `/usr/bin/node` legen* – verworfen: Die Debian-Pakete
  sind gegen Node 20 gebaut, und `apt` überschreibt den Symlink bei
  jedem Update.

**Konsequenzen:** Rund 50–100 MB bleiben belegt. In der Shell zeigen
`node` und `npm` auf Node 20 – für MeshCentral ist immer
`PATH=/opt/node-current/bin:$PATH` nötig. Das steht in
`plattform/meshcentral.md`.

---

## ADR-019 · Memory-Controller aktiviert

**Status:** entschieden · 2026-12-16

**Kontext:** Der Raspberry Pi liefert `cgroup_disable=memory` im
`chosen/bootargs` der Device-Tree-Dateien. Dadurch fehlte der
Memory-Controller, und `systemctl show -p MemoryCurrent` lieferte für
jeden Dienst `[not set]`. Pro-Dienst-Speicher war nicht messbar.

**Entscheidung:** `cgroup_enable=memory` in
`/boot/firmware/cmdline.txt`. Der Kernel parst von links nach rechts –
der DTB-Parameter kommt zuerst, der eigene danach, und der gewinnt.

**Alternativen:**
- *DTB bearbeiten* – verworfen: Bootrisiko, und bei jedem
  `raspi-firmware`-Update überschrieben.
- *`/etc/default/raspi-extra-cmdline`* – verworfen: existiert auf diesem
  System nicht, wird von keinem Hook gelesen.
- *`smem`* – bleibt für Einmal-Analysen, taugt aber nicht für die
  Statusseite.

**Konsequenzen:** `MemoryCurrent`, `MemoryPeak` und `MemorySwapCurrent`
funktionieren. Die Statusseite kann Speicher pro Dienst anzeigen. Der
Preis: ein paar Prozent CPU für die Seiten-Buchhaltung, und die
`cmdline.txt` ist jetzt handgepflegt – kein Paket besitzt sie.

---

## ADR-020 · Das Gateway wird ein Dienst, kein CGI

**Status:** entschieden · 2026-12-16

**Kontext:** Das Gateway soll das Portal (`index.html`) ablösen und die
Lampen aus der Check-Engine zeigen. Drei Wege standen zur Wahl: CGI unter
`fcgiwrap` wie die alte `status.cgi`, ein eigener Dienst, oder eine
statisch per Timer gerenderte Seite.

Der CGI-Weg hat drei Probleme. Er prüft bei **jedem** Seitenaufruf alle
Dienste des lokalen Knotens — jeder mit `systemctl`, die meisten
zusätzlich mit `journalctl`. Die Startseite ist öffentlich, und
`makki.route64.de` hat kein Rate-Limit: Ein Bot kann die Prüfung
beliebig oft auslösen. Zweitens hängt das Gateway dann an `fcgiwrap` —
derselben Komponente wie die Seite, die es ablösen soll. Fällt sie aus,
ist ausgerechnet die Seite stumm, die den Ausfall zeigen soll. Drittens
läuft CGI als `www-data`; die Heartbeats brauchen aber Zugriff auf zwei
SQLite-Datenbanken und das Journal.

**Entscheidung:** Das Gateway wird ein eigener kleiner Dienst auf
`127.0.0.1`, nginx davor. Er prüft im Hintergrund und hält das Ergebnis
im Speicher; der Seitenaufruf liest nur.

Vier Festlegungen gehören dazu:

- **Takte gestaffelt.** `unit`, `port`, `heartbeat` und `http` alle 30 s;
  `journal` alle 5 min. `journalctl` ist der teuerste Prüftyp und ändert
  sich langsam.
- **Ringpuffer im RAM.** Die letzten 100 Zustandswechsel, rund 15 KB,
  keine Datei, keine Datenbank. Nach einem Reboot ist er weg — das
  Journal ist die persistente Historie.
- **Benutzer `makki`.** Kein eigener User mit ACLs — der Dienst läuft als
  `makki`, derselbe User wie die Observer, die die Datenbanken schreiben.
  Ein Fremduser mit ACLs hat am 16. Dezember zwei Observer lahmgelegt.
  Siehe `src/README.md`, „Warum der Dienst als makki läuft".
- **`fcgiwrap` ist weg.** Seit dem 19. Dezember 2026 bedient der Gateway
  beide Vhosts. `fcgiwrap.service`, `fcgiwrap.socket` und das Paket sind
  entfernt, `status.cgi` ist gelöscht (liegt im Repo unter
  `src/dashboard/status.cgi`).

**Alternativen:**
- *CGI unter `fcgiwrap`* — verworfen: teuer pro Aufruf, öffentlich
  auslösbar, Henne-Ei mit der eigenen Lebensader, falsche Rechte.
- *CGI mit Cache in `/run`* — verworfen: löst die Kosten, nicht die
  Rechte und nicht die Abhängigkeit von `fcgiwrap`.
- *Statisch per Timer* — verworfen: 60 s alter Zustand, und die
  Diagnose-Etage mit Log-Abfragen ist statisch nicht möglich.

**Konsequenzen:** Ein Dauerprozess mehr, geschätzt 15–20 MB Grundlast mit
kurzen Spitzen von 30–40 MB während eines Zyklus (acht parallele
Subprozesse). Bei 408 MB verfügbar sind das rund 5 %. Grundsatz 2
(„keine unnötigen Hintergrunddienste") ist berührt — der Dienst hat aber
einen klaren Zweck, und Grundsatz 7 fragt „lohnt es sich?", nicht „geht
es ohne?".

Der Dienst kann sich **nicht selbst prüfen**: `systemctl is-active` auf
die eigene Unit sagt immer „active". Fällt er aus, zeigt nginx 502, und
der Healthcheck über `ipv64.net` merkt das Ausbleiben. Das gehört als
`notes` in den Register-Eintrag.

Core bekommt damit sein erstes eigenes Deployment: Unit, `install.sh`,
`update.sh`. Bisher wird `src/` per `scp` kopiert.

`checks.py` braucht den vierten Zustand: „keine Checks" muss `grau`
liefern, nicht `grün` (siehe `plattform/statusseite.md`, „Vier Zustände").

**Nachtrag:** Die Werte sind Schätzungen anhand von Foodster (14,3 MB) und
Decalendar (14,1 MB). `MemoryPeak` liefert nach dem ersten Betrieb den
echten Wert — er gilt seit dem Start des Dienstes und ist damit die Zahl,
die für die RAM-Planung zählt.

Gemessen am 16. Dezember 2026, nach dem ersten stabilen Lauf:

| | |
|---|---|
| `MemoryCurrent` | 17,1 MiB |
| `MemoryPeak` | 26,9 MiB |
| `MemorySwapCurrent` | 0 |

Der Dienst liegt damit am unteren Rand der Schätzung und wird nicht
ausgelagert.

---

# Offene Fragen

Noch keine Entscheidung. Gehören in die Inbox oder auf die Agenda.

| Frage | Stand |
|---|---|
| **ipv64: Relay zu IPv6? UDP oder nur TCP?** | nicht recherchiert |
| **Warum `certUrl`, wenn der CDN terminiert?** | Mechanik klar, Notwendigkeit nicht |
| **Pi-hole DNSSEC – warum deaktiviert?** | Grund nicht festgehalten |
| **cert-check: gelb von rot trennen?** | Designfehler erkannt, nicht behoben |