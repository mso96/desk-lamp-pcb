# desk-lamp-pcb

Controller board for a desk lamp that moves and talks. It carries an ESP32-S3 module, six buffered
servo outputs, an I2S speaker amplifier, a header for an I2S microphone, a NeoPixel output with its own
power terminal, a Qwiic port for a VL53L1X distance sensor and USB-C for programming.

![top](docs/render-top.png)

| | |
|---|---|
| Revision | B (2026-12-15) |
| Board | 100 x 80 mm, 3 mm corner radius, 4 x M3 holes (3.2 mm, 4 mm from the edges) |
| Stackup | 2 layers, 1.6 mm FR4, **2 oz (70 um) outer copper** |
| MCU | ESP32-S3-WROOM-1-N16R8 (16 MB flash, 8 MB octal PSRAM) |
| Power | 5 V 10 A on a screw terminal, or USB-C 5 V for logic only |
| Files | `kicad/` project (KiCad 10), `fab/` manufacturing files, `docs/` schematic PDF and renders |

## Changes in rev B

| Change | Parts |
|---|---|
| TVS on the protected servo rail, after the reverse-polarity FET | D3 SMBJ5.0A |
| Servo signals buffered to 5 V, 100k pull-downs on the inputs, 220 ohm series resistors kept | U6 74AHCT541, C13, R22-R27 |
| Main 5 V input sense on GPIO8 (ADC1_CH7) | R18 100k, R19 47k, C14 100 nF |
| Speaker screw terminal in parallel with the JST PH | J8 KF301-5.0-2P |
| NeoPixel ring power terminal fed from the protected main input, bulk cap | J9 KF301-5.0-2P, C12 1000 uF 10 V |
| ESD clamp on the Qwiic lines | U7 USBLC6-2SC6 |
| 33 ohm source resistors on the mic clock lines (SCK, WS) | R20, R21 |
| Test pads for +5V_SERVO, +5V, +3V3, GND | TP1-TP4 (bare pads, not assembled) |
| 2 oz copper, DRC rules set to PCBWay's 2 oz limits | `kicad/desk-lamp-pcb.kicad_dru`, project rules |
| Footprints checked against drawings; USB-C, AON6411, KF301, JST PH adjusted | `kicad/lib/lamp.pretty` |
| BOM and centroid files in PCBWay's template columns, prices moved to a cost sheet | `fab/` |
| Board size unchanged (100 x 80 mm); J3, J5, J6, J7, D1, D2, C1, U4 area and R12-R17 moved a few mm | |

## What is on the board

- **Power input**: J1 screw terminal (KF301-5.0-2P, 17 A) -> F1 ATO blade fuse holder (10 A fuse) ->
  Q1 P-MOSFET reverse-polarity protection -> servo rail `+5V_SERVO`. D3 SMBJ5.0A TVS across the servo
  rail. C1 2200 uF / 16 V bulk cap. Red LED2 shows that the servo rail is live.
- **Servo outputs**: J10-J15, six 3-pin 2.54 mm headers, pin order GND-5V-SIG (pin 1 = GND at the
  board edge). GPIO9-14 (LEDC) -> U6 74AHCT541 (5 V supply) -> 220 ohm -> header. 100k pull-downs on
  the buffer inputs keep the servo lines low while the ESP32 is in reset or in the bootloader.
- **Logic 5 V** (`+5V`): fed from the servo rail through D1 (SS54C Schottky) and from USB VBUS through
  D2 (SS34 Schottky). The diodes keep USB from back-feeding the servo rail and the servo supply from
  back-feeding the USB host. Servos never run from USB.
- **Main input sense**: `+5V_SERVO` -> 100k -> GPIO8, 47k + 100 nF to GND. Ratio 0.320: 5.0 V reads
  1.60 V, 5.5 V reads 1.76 V, the 9.2 V TVS clamp level reads 2.94 V (still below 3.3 V). 0 V means the
  board runs from USB only.
