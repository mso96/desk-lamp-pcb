# desk-lamp-pcb

Controller board for a desk lamp that moves and talks. It carries an ESP32-S3 module, six servo
outputs, an I2S speaker amplifier, a header for an I2S microphone, a NeoPixel output, a Qwiic port
for a VL53L1X distance sensor and USB-C for programming.

![top](docs/render-top.png)

| | |
|---|---|
| Board | 100 x 80 mm, 3 mm corner radius, 4 x M3 holes (3.2 mm, 4 mm from the edges) |
| Stackup | 2 layers, 1.6 mm FR4, 1 oz copper (2 oz recommended, see below) |
| MCU | ESP32-S3-WROOM-1-N16R8 (16 MB flash, 8 MB octal PSRAM) |
| Power | 5 V 10 A on a screw terminal, or USB-C 5 V for logic only |
| Files | `kicad/` project (KiCad 10), `fab/` manufacturing files, `docs/` schematic PDF and renders |

## What is on the board

- **Power input**: J1 screw terminal (KF301-5.0-2P, 17 A) -> F1 ATO blade fuse holder (10 A fuse) ->
  Q1 P-MOSFET reverse-polarity protection -> servo rail `+5V_SERVO`. C1 2200 uF / 16 V bulk cap on the
  servo rail. Red LED2 shows that the servo rail is live.
- **Servo outputs**: J10-J15, six 3-pin 2.54 mm headers, pin order GND-5V-SIG (pin 1 = GND at the
  board edge). Signals come straight from ESP32 LEDC channels through 220 ohm series resistors.
- **Logic 5 V** (`+5V`): fed from the servo rail through D1 (SS54C Schottky) and from USB VBUS through
  D2 (SS34 Schottky). The diodes keep USB from back-feeding the servo rail and the servo supply from
  back-feeding the USB host. Servos never run from USB.
- **3.3 V**: U3 AP7361C-33E LDO (1 A) from `+5V`. Green LED1 is the 3.3 V power LED.
- **USB-C** J2 (16-pin USB 2.0): 5.1k pull-downs on CC1/CC2, USBLC6-2SC6 ESD protection, native USB on
  GPIO19 (D-) / GPIO20 (D+). Programming and serial console work over this port without a UART adapter.
- **EN and BOOT** buttons: EN has a 10k pull-up and 1 uF to GND; BOOT pulls GPIO0 low, 10k pull-up.
- **Audio out**: U2 MAX98357A I2S class-D amp from `+5V`, speaker on J3 (JST PH 2-pin, 4-8 ohm).
  GAIN_SLOT is left open (9 dB). SD_MODE is driven by GPIO7 through 1M: GPIO7 low = shutdown,
  GPIO7 high = mono (L+R)/2 with the chip's internal pull-down. VDD decoupled with 100 nF + 10 uF.
- **Microphone**: J6 header for an INMP441 breakout (3V3, GND, SCK, WS, SD, L/R=GND).
- **NeoPixel / WS2812 ring**: J5 (5V, DIN, GND). GPIO48 -> U4 74AHCT1G125 (3.3 V to 5 V) -> 330 ohm
  -> DIN. 22 uF at the connector, 100 nF at U4.
- **Qwiic / STEMMA QT** J4 (JST SH 4-pin) for the VL53L1X, 3.3 V I2C on GPIO41 (SDA) / GPIO42 (SCL)
  with 4.7k pull-ups.
- **Breakout** J7 (1x10): 3V3, GND, U0TXD (GPIO43), U0RXD (GPIO44), GPIO1, GPIO2, GPIO38, GPIO39, GPIO40, GPIO21.

## Pinout

