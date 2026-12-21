# UNTER DRUCK – Zuordnung der Bedienelemente

Das physische Bedienpult wurde am 19. Dezember 2026 getestet. Alle 12 Drehschalter und alle 8 Kontrollleuchten wurden einzeln identifiziert. Die IDs sind **aus Sicht des Spielers von links nach rechts** angeordnet. Bei Arbeiten an der Rückseite ist die Reihenfolge jeder Reihe einzeln umzukehren.

| Reihe | Vorderseite, von links nach rechts | Rückseite, von links nach rechts |
|---|---|---|
| Anzeigeinstrumente und Lautsprecher | SPK_L M01 M02 M03 M04 SPK_R | SPK_R M04 M03 M02 M01 SPK_L |
| Obere Drehschalter | R01 R02 R03 R04 | R04 R03 R02 R01 |
| Kontrollleuchten | L01 L02 L03 L04 L05 L06 L07 L08 | L08 L07 L06 L05 L04 L03 L02 L01 |
| Mittlere Drehschalter | R05 R06 R07 R08 | R08 R07 R06 R05 |
| Untere Drehschalter | R09 R10 · R11 R12 | R12 R11 · R10 R09 |

## Drehschalter

Jeder Drehschalter lässt sich im und gegen den Uhrzeigersinn durch vier mechanische Schaltstellungen drehen. **Der Controller unterscheidet nur drei gültige Messzustände.** Die Spalten mit den Uhrzeitangaben zeigen, wohin der Schaltergriff weist. Die Werte in den einzelnen Zellen entsprechen den erfassten Kontaktzuständen.

| ID | Position auf der Vorderseite | Kanal | Kontakte laut Original-Firmware | 12 Uhr | 3 Uhr | 6 Uhr | 9 Uhr |
|---|---|---|---|---|---|---|---|
| R01 | Oben 1 | SW4 | Y1 Br1 BL3 | Up | Open | Down | Open |
| R02 | Oben 2 | SW3 | Y2 Br2 BL3 | Up | Open | Down | Open |
| R03 | Oben 3 | SW2 | Y2 Br2 BL4 | Up | Open | Down | Open |
| R04 | Oben 4 | SW1 | Y1 Br1 BL4 | Down | Open | Up | Open |
| R05 | Mitte 1 | SW8 | Y1 Br1 BL2 | Open | Open | Down | Up |
| R06 | Mitte 2 | SW7 | Y2 Br2 BL2 | Open | Open | Down | Up |
| R07 | Mitte 3 | SW6 | Y2 Br2 BL1 | Open | Open | Down | Up |
| R08 | Mitte 4 | SW5 | Y1 Br1 BL1 | Open | Open | Down | Up |
| R09 | Unten 1 | SW12 | Y3 Br3 BL2 | Up | Open | Down | Open |
| R10 | Unten 2 | SW11 | Y3 Br3 BL3 | Up | Open | Down | Open |
| R11 | Unten 3 | SW10 | Y3 Br3 BL4 | Up | Open | Down | Open |
| R12 | Unten 4 | SW9 | Y3 Br3 BL1 | Up | Open | Down | Open |

- `Up` (oben) bedeutet, dass nur der Y-Kontakt erkannt wurde. `Down` (unten) bedeutet, dass nur der Br-Kontakt erkannt wurde. Bei **R04** sind die üblichen Messzustände für 12 und 6 Uhr vertauscht.
- **Open** (offen) bedeutet, dass keiner der beiden Kontakte erkannt wurde. UD1 sendet `Left or Right`. Dies entspricht **12 oder 3 Uhr in der mittleren Reihe** und **3 oder 9 Uhr in den übrigen Reihen**. Anhand einer einzelnen Messung lassen sich weder diese beiden Schaltstellungen unterscheiden noch die Drehrichtung bestimmen.
- `Invalid` (ungültig) bedeutet, dass beide Kontakte erkannt wurden. Bei **R02 (SW3), R04 (SW1) und R10 (SW11)** traten sporadisch widersprüchliche Kontaktzustände auf, auch bei unveränderter Schalterstellung. Diese Messwerte dürfen keine Spielereignisse auslösen. Die betreffenden Drehschalter sind erneut zu testen, bevor man sich auf sie verlässt.