- **3.3 V**: U3 AP7361C-33E LDO (1 A) from `+5V`. Green LED1 is the 3.3 V power LED.
- **USB-C** J2 (16-pin USB 2.0): 5.1k pull-downs on CC1/CC2, USBLC6-2SC6 ESD protection, native USB on
  GPIO19 (D-) / GPIO20 (D+). Programming and serial console work over this port without a UART adapter.
- **EN and BOOT** buttons: EN has a 10k pull-up and 1 uF to GND; BOOT pulls GPIO0 low, 10k pull-up.
- **Audio out**: U2 MAX98357A I2S class-D amp from `+5V`. Speaker on J8 (screw terminal) or J3
  (JST PH 2-pin), wired in parallel; use one. 4-8 ohm. GAIN_SLOT is left open (9 dB). SD_MODE is driven
  by GPIO7 through 1M: GPIO7 low = shutdown, GPIO7 high = mono (L+R)/2 with the chip's internal pull-down.
- **Microphone**: J6 header for an INMP441 breakout (3V3, GND, SCK, WS, SD, L/R=GND). SCK and WS leave
  the ESP32 through 33 ohm.
- **NeoPixel / WS2812 ring**: J5 (5V, DIN, GND). GPIO48 -> U4 74AHCT1G125 (3.3 V to 5 V) -> 330 ohm
  -> DIN. 22 uF at the connector, 100 nF at U4. J9 (+, -) and C12 1000 uF supply larger rings from the
  main input, see "NeoPixel ring power" below.
- **Qwiic / STEMMA QT** J4 (JST SH 4-pin) for the VL53L1X, 3.3 V I2C on GPIO41 (SDA) / GPIO42 (SCL)
  with 4.7k pull-ups and U7 USBLC6-2SC6 ESD clamps.
- **Breakout** J7 (1x10): 3V3, GND, U0TXD (GPIO43), U0RXD (GPIO44), GPIO1, GPIO2, GPIO38, GPIO39, GPIO40, GPIO21.
- **Test pads**: TP1 VSERVO (next to J10-J15), TP2 5V, TP3 3V3, TP4 GND (row below U3). 2 mm plated
  pads with 1 mm holes for a probe tip or a soldered wire.

### NeoPixel ring power

J5 pin 1 takes the ring supply from the logic rail `+5V`, which comes through D1 (about 0.4 V drop,
5 A diode shared with the ESP32 and the amplifier). That is fine for rings up to about 16-24 LEDs at
moderate brightness (under about 1 A).

Use J9 instead when the ring can draw more than about 1 A (more than 24 LEDs, or bright white), or when
the ring cable is long:

- Ring 5V to J9 `+`, ring GND to J9 `-`. Ring DIN and a GND wire to J5 pins 2 and 3. Leave J5 pin 1 open.
- J9 sits on `+5V_SERVO` (after fuse, FET and TVS) with C12 1000 uF next to it, so the ring current
  does not pass through D1 and the ring's switching load is buffered locally.
- Never connect the ring 5V to both J5 pin 1 and J9: that bridges D1, and on USB power USB would then
  feed the servo rail and its 3200 uF of capacitance.
- On USB power J9 is dead. Firmware should read GPIO8 and not drive the ring when the main input is off
  (the 330 ohm resistor limits the current into an unpowered ring to about 13 mA).

## Pinout

