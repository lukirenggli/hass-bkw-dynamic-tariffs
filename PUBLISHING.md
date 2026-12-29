# Version 1.1.2 mit GitHub Desktop veröffentlichen

Dieses Paket bereitet das Update von v1.1.1 auf **v1.1.2** vor. Der zuletzt
geprüfte öffentliche Release war v1.1.1. Es wurde nichts auf GitHub geändert,
kein Tag erstellt und kein Release veröffentlicht. Die neuen GitHub-Prüfungen
müssen nach deinem Upload ausgeführt werden.

## 1. Lokale Repository-Kopie aktualisieren

1. GitHub Desktop öffnen und **hass-bkw-dynamic-tariffs** auswählen.
2. **Fetch origin**, dann falls angeboten **Pull origin**. Sicherstellen, dass
   keine eigenen ungesicherten Änderungen übergangen werden.
3. Von aktuellem **main** einen Branch **release/1.1.2** erstellen.
4. Das ZIP ausserhalb deiner Repository-Kopie entpacken.
5. Den **Inhalt** des entpackten Ordners `hass-bkw-dynamic-tariffs` in die lokale
   Repository-Kopie kopieren und vorhandene Paketdateien ersetzen. Keinen
   zusätzlichen gleichnamigen Unterordner erzeugen.
6. Den vorhandenen **.git-Ordner behalten**. `.github`, `.gitignore` und
   `.gitattributes` sind mitzuliefern. Eigene zusätzliche Dateien nicht löschen.
   Falls du `.gitattributes` selbst angepasst hast, die vorhandenen Regeln behalten.
7. Eine eventuell noch vorhandene Datei
   `custom_components/bkw_dynamic_tariffs/brand/icon.svg` **explizit löschen**.
   Der Quelltext liegt in `assets/icon.svg`; die beiden Brand-PNGs behalten.
8. In der Changes-Liste prüfen: keine Zugangsdaten, keine `.storage`-Dateien,
   keine privaten Benutzer-IDs, keine heruntergeladenen realen Tarifpläne.

## 2. Commit: Summary und Description

**Summary** – genau diese Zeile:

```text
Release 1.1.2: fix BKW API and reduce recorder storage
```

**Description** – diese Zeilen:

```text
Migrate to the current BKW tariffs endpoint and request today and tomorrow separately.
Handle same-host HTTPS redirects safely and tolerate unpublished future tariffs.
Keep prices, forecast and slots live but exclude them from Recorder storage.
Add the portable ApexCharts dashboard and negative feed-in notification blueprint.
Update manifest, regression tests, changelog and release documentation to 1.1.2.
```

Die Texte stehen auch in **COMMIT_MESSAGE.txt**. Danach **Commit to release/1.1.2**,
**Publish branch** beziehungsweise **Push origin** und **Create Pull Request**.

PR-Titel: **Release 1.1.2: BKW API migration and recorder optimization**.
Die Description aus dem Commit kann auch als PR-Beschreibung dienen.
Ziel ist **dein Repository > main**, nicht `hacs/default`.

## 3. Prüfen, testen, zusammenführen

Die vier Jobs von **Validate** müssen auf dem neuen Stand erfolgreich sein:
Marketplace validation, Hassfest, unit-tests und ha-smoke-test.
Keine Prüfungen ignorieren oder zum Erzwingen des Release abschalten.

Offline bestehen im Erstellungspaket 91 Unit-Tests und die Strukturprüfung.
Das ersetzt den neuen GitHub-Lauf und den echten Test in deiner Installation
nicht. Vor dem Test ein HA-Backup erstellen. Beim Update insbesondere prüfen:

- kein HTTP-301-Einrichtungsfehler mehr;
- aktueller Tarif und Intervallgrenzen passen zur BKW-Antwort;
- fehlende morgige Tarife führen nicht zu erfundenen Preisen;
- Preiswechsel und Countdown laufen ohne zusätzliche lokale HTTP-Abrufe;
- Schwellen, Entity-IDs und optional aktivierte Sensoren bleiben erhalten;
- `prices`, `forecast`, `slots` sind live vorhanden;
- Dashboard und Blueprint lassen sich separat importieren.

PR erst danach zusammenführen. Anschliessend den erfolgreichen Validate-Lauf
auf **main** kontrollieren. Den geprüften main-Commit für den Release verwenden.

## 4. Vollständigen stabilen Release publizieren

Auf GitHub in **lukirenggli/hass-bkw-dynamic-tariffs**:

1. **Releases > Draft a new release** öffnen.
2. Bei **Choose a tag** `v1.1.2` eingeben und den Vorschlag
   **Create new tag: v1.1.2 on publish** anklicken.