Die Kontaktbezeichnungen stammen aus dem ursprünglichen Quellcode. Der Uno liest BL1 über D2, BL2 über D5, BL3 über D3 und BL4 über D4 ein. Die Kanalreihenfolge wurde beim Test durch die einzelne Betätigung der Drehschalter ermittelt. Die Leitungen wurden nicht auf Durchgang geprüft.

### Schnelltest mit allen Schaltergriffen auf 9 Uhr

Die abschließende Einstellung blieb über eine Minute lang stabil. Erwartet wird `Up` auf SW5–SW8 und `Left or Right` auf SW1–SW4 sowie SW9–SW12. So lassen sich die Zustandsmuster der einzelnen Reihen überprüfen. Die Drehschalter einzeln betätigen, um ihre Reihenfolge innerhalb der jeweiligen Reihe zu überprüfen.

## Kontrollleuchten

Die Kamera bestätigte die vollständige Ansteuerungsfolge von links nach rechts mit jeweils einem Impuls von 250 ms. Jede Kontrollleuchte erlosch vor dem nächsten Impuls. Die Registerspalten verwenden die bei null beginnende Bitnummerierung der Firmware.

| ID | Farbe der Leuchtkappe | Kanal | Register | Bit |
|---|---|---|---|---|
| L01 | Gelb | LED_8 | R2 | 2 |
| L02 | Gelb | LED_7 | R2 | 3 |
| L03 | Rot | LED_6 | R3 | 2 |
| L04 | Rot | LED_5 | R3 | 1 |
| L05 | Rot | LED_4 | R2 | 0 |
| L06 | Rot | LED_3 | R2 | 1 |
| L07 | Gelb | LED_2 | R3 | 0 |
| L08 | Rot | LED_1 | R3 | 4 |

Der Uno schiebt die Registerdaten in der Reihenfolge R3 → R2 → R1 und übernimmt sie über das Latch-Signal an A2 in die Ausgangsregister. `UD1 STATE` meldet die vorgegebenen Betriebszustände der Kontrollleuchten. Das Bedienpult liefert keine elektrische Rückmeldung darüber, ob eine Lampe tatsächlich leuchtet.

## Anzeigeinstrumente und Audio

Der Eigentümer bestätigte, dass M01, M02 und M04 (cremefarbene Skalen) sowie M03 (dunkle Skala) nicht verkabelt sind. Hinter den äußeren Lautsprechergittern befinden sich SPK_L und SPK_R. Die Lautsprecher werden über USB mit Strom versorgt und nutzen den 3,5-mm-Stereoausgang des Raspberry Pi 4 (`bcm2835 Headphones`). Die Sprachausgabe funktionierte. Die Zuordnung des linken und rechten Audiokanals wurde nicht separat getestet.

## Testaufbau und Firmware-Status

Der Raspberry Pi 4 kommunizierte über USB mit einem Arduino Uno R3 (`2341:0043`, 115200 Baud, 8N1). Die browserbasierte Überwachung empfing alle 12 Kanäle. In der abschließenden Testsitzung wurden 8.143 vollständige Meldungen ohne Parsing-Fehler protokolliert. Einige Meldungen enthielten die oben aufgeführten widersprüchlichen Kontaktzustände.

Die Abfrageroutine sah eine Einschwingzeit von 50 ms vor und erforderte pro Ansteuerung einen durchgehend anliegenden HIGH-Pegel von mindestens 20 ms. Ein vollständiger Abfragezyklus dauerte etwa 420 ms. Die alle 50 ms gesendeten Meldungen wiederholten die zuletzt erfassten Messwerte.

**Die ursprüngliche Uno-Firmware wurde wiederhergestellt** und alle 32.768 Bytes stimmten mit den Sicherungskopien überein. Der installierte ursprüngliche Sketch sendet keine UD1-Meldungen. Für die Abfrage der Drehschalter und die Impulstests der Kontrollleuchten wurden separate temporäre Firmware-Versionen verwendet. Die dauerhafte Ansteuerung der Beleuchtung bei gleichzeitiger Abfrage der Drehschalter während des Spielbetriebs wurde noch nicht überprüft.

Siehe [Simulator-Zuordnung](simulator/static/panel-map.json), [Hardware-Testprotokoll](docs/PANEL_MAP.md), [UD1-Protokoll und Build-Hinweise](docs/UNO.md) und [Uno-Firmware](firmware/unter_druck/unter_druck.ino).