| GPIO | Module pin | Function | Notes |
|---|---|---|---|
| 0 | 27 | BOOT button | strapping pin, button + 10k pull-up only |
| 1 | 39 | breakout J7.5 | ADC1_CH0, free |
| 2 | 38 | breakout J7.6 | ADC1_CH1, free |
| 3 | 15 | not connected | strapping pin (JTAG source) |
| 4 | 4 | I2S0 BCLK -> MAX98357A | |
| 5 | 5 | I2S0 LRCLK -> MAX98357A | |
| 6 | 6 | I2S0 DOUT -> MAX98357A DIN | |
| 7 | 7 | AMP_SD -> 1M -> MAX98357A SD_MODE | low = amp off |
| 8 | 12 | VIN_SENSE (ADC1_CH7) | `+5V_SERVO` x 0.320 (100k / 47k, 100 nF) |
| 9 | 17 | SERVO1 PWM (LEDC) | U6 A5/Y5 -> 220 ohm -> J10 |
| 10 | 18 | SERVO2 PWM | U6 A4/Y4 -> J11 |
| 11 | 19 | SERVO3 PWM | U6 A3/Y3 -> J12 |
| 12 | 20 | SERVO4 PWM | U6 A2/Y2 -> J13 |
| 13 | 21 | SERVO5 PWM | U6 A1/Y1 -> J14 |
| 14 | 22 | SERVO6 PWM | U6 A0/Y0 -> J15 |
| 15 | 8 | I2S1 SCK -> 33 ohm -> mic J6.3 | |
| 16 | 9 | I2S1 WS -> 33 ohm -> mic J6.4 | |
| 17 | 10 | I2S1 SD <- mic J6.5 | |
| 18 | 11 | not connected | spare |
| 19 | 13 | USB D- | native USB |
| 20 | 14 | USB D+ | native USB |
| 21 | 23 | breakout J7.10 | |
| 35, 36, 37 | 28-30 | not connected | used by the octal PSRAM inside the module |
| 38 | 31 | breakout J7.7 | |
| 39 | 32 | breakout J7.8 | |
| 40 | 33 | breakout J7.9 | |
| 41 | 34 | I2C SDA (Qwiic J4.3) | 4.7k to 3V3, USBLC6 clamp |
| 42 | 35 | I2C SCL (Qwiic J4.4) | 4.7k to 3V3, USBLC6 clamp |
| 43 | 37 | U0TXD -> breakout J7.3 | debug UART |
| 44 | 36 | U0RXD -> breakout J7.4 | debug UART |
| 45 | 26 | not connected | strapping pin (VDD_SPI voltage) |
| 46 | 16 | not connected | strapping pin |
| 47 | 24 | not connected | spare |
| 48 | 25 | NeoPixel data -> U4 -> J5.2 | same pin as the RGB LED on Espressif DevKitC-1 |

The module has no pads for GPIO22-34. The table is generated from the same data as the schematic
(`ESP_PINS` in `scripts/design.py`), and the schematic notes block repeats the reserved-pin rules.
The servo buffer channels run in reverse order (SERVO1 on A5/Y5) so the outputs line up with J10-J15
without crossings; firmware sees no difference. The breakout header is unchanged from rev A.

### Pin check against the N16R8 rules

- GPIO26-37: none used. 35/36/37 are the only ones the module exposes; they are left unconnected.
- Strapping pins: GPIO0 only has the BOOT button and pull-up. GPIO3, GPIO45 and GPIO46 are unconnected,
  so the default strap levels apply (SPI boot, 3.3 V VDD_SPI). GPIO46 must not be pulled high at reset;
  nothing on the board does that.
- GPIO8 (new: input sense) is not a strapping pin and not used by flash or PSRAM. Its divider holds it
  between 0 and 1.8 V at reset, which has no boot function.
- GPIO9-14 now see 100k pull-downs and the 74AHCT541 inputs (CMOS, about 1 uA). Not strapping pins.
- GPIO19/20: USB only.
- GPIO43/44: only on the breakout header, free for a debug UART.
- GPIO47/48 run from VDD_SPI, which is 3.3 V on the N16R8 (not a 1.8 V "V" variant), so GPIO48 drives
  the 74AHCT1G125 input (TTL threshold, about 2 V) correctly.

### I2C bus

| Device | Address | Notes |
|---|---|---|
| VL53L1X (Qwiic J4) | 0x29 | default; can be changed in software if a second sensor is added |

