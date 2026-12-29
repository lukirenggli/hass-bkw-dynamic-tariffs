# Testplan

## Automatisiert

```bash
python3 -m unittest discover -s tests -v
python3 scripts/check_repository.py
```

Die Standardbibliotheks-Unit-Tests importieren die Preismodule ohne Home Assistant.
API-Tests verwenden aiohttp-kompatible Mocks, keine Live-Requests. Ausserhalb
von Home Assistant wird `aiohttp` aus `requirements-dev.txt` benötigt. Auf GitHub wird
im weiteren Job HA 2026.11.3 installiert und `scripts/ha_smoke_test.py` ausgeführt.
Dieser Test verwendet Home Assistant selbst, keine nachgebauten HA-Klassen.
Hassfest und HACS-Action laufen unabhängig. Alle müssen vor Release grün sein.

## In deiner Home-Assistant-Testinstallation

Vorher ein Backup erstellen. Erste Automationen nur mit Benachrichtigungen testen.

- [ ] Repository über **Marketplace > Add from link** hinzufügen und installieren.
- [ ] Einrichtung mit Beispielschnitten oben 0.150, unten 0.050 CHF/kWh.
- [ ] Genau ein Gerät; 31 registrierte Entitäten, davon 14 aktiv und 17 deaktiviert.
- [ ] Alle 17 optionalen Sensoren aktivieren, dann die Zustände und Optionen prüfen.
- [ ] Aktuellen Preis und Intervallgrenzen mit der BKW-API vergleichen.
- [ ] Preiswechsel erfolgt ohne weiteren API-Abruf; Countdown sinkt minütlich.
- [ ] Gleiche Folgepreise erzeugen keinen fiktiven Preiswechsel.
- [ ] Heute: Zeitgewichtung, Minimum, Maximum und Tagesabdeckung kontrollieren.
- [ ] Beide Schwellen ändern, einschliesslich negativer Werte; Binary Sensoren reagieren sofort.
- [ ] Bei Gleichheit mit einer Schwelle `off`; niedrigere obere Schwelle als untere abgelehnt.
- [ ] Neustart: Schwellen erhalten, neuer API-Abruf; kein persistierter Preiscache.
- [ ] Aktualisieren-Button holt neue Daten; schnelle Klicks werden gebündelt.
- [ ] Netzwerkfehler: gültiger Cache bleibt, Diagnose meldet Fehler, Refresh bleibt bedienbar.
- [ ] Nach Ablauf ohne neuen Plan: aktueller Preis/Binary Sensoren `unavailable`, nicht null/off.
- [ ] Mitternacht: Statistiken wechseln ohne Extra-Request; bei fehlendem Tagesplan unavailable.
- [ ] Integration deaktivieren/entfernen: Timer beendet, keine verbleibenden API-Abfragen.
- [ ] Deutsche/englische Oberfläche und lokales Brand-Icon prüfen.
- [ ] Mindestens 24 Stunden Betrieb: 12-Stunden-Abrufe und potentielle Planlücken beobachten.

Das API-Intervall ist ein Coordinator-Pollingintervall, kein garantierter wall-clock
Cron-Zeitpunkt. Einrichtung, Neustarts und manuelle Abrufe sind zusätzliche Requests.


## Erweiterungstest 1.1.0

Offline bestehen **74 Tests**: 36 bisherige API-/Preis-Tests, 23 Planungs-Tests
und 15 Verhaltens-Tests der tatsächlichen Integrationsmethoden mit gemockten
Home-Assistant-Schnittstellen. Letztere sind **kein vollständiger HA-Laufzeittest**.