3. **Target: main**; es muss der soeben geprüfte Stand sein.
4. **Release title: BKW Dynamic Tariffs 1.1.2**.
5. Inhalt von **RELEASE_NOTES.md** als Beschreibung kopieren. Die erste
   Überschrift darf weggelassen werden, wenn sie den Titel nur wiederholt.
6. **Set as a pre-release** ausgeschaltet lassen. Falls angeboten, als
   **latest release** kennzeichnen. Dann **Publish release**.
7. Kontrolle: Release ist veröffentlicht, kein Draft; Tag `v1.1.2` zeigt auf
   den neuen Commit; das Manifest am Tag enthält **1.1.2**.

Ein Tag allein, ein Commit auf main oder ein hochgeladenes ZIP reicht nicht.
`hacs.json` bleibt unverändert. Ein ZIP-Release-Asset ist nicht nötig: Das
Repository verwendet keine `zip_release`-Installation. Das gelieferte ZIP ist
für deine lokale GitHub-Desktop-Kopie, nicht als HA-App/Add-on zu installieren.

**Bestehende Tags v1.1.0/v1.1.1 nicht verschieben, löschen oder überschreiben.**
Falls v1.1.2 inzwischen schon veröffentlicht wurde, dieses Paket nicht unter
selbem Tag neu veröffentlichen; zuerst den nächsten Patchstand vorbereiten.

## 5. Wie Anwender das Update erhalten

Die Marketplace-Integration verwaltet für installierte Repositorys eine eigene
Update-Entität. Nach Erkennung des neuen stabilen Release erscheint er unter
**Einstellungen > Updates**. Anwender installieren das Update und starten
Home Assistant danach neu. Eine neue Update-Entität in BKW Dynamic Tariffs
selbst ist dafür nicht erforderlich; die vorhandenen BKW-Entitäten bleiben stabil.

Laut aktueller Marketplace-Dokumentation:

- Der Marketplace prüft den Katalog alle **6 Stunden** auf neue Versionen.
  Der neue Release muss zunächst im Katalog verarbeitet werden; eine Anzeige
  unmittelbar nach Publish ist deshalb nicht garantiert.
- Noch nicht katalogisierte Custom Repositorys werden beim HA-Start und danach
  alle **48 Stunden** direkt über GitHub geprüft, mit aktiver GitHub-Verbindung.
- Ein deaktivierter Marketplace liefert keine Updates.
- Rein manuell kopierte Integrationen ohne Marketplace-Verwaltung erhalten
  dadurch keine automatische Marketplace-Updatemeldung.

Wenn dein Repository bereits im Katalog aufgenommen wurde, für ein normales
Release **keinen neuen Aufnahme-PR** bei `hacs/default` erstellen. Ist die erste
Aufnahme noch offen, den bestehenden PR korrekt aktualisieren beziehungsweise
Rückfragen bearbeiten. Aufnahme und Release-Update sind unterschiedliche Prozesse.
GitHub Watch/Star/Follow ist nicht gleich einer Installation über Marketplace.

Es wird kein Update ungefragt auf den Geräten der Anwender installiert.
Dashboards und Blueprints aus den Beispielen werden nicht automatisch in deren
Konfiguration angelegt oder durch das Integrationsupdate ersetzt.

## 6. Update kontrollieren

- Öffentlicher Release: `https://github.com/lukirenggli/hass-bkw-dynamic-tariffs/releases/tag/v1.1.2`
  – erreichbar **erst nach deiner Veröffentlichung**.
- Auf dem GitHub-Release die zugehörige Version des Manifests kontrollieren.
- In einer über Marketplace verwalteten Testinstallation die angebotene Version
  und Release Notes prüfen; nach Installation HA neu starten.
- Falls das Update nicht sofort angezeigt wird, zunächst Katalog-/GitHub-
  Prüfzyklus abwarten und Marketplace-Verbindung sowie Fehlerprotokoll prüfen.
- Bei Problemen kein altes Release umtaggen: Fehler in einem neuen Patchrelease
  beheben. Für ein lokales Zurücksetzen ein geeignetes HA-Backup verwenden.

## Quellen und weiterführende Anleitung

- [Marketplace: Updates und Installation](https://www.home-assistant.io/integrations/marketplace/)
- [Katalog, Custom Repositorys und Prüfintervalle](https://contributors.home-assistant.io/marketplace/guides/catalog/)
- [BKW API](https://api.bkw.ch/api/dyntariffs/swagger/v1/swagger.json)
- [Testplan](TESTING.md)

Die Intervalle beziehen sich auf den aktuellen integrierten Marketplace; ältere
HACS-Versionen können andere Bedienwege und Prüfintervalle haben.