Most VL53L1X breakouts carry their own pull-ups; in parallel with the 4.7k on this board the bus stays
within spec at 100/400 kHz. U7 adds a few pF per line. No other I2C devices are on the board.

## Design choices

| Part | Choice | Reason |
|---|---|---|
| Servo drive | ESP32-S3 LEDC, no PCA9685 | LEDC has 8 hardware PWM channels; at 50 Hz and 14-bit it gives about 1.2 us steps, enough for hobby servos. |
| Servo buffer | 74AHCT541 (TSSOP-20) on `+5V` | One package for six channels (two spare inputs tied to GND), inputs on one side and outputs on the other, one pair of output-enable pins tied low. TTL input threshold (V_IH 2.0 V) accepts 3.3 V; outputs swing to 5 V, which every hobby servo reads as high. Two 74AHCT125 would need two packages and eight enable pins tied. Powered from the logic rail, not the servo rail: `+5V` is decoupled and does not see the servo motor current. |
| Servo series resistors | 220 ohm after the buffer | Limits current if a plug is reversed or a servo back-drives the line; with 8 mA buffer outputs the drop is negligible. |
| Servo pull-downs | 100k per line at the buffer input | ESP32 pins float during reset and download mode; without the pull-downs the CMOS inputs could toggle and the servos twitch. Low = no pulses = servo idle. |
| TVS | SMBJ5.0A (Littelfuse), after Q1 | 5.0 V standoff, 6.4 V min breakdown, 9.2 V clamp at 65 A, 600 W. After Q1 a reversed supply is blocked by the FET and never reaches D3, so a swapped cable costs nothing. A supply that is too high (9 V, 12 V) is shorted through D3 until F1 opens; the fault current flows through Q1, which is rated -85 A continuous / -340 A pulsed. Q1's gate sees at most the clamp voltage (Vgs max is +-12 V). Before Q1 the TVS would conduct forward on a reversed supply and blow the fuse on every swapped cable. |
| Input sense | 100k / 47k, 100 nF | 5.5 V -> 1.76 V, inside the ADC range at 11/12 dB attenuation with margin for the clamp level. 34 uA load. 3 ms time constant filters servo noise. |
| Mic | INMP441 header, not on-board | A mic in the base would sit next to the servos, the amp and the speaker. A header lets the mic sit in the lamp head on a short cable. |
| Mic clock resistors | 33 ohm at the ESP32 | Source termination for SCK and WS on the cable to the lamp head: slower edges, less ringing and emission. SD (input) is left direct. |
| Qwiic ESD | USBLC6-2SC6 | The sensor sits in the lamp head on a cable and gets touched. Same part as U5, so no new BOM line. VBUS pin on 3V3. |
| Amp | MAX98357AETE+ | Requested part; filterless class-D, I2S in, no MCLK needed. |
| Speaker connector | KF301 screw terminal + JST PH in parallel | Screw terminal for loose speaker wires, PH for a pre-crimped lead. Same terminal part as J1 and J9. |
| Reverse polarity | AON6411 P-MOSFET, high side, gate to GND via 10k | Max 2.5 mOhm at Vgs = -4.5 V, so about 0.25 W at 10 A. A Schottky at 10 A would drop about 0.5 V and burn about 5 W. |
| Fuse | Littelfuse ATO blade holder (30 A) + 10 A ATO fuse | Standard car fuses are cheap, available everywhere and easy to swap (7.5/10/15 A). |
| Bulk caps | 2200 uF 16 V at Q1, 1000 uF 10 V at J9 | Servo start-up surges; local reservoir for a large ring at the far end of the rail. |
| OR-ing | SS54C (5 A, servo rail -> logic), SS34 (3 A, VBUS -> logic) | Simple, no back-feed between USB and the servo supply. |
| 3.3 V | AP7361C-33E (1 A, 360 mV dropout at 1 A, SOT-223) | The logic rail is about 4.5 V after the Schottky. AMS1117 needs about 1.1 V headroom. Worst-case LDO loss is about 0.6 W. |
| Level shifter | 74AHCT1G125 | TTL input threshold works from 3.3 V, output is 5 V for the WS2812 DIN. |
| Test pads | bare THT pads | No part cost, no assembly cost. |