| GPIO | Module pin | Function | Notes |
|---|---|---|---|
| 0 | 27 | BOOT button | strapping pin, button + 10k pull-up only |
| 1 | 39 | breakout J7.5 | |
| 2 | 38 | breakout J7.6 | |
| 3 | 15 | not connected | strapping pin (JTAG source) |
| 4 | 4 | I2S0 BCLK -> MAX98357A | |
| 5 | 5 | I2S0 LRCLK -> MAX98357A | |
| 6 | 6 | I2S0 DOUT -> MAX98357A DIN | |
| 7 | 7 | AMP_SD -> 1M -> MAX98357A SD_MODE | low = amp off |
| 8 | 12 | not connected | spare |
| 9 | 17 | SERVO1 PWM (LEDC) | 220 ohm to J10 |
| 10 | 18 | SERVO2 PWM | 220 ohm to J11 |
| 11 | 19 | SERVO3 PWM | 220 ohm to J12 |
| 12 | 20 | SERVO4 PWM | 220 ohm to J13 |
| 13 | 21 | SERVO5 PWM | 220 ohm to J14 |
| 14 | 22 | SERVO6 PWM | 220 ohm to J15 |
| 15 | 8 | I2S1 SCK -> mic J6.3 | |
| 16 | 9 | I2S1 WS -> mic J6.4 | |
| 17 | 10 | I2S1 SD <- mic J6.5 | |
| 18 | 11 | not connected | spare |
| 19 | 13 | USB D- | native USB |
| 20 | 14 | USB D+ | native USB |
| 21 | 23 | breakout J7.10 | |
| 35, 36, 37 | 28-30 | not connected | used by the octal PSRAM inside the module |
| 38 | 31 | breakout J7.7 | |
| 39 | 32 | breakout J7.8 | |
| 40 | 33 | breakout J7.9 | |
| 41 | 34 | I2C SDA (Qwiic J4.3) | 4.7k to 3V3 |
| 42 | 35 | I2C SCL (Qwiic J4.4) | 4.7k to 3V3 |
| 43 | 37 | U0TXD -> breakout J7.3 | debug UART |
| 44 | 36 | U0RXD -> breakout J7.4 | debug UART |
| 45 | 26 | not connected | strapping pin (VDD_SPI voltage) |
| 46 | 16 | not connected | strapping pin |
| 47 | 24 | not connected | spare |
| 48 | 25 | NeoPixel data -> U4 -> J5.2 | same pin as the RGB LED on Espressif DevKitC-1 |

The module has no pads for GPIO22-34. The table is generated from the same data as the schematic
(`ESP_PINS` in `scripts/design.py`), and the schematic notes block repeats the reserved-pin rules.

### Pin check against the N16R8 rules

- GPIO26-37: none used. 35/36/37 are the only ones the module exposes; they are left unconnected.
- Strapping pins: GPIO0 only has the BOOT button and pull-up. GPIO3, GPIO45 and GPIO46 are unconnected,
  so the default strap levels apply (SPI boot, 3.3 V VDD_SPI). GPIO46 must not be pulled high at reset;
  nothing on the board does that.
- GPIO19/20: USB only.
- GPIO43/44: only on the breakout header, free for a debug UART.
- GPIO47/48 run from VDD_SPI, which is 3.3 V on the N16R8 (not a 1.8 V "V" variant), so GPIO48 drives
  the 74AHCT1G125 input (TTL threshold, about 2 V) correctly.

### I2C bus

| Device | Address | Notes |
|---|---|---|
| VL53L1X (Qwiic J4) | 0x29 | default; can be changed in software if a second sensor is added |

Most VL53L1X breakouts carry their own pull-ups; in parallel with the 4.7k on this board the bus stays
within spec at 100/400 kHz. No other I2C devices are on the board (servos do not use a PCA9685).

## Design choices