- [ ] Erstes Bild: günstigstes 4h-Fenster morgen und heutige 4h-Mitgliedschaft aktiv.
- [ ] Zweites Bild: genau die 17 entsprechenden Entitäten standardmässig deaktiviert.
- [ ] Aktivierte optionale Entitäten bleiben nach Neustart/Update aktiviert.
- [ ] Vorhersage-Zustand zeigt das nächste kommende Intervall; `forecast` nur Zukunft.
- [ ] Keine Zukunftsdaten: Vorhersage und morgen-Fenster unavailable, nicht erfunden.
- [ ] Zeitfenster-Sensoren haben Start/Ende und gewichteten Durchschnitt.
- [ ] Fenster-Mitgliedschaft wird am Start on und am Ende off.
- [ ] Gleiche Preise: frühestes Fenster; Prozentgruppen enthalten alle Preisgleichstände.
- [ ] Tageslücke: Ranking und Fenster unavailable, keine falschen Extremwerte.
- [ ] Letzte API-Aktualisierung ändert sich nicht bei lokalem Preiswechsel.
- [ ] `local_updated_at` und `evaluated_at` ändern sich bei lokaler Auswertung.
- [ ] Alter API-Fehler + schneller Refresh-Klick meldet keinen fiktiven neuen Fehler.
- [ ] HA-Smoke-Test aktiviert alle optionalen Entitäten und prüft das Neuladen.

Die optionale Dashboard-Beispielkarte ist YAML-/syntaktisch vorbereitet, aber
konnte hier nicht in einer realen HA-Frontend-/ApexCharts-Installation geprüft werden.

## CI bootstrap correction

The real-HA smoke test initializes `loader.async_setup(hass)` and then awaits
`async_load_base_functionality(hass)` before setting up the `homeassistant`
component. Constructing `HomeAssistant` alone does not initialize the loader
cache. This addresses the reported `KeyError: integrations` during test startup.
The repository check also guards this initialization order.

The full corrected smoke test still has to pass in GitHub Actions with HA
2026.11.3. Offline syntax/order checks are not a successful real-HA test.

### Network bootstrap correction

Before the BKW config flow, the smoke test now sets up HA's real `network`
component and creates the managed HTTP client session. This initializes network
adapters required by HA's DNS/zeroconf resolver and addresses the reported
`KeyError: network`. BKW API calls remain mocked. The network state is not
replaced by a fake dictionary and no integration dependencies were changed.
A preflight message distinguishes successful HTTP setup from later test stages.
This corrected real-HA path still needs a successful GitHub Actions run.

## Update 1.1.2

91 Offline-Tests prüfen unter anderem den neuen Endpoint, getrennte Tagesabfragen,
negative Preise, fehlende morgige Tarife, leere Tage, HTTP-/JSON-Fehler,
Redirect-Ziele/-Loops/-Limit, Sommer-/Winterzeit und die weiterhin live
verfügbaren unrecorded attributes. Die zwei YAML-Tests sind Strukturprüfungen,
keine vollständigen Dashboard-/Blueprint-Laufzeittests.

- [ ] Manuelle Testinstallation nach Backup auf 1.1.2 aktualisieren und HA neu starten.
- [ ] Heute nach 17 Uhr weiterhin explizit anfordern; nicht auf den API-Standardtag verlassen.
- [ ] Noch unveröffentlichter morgiger Tag: heutige Preise nutzbar, morgen unavailable.
- [ ] Live-Attribute vorhanden; kein neuer Recorder-Warnhinweis wegen dieser Listen.
- [ ] Bestehender Recorder-Verlauf des aktuellen skalaren Preises bleibt nutzbar.
- [ ] ApexCharts-Dashboard separat importieren; aktuelle/future Entity-IDs abgleichen.
- [ ] Blueprint separat importieren und Benachrichtigung vor Gerätesteuerung testen.
- [ ] Neuer GitHub-Lauf: alle vier Jobs grün, bevor v1.1.2 veröffentlicht wird.
- [ ] Marketplace-Testinstallation bietet nach Erkennung v1.1.2 an.

Live-Anfragen wurden über die öffentliche BKW-API geprüft: einzelne Tagesabfrage
mit vorhandenem Plan lieferte Werte; ein noch unveröffentlichter Tag und eine
kombinierte Zwei-Tage-Anfrage lieferten leere Preise. Der HTTP-Client dieses
Pakets konnte im Offline-Sandboxsystem nicht live ausgeführt werden.