Not added, on purpose: ESD diodes on the NeoPixel DIN (the 330 ohm resistor and the AHCT input/output
structure already limit a discharge into that line), series resistors on the amplifier I2S lines (short,
on-board, single load), a PCA9685 (not needed with the buffer).

## Power budget

All numbers are estimates from typical datasheet values. Servo figures are for MG996R at 5 V.

| Load | Rail | Typical | Worst case |
|---|---|---|---|
| Servos, 4-5 moving (about 0.3-0.6 A each), rest holding | +5V_SERVO | 1.5-2.5 A | 2.5 A per stalled servo: 5 stalled = 12.5 A, 6 = 15 A |
| NeoPixel ring on J5, e.g. 16 LEDs at 20-30 % | +5V (via D1) | 0.15-0.3 A | 60 mA per LED full white: 16 LEDs = 0.96 A |
| NeoPixel ring on J9 (large rings) | +5V_SERVO | depends on ring | 60 LEDs full white = 3.6 A |
| ESP32-S3 with WiFi | +3V3 (from +5V) | 0.1 A average | 0.5 A short TX peaks |
| MAX98357A, 4 ohm speaker, speech | +5V | 0.05-0.2 A | about 0.8 A at full 3.2 W |
| VL53L1X, mic, LEDs, buffers, divider, TVS leakage | +3V3 / +5V / +5V_SERVO | 32 mA | 43 mA (TVS up to 0.8 mA at 5 V) |
| **Total from J1** | | **about 2-3.5 A** | logic about 2.4 A + servos + J9 ring; above 10 A the fuse and supply limit |

Notes:
- A 5 V 10 A supply covers normal use. Several MG996R stalling at once will exceed it; keep the arm
  balanced, limit simultaneous moves in firmware, and expect the 10 A fuse to open on a hard jam.
- D1 carries the logic load (about 2.4 A worst case with a ring on J5, about 1.4 A with the ring on J9).
- On USB power alone only the logic rail runs, GPIO8 reads 0 V. Keep the ring dim, and keep the servo
  PWM off: the buffer is powered from USB and would drive the unpowered servo inputs.
- Copper: 2 oz outer layers. The input path (J1 -> F1 -> Q1) is a pair of copper areas about 6 mm wide,
  the servo rail is at least 7 mm wide from Q1 to the headers, the return is the solid bottom GND pour.
  IPC-2221 (external layer) for 2 oz copper: 10 A at 20 C rise needs about 2.4 mm of width; a 6 mm
  area carries 15 A with about 11 C rise. Rev A at 1 oz needed 4.7 mm for 10 A.

## Manufacturing (PCBWay)

Files in `fab/`:

| File | Content |
|---|---|
| `desk-lamp-pcb-gerbers.zip` | Gerbers (Protel extensions .gtl .gbl .gts .gbs .gto .gbo .gtp .gbp .gm1), Excellon drill (PTH and NPTH separate, mm), drill maps, job file (stackup with 0.07 mm copper) |
| `gerbers/` | the same files unzipped |
| `desk-lamp-pcb-bom.csv` / `.xlsx` | PCBA BOM in PCBWay's template columns: `Item #`, `*Designator`, `*Qty`, `Manufacturer`, `*Mfg Part #`, `Description / Value`, `*Package/Footprint`, `Type`, `Your Instructions / Notes` (LCSC part number, substitution rule, polarity note) |
| `desk-lamp-pcb-cpl.csv` / `.xlsx` | Centroid in PCBWay's sample columns: `Designator`, `Footprint`, `Mid X`, `Mid Y`, `Ref X`, `Ref Y`, `Pad X`, `Pad Y`, `TB`, `Rotation`, `Comment`. Units mm (written with an `mm` suffix, the sample uses `mil`), origin at the bottom-left board corner. Mid = centre of the copper pads, Ref = footprint origin, Pad = pad 1 (A1 on the USB-C) |
| `desk-lamp-pcb-cost.csv` / `.xlsx` | LCSC unit and extended prices per BOM line (not part of the PCBWay upload) |
| `reports/` | ERC and DRC reports (text and JSON), raw kicad-cli BOM and position exports |

