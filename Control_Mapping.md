# UNTER DRUCK control mapping

Physical panel tested on 19 December 2026. All 12 selectors and all 8 lamps were identified individually. IDs run **left to right as seen by the player**. When working from the rear, reverse each row independently.

| Row | Front, left to right | Rear, left to right |
|---|---|---|
| Instruments and speakers | SPK_L M01 M02 M03 M04 SPK_R | SPK_R M04 M03 M02 M01 SPK_L |
| Upper selectors | R01 R02 R03 R04 | R04 R03 R02 R01 |
| Lamps | L01 L02 L03 L04 L05 L06 L07 L08 | L08 L07 L06 L05 L04 L03 L02 L01 |
| Middle selectors | R05 R06 R07 R08 | R08 R07 R06 R05 |
| Lower selectors | R09 R10 · R11 R12 | R12 R11 · R10 R09 |

## Rotary selectors

Each selector turns clockwise and counterclockwise through four mechanical positions. **The controller distinguishes only three valid readings.** The clock columns show where the handle points. The values in each cell are contact readings.

| ID | Front position | Channel | Legacy contacts | 12 o'clock | 3 o'clock | 6 o'clock | 9 o'clock |
|---|---|---|---|---|---|---|---|
| R01 | Upper 1 | SW4 | Y1 Br1 BL3 | Up | Open | Down | Open |
| R02 | Upper 2 | SW3 | Y2 Br2 BL3 | Up | Open | Down | Open |
| R03 | Upper 3 | SW2 | Y2 Br2 BL4 | Up | Open | Down | Open |
| R04 | Upper 4 | SW1 | Y1 Br1 BL4 | Down | Open | Up | Open |
| R05 | Middle 1 | SW8 | Y1 Br1 BL2 | Open | Open | Down | Up |
| R06 | Middle 2 | SW7 | Y2 Br2 BL2 | Open | Open | Down | Up |
| R07 | Middle 3 | SW6 | Y2 Br2 BL1 | Open | Open | Down | Up |
| R08 | Middle 4 | SW5 | Y1 Br1 BL1 | Open | Open | Down | Up |
| R09 | Lower 1 | SW12 | Y3 Br3 BL2 | Up | Open | Down | Open |
| R10 | Lower 2 | SW11 | Y3 Br3 BL3 | Up | Open | Down | Open |
| R11 | Lower 3 | SW10 | Y3 Br3 BL4 | Up | Open | Down | Open |
| R12 | Lower 4 | SW9 | Y3 Br3 BL1 | Up | Open | Down | Open |

- `Up` means only the Y contact registered. `Down` means only the Br contact registered. **R04** reverses the usual 12 and 6 o'clock readings.
- **Open** means neither contact registered. UD1 sends `Left or Right`. This covers **12 or 3 o'clock on the middle row** and **3 or 9 o'clock elsewhere**. A single reading cannot resolve the pair or establish rotation direction.
- `Invalid` means both contacts registered. **R02 (SW3), R04 (SW1) and R10 (SW11)** showed intermittent conflicts, including while held. Ignore these samples for game triggers and retest those selectors before relying on them.

The legacy source supplies the contact labels. The Uno reads BL1 on D2, BL2 on D5, BL3 on D3 and BL4 on D4. The test established channel order by moving the selectors individually. Wire continuity was not measured.

### Quick check with every handle at 9 o'clock

The final arrangement stayed stable for over a minute. Expect `Up` on SW5–SW8 and `Left or Right` on SW1–SW4 and SW9–SW12. This checks the row patterns. Turn selectors individually to check their order within each row.

## Indicator lamps

The camera confirmed the complete left-to-right sweep, one 250 ms pulse at a time. Each lamp went dark before the next pulse. The register columns use the firmware's zero-based bit numbers.

| ID | Lens | Channel | Register | Bit |
|---|---|---|---|---|
| L01 | Yellow | LED_8 | R2 | 2 |
| L02 | Yellow | LED_7 | R2 | 3 |
| L03 | Red | LED_6 | R3 | 2 |
| L04 | Red | LED_5 | R3 | 1 |
| L05 | Red | LED_4 | R2 | 0 |
| L06 | Red | LED_3 | R2 | 1 |
| L07 | Yellow | LED_2 | R3 | 0 |
| L08 | Red | LED_1 | R3 | 4 |

The Uno shifts registers in R3 → R2 → R1 order and latches on A2. `UD1 STATE` reports commanded lamp modes. The panel provides no electrical feedback to confirm that a bulb actually lit.

## Instruments and audio

The owner confirmed that M01, M02 and M04 (cream faces) and M03 (dark face) are unwired. The outer grilles are SPK_L and SPK_R. The speakers use USB power and the Raspberry Pi 4's 3.5 mm stereo output (`bcm2835 Headphones`). Speech playback worked. Left and right channel routing was not tested separately.

## Test setup and firmware status

The Raspberry Pi 4 communicated with an Arduino Uno R3 over USB (`2341:0043`, 115200 baud, 8N1). The browser monitor received all 12 channels. The final session logged 8,143 complete reports with no parsing errors. Some reports contained the contact conflicts listed above.

The scanner allowed 50 ms for settling and required a sustained 20 ms high per drive. A full scan took about 420 ms. Reports every 50 ms repeated the latest readings.

**The original Uno firmware was restored** and all 32,768 bytes matched the backups. The installed legacy sketch does not send UD1 reports. The selector scanner and lamp pulse tests used separate temporary builds. Continuous lighting and simultaneous scanning during gameplay remain unverified.

See the [simulator map](simulator/static/panel-map.json), [hardware test record](docs/PANEL_MAP.md), [UD1 protocol and build notes](docs/UNO.md) and [Uno firmware](firmware/unter_druck/unter_druck.ino).
