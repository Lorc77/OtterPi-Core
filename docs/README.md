# OtterPi-Core · Dokumentation

## Wofür dieses Repo da ist

Core dokumentiert **den Server**: die Maschine, die Plattform, den Betrieb.
Nicht die Anwendungen – die dokumentieren sich selbst.

## Grundsätze

Der OtterPi ist bewusst keine Spielwiese. Was hier gebaut wird, folgt
folgenden Regeln:

1. **Wenig Komplexität.** Jeder zusätzliche Dienst erhöht Wartung,
   Angriffsfläche und Fehlerquellen.
2. **Keine unnötigen Hintergrunddienste.** Ein Dienst braucht einen
   klaren Zweck – „technisch möglich" ist keiner.
3. **SD-Karte schonen.** So wenig dauerhafte Schreiblast wie sinnvoll.
4. **Keine Datenbank ohne Nutzen.** Kein Monitoring-System, keine
   Historie ohne konkreten Anlass.
5. **Wenige aussagekräftige Werte statt vieler Messwerte.** Ein Urteil
   ist mehr wert als zehn Zahlen.
6. **Snapshot vor Änderung.** Vor größeren Eingriffen gibt es einen
   Rückfallpunkt.
7. **Sparsam, aber nicht asketisch.** RAM, SD-Schreiblast und
   Abhängigkeiten werden so klein wie möglich gehalten – aber nicht um
   jeden Preis. Wenn der Nutzen den Aufwand rechtfertigt, ist auch eine
   Abhängigkeit oder ein zusätzlicher Dienst in Ordnung. Die Frage lautet
   nicht „geht es ohne?", sondern „lohnt es sich?".

Daraus folgt auch die Abgrenzung: Core beschreibt den Server, nicht die
Anwendungen. Was eine Anwendung intern tut, gehört in ihr Repo.

## Einstieg

| Bereich | Inhalt |
|---|---|
| `TODO.md` | **Der Fahrplan** – was ansteht, wie dringend, wie nützlich, zum Abkreuzen |
| `registry/` | **Das Register** – Knoten, Geräte, Dienste. Die Quelle der Wahrheit. |
| `server/` | Die Maschine: Hardware, System, RAM, Netzwerk, Anbindung |
| `plattform/` | Die Dienste: Lüfter, Gateway, System-Etage, MeshCentral, Zertifikate |
| `betrieb/` | Der Betrieb: Deployment, Backup, Recovery, Sicherheit, Wartung |
| `entscheidungen/` | Warum etwas so ist (ADRs) |
| `vorfaelle/` | Was schiefging und was daraus folgte |
| `ideen/` | Gedanken, die noch keine Entscheidung sind |
| `archiv/` | Die alte Dokumentation (01–26), unverändert |

## Register-Werkzeuge

| Skript | Zweck |
|---|---|
| `src/utilities/inventory.py` | Bestandsaufnahme eines Knotens (JSON) |
| `src/utilities/validate_registry.py` | Register auf Fehler prüfen |
| `src/utilities/audit_registry.py` | Register gegen Inventur halten |

## Nicht zuständig

Anwendungsinterna, CHANGELOGs, Roadmaps, API-Details.
Die gehören in die jeweiligen Projekt-Repos.