Template sources (checked 2026-12-15):
- BOM: PCBWay sample BOM, https://www.pcbway.com/img/images/pcbway/Sample_BOM_PCBWay.xlsx, linked from
  https://www.pcbway.com/assembly-file-requirements.html and https://www.pcbway.com/smt_ordering_guide.html.
  The header row is copied as is (the sample puts it in row 6 under a title; here it is row 1).
- Centroid: PCBWay sample centroid file, https://www.pcbway.com/img/images/pcbway/a-sample-of-PCBWay-Centroid-File.txt,
  linked from https://www.pcbway.com/helpcenter/pcb_assembly_ordering/What_files_are_requested_for_assembly_production_.html
  (which asks for mm). PCBWay says through-hole parts may be left out of the centroid; they are included
  here so the assembler has their positions too.

### Bare PCB

1. pcbway.com -> PCB Instant Quote -> upload `fab/desk-lamp-pcb-gerbers.zip`.
2. Settings: 2 layers, 100 x 80 mm, FR-4, 1.6 mm, **finished copper 2 oz**, min track/spacing **8/8 mil**
   (the design uses 0.25 mm / 9.8 mil minimum track and 0.21 mm / 8.3 mil minimum clearance), min hole
   0.3 mm, green solder mask, white silkscreen, HASL lead-free (ENIG optional), no gold fingers.

### Assembled (PCBA)

Same as above, then tick "PCB Assembly", top side, and upload `desk-lamp-pcb-bom.xlsx` and
`desk-lamp-pcb-cpl.xlsx`. 72 parts on 37 BOM lines, all on the top side (56 SMD, 16 through-hole).
PCBWay checks the rotation of each part against its own library before assembly; confirm the
orientation of Q1, U1-U7, D1-D3, the LEDs, C1 and C12 in their review.

Not in the BOM: the 10 A ATO blade fuse for F1 (any automotive ATO/ATC fuse, buy locally), the mating
plugs/cables, and the four test pads (bare copper).

### Cost estimate

- Parts: about **12.85 USD per board** at LCSC quantity-10 prices (rev A: 11.83). Prices looked up
  2026-12-14/15 through the JLCPCB/LCSC parts search, cached in `data/parts_lookup.json`, per line in
  `fab/desk-lamp-pcb-cost.csv`. The rev B additions cost about 1.02 USD: buffer 0.33, TVS 0.10, 1000 uF
  0.20, two screw terminals 0.20, second USBLC6 0.16, ten resistors and two capacitors about 0.03.
- Assembly adds 18 placements over rev A (72 instead of 54).
- Bare boards: 2 oz copper adds a surcharge to PCBWay's 2-layer price (5-10 USD for 5-10 boards up to
  100 x 100 mm at 1 oz, before shipping). The exact 2 oz price shows only in the online quote.

## Checks

Run by `scripts/build.py`, reports in `fab/reports/`:

| Check | Errors | Warnings | Other |
|---|---|---|---|
| ERC (`kicad-cli sch erc`) | 0 | 1 | |
| DRC (`kicad-cli pcb drc --schematic-parity`) | 0 | 0 | 0 unconnected items, 0 parity issues |

Remaining warning:
- ERC `pin_to_pin`: the KiCad stock MAX98357A symbol types the exposed pad (pin 17) as "unspecified";
  it is tied to GND as the datasheet requires.

The rev A DRC warnings (USB-C silkscreen at the board edge) are gone: the local USB-C footprint has no
silkscreen outline.

### Design rules (PCBWay, 2 oz)