| Part | Choice | Reason |
|---|---|---|
| Servo drive | ESP32-S3 LEDC, no PCA9685 | LEDC has 8 hardware PWM channels; at 50 Hz and 14-bit it gives about 1.2 us steps, enough for hobby servos. Saves a chip, its passives and an I2C dependency. Plenty of free GPIOs. |
| Servo signal level | 3.3 V through 220 ohm | MG996R inputs switch reliably at 3.3 V in common practice; the resistor limits current if a cable is plugged in wrong or the servo back-drives the line. |
| Mic | INMP441 header, not on-board | A mic in the base would sit next to the servos, the amp and the speaker and would hear mostly gear noise. A header lets the mic sit in the lamp head on a short cable. ICS-43434-class parts are bottom-port LGA and need an acoustic hole in the PCB. |
| Amp | MAX98357AETE+ | Requested part; filterless class-D, I2S in, no MCLK needed. |
| Reverse polarity | AON6411 P-MOSFET, high side, gate to GND via 10k | About 4.6 mOhm at Vgs = -4.5 V, so about 0.5 W at 10 A. A Schottky at 10 A would drop about 0.5 V and burn about 5 W. |
| Fuse | Littelfuse ATO blade holder (30 A) + 10 A ATO fuse | Standard car fuses are cheap, available everywhere and easy to swap (7.5/10/15 A). SMD fuses at 10 A+ are hard to source and are soldered in. |
| Bulk cap | 2200 uF 16 V, 12.5 mm radial | Covers servo start-up surges; 16 V gives margin on a 5 V rail. |
| OR-ing | SS54C (5 A, servo rail -> logic), SS34 (3 A, VBUS -> logic) | Simple, no back-feed between USB and the servo supply. |
| 3.3 V | AP7361C-33E (1 A, 360 mV dropout at 1 A, SOT-223) | The logic rail is about 4.5 V after the Schottky. AMS1117 needs about 1.1 V headroom and would leave the ESP32 marginal during WiFi peaks; AP2112K and ME6211 are 600/500 mA parts. Worst-case LDO loss is about 0.6 W, so a buck is not needed. |
| Level shifter | 74AHCT1G125 | TTL input threshold works from 3.3 V, output is 5 V for the WS2812 DIN. |
| USB ESD | USBLC6-2SC6 | Common, cheap, low capacitance. |
| Connectors | JST PH for speaker, JST SH for Qwiic, 2.54 mm headers elsewhere | Match the usual breakouts and servo plugs. |

## Power budget

All numbers are estimates from typical datasheet values. Servo figures are for MG996R at 5 V.

| Load | Rail | Typical | Worst case |
|---|---|---|---|
| Servos, 4-5 moving (about 0.3-0.6 A each), rest holding | +5V_SERVO | 1.5-2.5 A | 2.5 A per stalled servo: 5 stalled = 12.5 A, 6 = 15 A |
| NeoPixel ring, e.g. 16 LEDs at 20-30 % | +5V | 0.15-0.3 A | 60 mA per LED full white: 16 LEDs = 0.96 A, 24 LEDs = 1.44 A |
| ESP32-S3 with WiFi | +3V3 (from +5V) | 0.1 A average | 0.5 A short TX peaks |
| MAX98357A, 4 ohm speaker, speech | +5V | 0.05-0.2 A | about 0.8 A at full 3.2 W |
| VL53L1X, mic, LEDs | +3V3 / +5V | 30 mA | 40 mA |
| **Total from J1** | | **about 2-3.5 A** | logic about 2.4 A + servos; above 10 A the fuse and supply limit |

Notes:
- A 5 V 10 A supply covers normal use. Several MG996R stalling at once will exceed it; keep the arm
  balanced, limit simultaneous moves in firmware, and expect the 10 A fuse to open on a hard jam.
- D1 carries the whole logic load in normal use (about 2.4 A worst case, about 1.2 W in the SMC package).
- On USB power alone only the logic rail runs. Keep the ring dim (a USB 2.0 port gives 500 mA, a USB-C
  charger with the 5.1k pull-downs at least 500 mA, often 1.5-3 A).
- Copper: the servo rail is a top-layer copper area at least 7 mm wide from Q1 to the headers, the
  return is the solid bottom GND pour, and the input path (J1 -> F1 -> Q1) is a pair of copper areas
  about 6 mm wide. With 1 oz copper, IPC-2221 gives about 20 C rise at 10 A for 4.7 mm of width,
  so 10 A continuous is fine. For heavy use near 15 A peaks, order **2 oz** copper; PCBWay offers
  it for 2-layer boards, the surcharge shows in the online quote.

