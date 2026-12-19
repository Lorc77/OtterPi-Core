# Ideen

Gedanken, die noch keine Entscheidung sind. Eine Zeile, ein Datum,
keine Struktur.

**Beim Sichten:** `idee` → `geplant` → `entschieden` → `verworfen`
(mit Grund). Das Alter ist das Signal, nicht der Status.

## Inbox

- 2026-12-16 — Config-Backup für den Logger: reicht das `.env.example`,
  oder sind die echten Werte (Geräteadressen, Token) nicht im Repo?
- 2026-12-16 — `smem` für Einmal-Analysen, wenn cgroup nicht reicht?

## Umgesetzt

- 2026-12-16 — `MemoryPeak` und `MemorySwapCurrent` in die Statusseite?
  → Umgesetzt am 19.12.2026: Die Kacheln zeigen `Peak` und `Swap`.

## Verworfen

- 2026-12-16 — DTB bearbeiten, um `cgroup_disable=memory` zu entfernen.
  Grund: Bootrisiko, und bei jedem `raspi-firmware`-Update überschrieben.
- 2026-12-16 — `/etc/default/raspi-extra-cmdline` für Kernel-Parameter.
  Grund: Existiert auf diesem System nicht, kein Hook liest sie.
- 2026-12-16 — `npm audit fix --force` für MeshCentral.
  Grund: Würde MeshCentral auf 1.1.12 stufen oder die
  Backup-Verschlüsselung brechen.
- 2026-12-16 — System-Node entfernen.
  Grund: 154 Pakete, 50 MB Gewinn – schlechter Tausch.
- 2026-12-16 — Node 24 über `/usr/bin/node` legen.
  Grund: Hybrid, den apt bei jedem Update überschreibt.