PCBWay's limits for 70 um finished outer copper, "normal process" column, from
https://www.pcbway.com/capabilities.html and the copper-weight table on
https://www.pcbway.com/helpcenter/ordering_parameter_instruction/What_is_the_Min_Track_Spacing_for_1oz__2oz__3oz__Copper_weight_.html:

| Limit | PCBWay 2 oz | Rule on this board |
|---|---|---|
| Track / space (outer) | 7 / 8 mil (0.178 / 0.203 mm) | 0.20 mm min track, 0.21 mm min clearance; net class clearance 0.22 mm (high-current nets 0.3 mm) |
| Annular ring, via | 7 mil | 0.18 mm min (vias are 0.8/0.4 mm and 1.0/0.5 mm, ESP32 pad vias 0.7/0.3 mm) |
| Annular ring, component hole | 12 mil | 0.305 mm min for plated holes of 0.5 mm and up (custom rule) |
| Hole to hole, via / component | 11 / 16 mil | 0.30 mm / 0.41 mm (custom rule) |
| Copper to board edge | 0.25 mm | 0.30 mm |

The two custom rules live in `kicad/desk-lamp-pcb.kicad_dru` (written by `gen_pro.py`); a DRC run with
tightened limits was used to confirm that kicad-cli applies them. No footprint-level clearance exception
is used: the fine-pitch parts meet 0.21 mm as built (MAX98357A TQFN 0.25 mm, 74AHCT541 TSSOP 0.25 mm,
ESP32 module 0.37 mm) or were adjusted (USB-C, see below).

### Footprint verification

| Part | Checked against | Result |
|---|---|---|
| USB-C HRO TYPE-C-31-M-12 (J2) | HRO drawing TYPE-C-31-M-12 rev A (2020-12-08, LCSC C165948), LCSC/EasyEDA footprint | Signal pads 0.30 mm at 0.50 mm pitch, pegs 5.78 mm apart, shell slots 8.65 mm apart: match. VBUS/GND pads: HRO 4.80 / 6.40 mm spans, KiCad stock had 4.90 / 6.50; moved to the HRO values. Rear shell slot 1.4 mm long on the drawing, KiCad 1.2 mm; changed. Pads narrowed to 0.27 / 0.55 mm for the 2 oz 8 mil space rule (gaps now 0.23-0.25 mm), shell pads widened to 1.25 mm for the 12 mil ring. |
| ATO holder Littelfuse 178.6165.0002 (F1) | Littelfuse FLR datasheet rev 060116, page 2 (178.6165) | 8 pins (4 per clip), 1.4 mm holes, 3.5 mm pitch within a clip, 5.8 mm between clips, 2.5 mm row pitch, 2.4 mm locking hole: KiCad footprint matches. LCSC footprint uses 1.5 mm holes; kept 1.4 per the maker. The drawing figures were read from a small image. |
| AON6411 DFN 5x6 (Q1) | AON6411 datasheet rev 1.1 (pinout, ratings), LCSC/EasyEDA footprint for C81007 | Pinout 1-3 S, 4 G, 5-8 D matches the netlist. KiCad AO_DFN-8 had 0.50 mm long lead pads; replaced with the LCSC land (0.58 x 1.08 mm pads, 5.67 mm row spacing, 4.1 x 4.6 mm drain pad, paste 61 %). AOS's own land-pattern PDF was not available (the link returned the tape-and-reel sheet). |
| KF301-5.0-2P (J1, J8, J9) | LCSC/EasyEDA footprint for C474881 | 5.0 mm pitch matches. Hole 1.4 mm (KiCad MKDS 1.3 mm) -> changed to 1.4 mm, pads 2.6 mm. Body about 10.7 x 7.7 mm, inside the MKDS courtyard (10 x 9.8 mm). |

## Rebuilding

The KiCad files are generated, not drawn by hand. `scripts/design.py` lists every part, its footprint,
its pin-to-net map, its board position and its sourcing data.