## Manufacturing (PCBWay)

Files in `fab/`:

| File | Content |
|---|---|
| `desk-lamp-pcb-gerbers.zip` | Gerbers (Protel extensions .gtl .gbl .gts .gbs .gto .gbo .gtp .gbp .gm1), Excellon drill (PTH and NPTH separate, mm), drill maps, job file |
| `gerbers/` | the same files unzipped |
| `desk-lamp-pcb-bom.csv` / `.xlsx` | PCBA BOM: Item #, Designator, Qty, Manufacturer, Mfg Part #, Description / Value, Package / Footprint, Type (SMD/THT), Supplier, Supplier Part # (LCSC), Supplier Link, unit and extended price |
| `desk-lamp-pcb-cpl.csv` / `.xlsx` | Placement: Designator, Mid X, Mid Y, Layer, Rotation (mm, origin at the bottom-left board corner) |
| `reports/` | ERC and DRC reports (text and JSON), raw kicad-cli BOM and position exports |

### Bare PCB

1. pcbway.com -> PCB Instant Quote -> upload `fab/desk-lamp-pcb-gerbers.zip`.
2. Settings: 2 layers, 100 x 80 mm, FR-4, 1.6 mm, min track/spacing 6/6 mil (the design uses 0.15 mm
   minimum, most tracks 0.25 mm or wider), min hole 0.3 mm, green solder mask, white silkscreen,
   HASL lead-free (ENIG optional), 1 oz copper (2 oz if the servos work hard), no gold fingers.

### Assembled (PCBA)

Same as above, then tick "PCB Assembly", top side, and upload `desk-lamp-pcb-bom.xlsx` and
`desk-lamp-pcb-cpl.xlsx`. 54 parts on 31 BOM lines, 41 SMD and 13 through-hole, all on the top side.
PCBWay checks the rotation of each part against its own library before assembly; confirm the
orientation of Q1, U1-U5, D1, D2, the LEDs and C1 in their review.

Not in the BOM: the 10 A ATO blade fuse for F1 (any automotive ATO/ATC fuse, buy locally) and
the mating plugs/cables.

### Cost estimate

- Parts: about **11.80 USD per board** at LCSC quantity-10 prices (looked up 2026-12-14 through the
  JLCPCB/LCSC parts search, cached in `data/parts_lookup.json`). The ESP32-S3 module (4.77) and the fuse
  holder (1.99) are most of it.
- Bare boards: PCBWay's 2-layer price for boards up to 100 x 100 mm is in the 5-10 USD range for
  5-10 pieces before shipping; check the quote. PCBA adds setup, stencil and labour charges.

## Checks

Run by `scripts/build.py`, reports in `fab/reports/`:

| Check | Errors | Warnings | Other |
|---|---|---|---|
| ERC (`kicad-cli sch erc`) | 0 | 1 | |
| DRC (`kicad-cli pcb drc --schematic-parity`) | 0 | 2 | 0 unconnected items, 0 parity issues |

Remaining warnings:
- ERC `pin_to_pin`: the KiCad stock MAX98357A symbol types the exposed pad (pin 17) as "unspecified";
  it is tied to GND as the datasheet requires.
- DRC `silk_edge_clearance` (2x): the USB-C footprint outline runs to the board edge because the
  receptacle sits flush with the edge. The fab clips silkscreen at the outline.

Design rules set in the project and enforced by DRC: 0.15 mm minimum track and clearance (net classes
use 0.2 mm clearance, 0.25 mm signal tracks, 0.5 mm for +3V3/VBUS/GND, 0.8 mm for +5V), 0.3 mm minimum
drill, 0.6 mm minimum via diameter, 0.15 mm annular ring, 0.3 mm copper to edge.

## Rebuilding

The KiCad files are generated, not drawn by hand. `scripts/design.py` lists every part, its footprint,
its pin-to-net map, its board position and its sourcing data.