```
python3 scripts/build.py            # regenerate everything, reuse routing/desk-lamp-pcb.ses
python3 scripts/build.py --route    # also re-run Freerouting (sh scripts/get_tools.sh, needs Java)
python3 scripts/build.py --place    # unrouted board + DRC, for checking a placement change
python3 scripts/fpinfo.py Lib:Footprint sym:Lib:Symbol   # print pad / pin data
```

Steps: `make_local_lib.py` (local footprints in `kicad/lib/lamp.pretty`, changes listed in its
docstring), `gen_pro.py` (rules, custom DRC rules, net classes, library tables), `gen_sch.py`
(schematic with global net labels), `gen_pcb.py` (footprints, outline, zones, hand-placed copper in
the power section, silkscreen, GND stitching vias), `route.py` (Specctra DSN for Freerouting and SES
import), then kicad-cli for zone fill, ERC, DRC, Gerbers, drill, BOM, positions, PDF and renders,
and `fabout.py` for the PCBWay BOM, centroid and cost files. The high-current nets (VIN_RAW, VIN_FUSED,
+5V_SERVO) are copper zones; Freerouting is kept out of those areas with keepouts. Needs KiCad 10
(`kicad-cli` on PATH) and Python 3 (standard library only).

If you edit the board in the KiCad GUI, the generator will overwrite those edits on the next build;
from that point either keep editing in KiCad or move the change into `design.py`.

## Open decisions

1. **Copper weight**: the design is now drawn for 2 oz. It also meets PCBWay's (looser) 1 oz limits,
   so 1 oz can be ordered if cost matters more than servo headroom (10 A continuous stays fine at 1 oz).
2. **Ring connection**: J5 pin 1 or J9 per ring, see "NeoPixel ring power". Firmware should block
   ring output when GPIO8 reads no main input.
3. **TVS vs. wrong supply**: D3 clamps transients and opens F1 on a stiff over-voltage supply. A
   current-limited wrong supply (for example a 12 V 3 A adapter) cannot blow a 10 A fuse; D3 then
   heats and usually fails short, which protects the board but needs D3 replaced. A crowbar or an
   over-voltage cut-off FET would handle that case; not added.
4. **Servo power on USB**: the buffer runs on USB power while the servo rail is off. Firmware should
   keep LEDC off unless GPIO8 shows the main input.
5. **Mounting**: four M3 holes at 4 mm from the edges (92 x 72 mm pattern). Check against the lamp base.
6. **Fuse holder and board thickness**: Littelfuse shows the FLR holder on a 1.5 mm board; this board
   is 1.6 mm. The locking feature should still latch; the pins are soldered anyway.

## Caveats

- LCSC stock and prices change; JLCPCB-hosted lookups were used because lcsc.com blocks scripted access.
- The board was autorouted. It passes DRC, but route quality is not hand-tuned; the I2S and USB lines
  are short and not impedance controlled (not needed at these speeds and lengths).
- PCBWay's capability pages differ in age; the 2 oz figures above are from the copper-weight table
  dated 2024-06-13 and the capabilities page. Confirm in the quote review.
- The AON6411 land pattern follows the LCSC footprint, not an AOS land-pattern drawing.
- MAX98357A SD_MODE was checked against the Maxim datasheet: internal pull-down 100 kOhm +/-8 %,
  thresholds 0.16 V / 0.77 V / 1.4 V; 1M from a 3.3 V GPIO gives about 0.30 V, inside the (L+R)/2
  window. GAIN_SLOT open is taken as 9 dB; the open case was not re-read.
- SMBJ5.0A leakage is specified up to 0.8 mA at 5.0 V; supplies set above 5.5 V push D3 towards its
  6.4 V breakdown and raise that further.

## Licence

Hardware (schematic, board, fab files): CERN-OHL-P-2.0, see `LICENSE-HARDWARE`.
Scripts in `scripts/`: MIT, see `LICENSE-SOFTWARE`.