```
python3 scripts/build.py            # regenerate everything, reuse routing/desk-lamp-pcb.ses
python3 scripts/build.py --route    # also re-run Freerouting (sh scripts/get_tools.sh, needs Java)
```

Steps: `make_local_lib.py` (ESP32 footprint copy with 0.3 mm thermal-via drills in `kicad/lib/lamp.pretty`),
`gen_pro.py` (rules, net classes, library tables), `gen_sch.py` (schematic with global net labels),
`gen_pcb.py` (footprints, outline, zones, hand-placed copper in the power section, silkscreen, GND
stitching vias), `route.py` (Specctra DSN for Freerouting and SES import), then kicad-cli for zone fill,
ERC, DRC, Gerbers, drill, BOM, positions, PDF and renders. The high-current nets (VIN_RAW, VIN_FUSED,
+5V_SERVO) are copper zones; Freerouting is kept out of those areas with keepouts. Needs KiCad 10
(`kicad-cli` on PATH) and Python 3 (standard library only).

If you edit the board in the KiCad GUI, the generator will overwrite those edits on the next build;
from that point either keep editing in KiCad or move the change into `design.py`.

## Open decisions

1. **Servo signal level**: 3.3 V direct from LEDC. If a servo misbehaves at 3.3 V, the fix is a
   74AHCT125/74HCT245 buffer on the servo lines or a PCA9685 board on the Qwiic port.
2. **Copper weight**: 1 oz is enough for 10 A; choose 2 oz if more than four servos will often stall or
   push hard at the same time.
3. **Main-power sense**: firmware cannot tell whether the 5 V input is present (useful to limit the
   NeoPixel ring on USB power). A divider from `+5V_SERVO` to a spare GPIO (e.g. GPIO8) would add it.
4. **Overvoltage**: nothing clamps a wrong (e.g. 12 V) supply. A 5 V TVS (SMBJ5.0A) across the servo
   rail after the fuse would clamp it and blow the fuse.
5. **Ring size**: the 22 uF local cap suits rings up to about 24 LEDs on short wires. Larger rings or
   long cables want a 470-1000 uF electrolytic at the ring.
6. **Speaker connector**: JST PH 2-pin. Swap for a 2-pin screw terminal if the speaker wires are loose.
7. **Mounting**: four M3 holes at 4 mm from the edges (92 x 72 mm pattern). Check against the lamp base.

## Caveats

- Footprints are KiCad 10 stock footprints, checked against pad names and the datasheet pinouts for
  the AP7361C (SOT-223: 1 IN, 2 GND/tab, 3 OUT). The KF301-5.0-2P terminal uses the Phoenix MKDS 1,5
  5.0 mm footprint (same pitch and drill; body outline differs slightly). Compare the remaining
  footprints with the supplier drawings before ordering, in particular the HRO USB-C (TYPE-C-31-M-12),
  the ATO holder (178.6165.0002) and the AON6411 DFN.
- MAX98357A SD_MODE was checked against the Maxim datasheet: internal pull-down
  100 kOhm +/-8 %, comparator thresholds 0.16 V / 0.77 V / 1.4 V, GPIO through a series resistor is the
  datasheet's own configuration. 1M from a 3.3 V GPIO gives about 0.30 V, inside the (L+R)/2 window
  (0.16-0.77 V) over the pull-down tolerance. GAIN_SLOT open is taken as 9 dB; the datasheet figures
  confirm 6 dB tied to VDD and 12 dB tied to GND, the open case was not re-read.
- LCSC stock and prices change; JLCPCB-hosted lookups were used because lcsc.com blocks scripted access.
- The board was autorouted. It passes DRC, but route quality is not hand-tuned; the I2S and USB lines
  are short and not impedance controlled (not needed at these speeds and lengths).

## Licence

Hardware (schematic, board, fab files): CERN-OHL-P-2.0, see `LICENSE-HARDWARE`.
Scripts in `scripts/`: MIT, see `LICENSE-SOFTWARE`.
