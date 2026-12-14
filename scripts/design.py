"""Single source of truth for the desk lamp board.

Every part: schematic symbol, footprint, pin -> net map, board placement and sourcing data.
gen_sch.py and gen_pcb.py both read this file, so schematic and PCB always carry the same netlist.

Board coordinates are in mm, origin at the top-left board corner, y pointing down (KiCad convention).
Rotation is KiCad footprint rotation in degrees (counter-clockwise as seen from the top).
"""

BOARD_W = 100.0
BOARD_H = 80.0
CORNER_R = 3.0
PROJECT = "desk-lamp-pcb"
REV = "A"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
HDR = "Connector_PinHeader_2.54mm:PinHeader_1x%02d_P2.54mm_Vertical"

# Sourcing data keyed by a short part key. price = USD per unit at qty 10 from the
# JLCPCB/LCSC parts search (see data/parts_lookup.json, looked up 2026-12-14).
SRC = {
    "R10k":   dict(mfr="UNI-ROYAL", mpn="0603WAF1002T5E", lcsc="C25804", price=0.0017, desc="10k 1% 0603 resistor"),
    "R5k1":   dict(mfr="UNI-ROYAL", mpn="0603WAF5101T5E", lcsc="C23186", price=0.0015, desc="5.1k 1% 0603 resistor"),
    "R4k7":   dict(mfr="UNI-ROYAL", mpn="0603WAF4701T5E", lcsc="C23162", price=0.0016, desc="4.7k 1% 0603 resistor"),
    "R1k":    dict(mfr="UNI-ROYAL", mpn="0603WAF1001T5E", lcsc="C21190", price=0.0015, desc="1k 1% 0603 resistor"),
    "R330":   dict(mfr="UNI-ROYAL", mpn="0603WAF3300T5E", lcsc="C23138", price=0.0014, desc="330R 1% 0603 resistor"),
    "R220":   dict(mfr="UNI-ROYAL", mpn="0603WAF2200T5E", lcsc="C22962", price=0.0016, desc="220R 1% 0603 resistor"),
    "R1M":    dict(mfr="UNI-ROYAL", mpn="0603WAF1004T5E", lcsc="C22935", price=0.0016, desc="1M 1% 0603 resistor"),
    "C100n":  dict(mfr="YAGEO", mpn="CC0603KRX7R9BB104", lcsc="C14663", price=0.0051, desc="100nF 50V X7R 0603 MLCC"),
    "C1u":    dict(mfr="Samsung", mpn="CL10A105KB8NNNC", lcsc="C15849", price=0.0087, desc="1uF 50V X5R 0603 MLCC"),
    "C10u":   dict(mfr="Samsung", mpn="CL21A106KAYNNNE", lcsc="C15850", price=0.0221, desc="10uF 25V X5R 0805 MLCC"),
    "C22u":   dict(mfr="Samsung", mpn="CL21A226MAQNNNE", lcsc="C45783", price=0.0739, desc="22uF 25V X5R 0805 MLCC"),
    "C2200u": dict(mfr="SamYoung", mpn="NXA16V2200M12.5*20 5.0TP", lcsc="C3002441", price=0.3742,
                   desc="2200uF 16V radial electrolytic, D12.5 x 20 mm, P5.0 mm, 35 mOhm"),
    "LEDr":   dict(mfr="Hubei KENTO", mpn="KT-0603R", lcsc="C2286", price=0.0077, desc="Red LED 0603"),
    "LEDg":   dict(mfr="Foshan NationStar", mpn="NCD0603G1", lcsc="C84267", price=0.0153, desc="Green LED 0603"),
    "ESP32":  dict(mfr="Espressif Systems", mpn="ESP32-S3-WROOM-1-N16R8", lcsc="C2913202", price=4.7726,
                   desc="ESP32-S3 module, 16 MB flash, 8 MB octal PSRAM, PCB antenna"),
    "AMP":    dict(mfr="Analog Devices (Maxim)", mpn="MAX98357AETE+T", lcsc="C910544", price=1.08,
                   desc="I2S 3.2 W class-D mono amplifier, TQFN-16 3x3"),
    "LDO":    dict(mfr="Diodes Inc", mpn="AP7361C-33E-13", lcsc="C500795", price=0.9983,
                   desc="1 A LDO 3.3 V, 340 mV dropout at 1 A, SOT-223"),
    "BUF":    dict(mfr="Texas Instruments", mpn="SN74AHCT1G125DBVR", lcsc="C7484", price=0.1262,
                   desc="Single buffer, TTL-level input, 3.3 V to 5 V level shift, SOT-23-5"),
    "ESD":    dict(mfr="STMicroelectronics", mpn="USBLC6-2SC6", lcsc="C7519", price=0.1616,
                   desc="USB 2.0 ESD protection, SOT-23-6"),
    "PFET":   dict(mfr="Alpha & Omega", mpn="AON6411", lcsc="C81007", price=0.8121,
                   desc="P-MOSFET -20 V -85 A, approx 4.6 mOhm at Vgs -4.5 V, DFN 5x6 (reverse polarity)"),
    "SS54":   dict(mfr="MDD", mpn="SS54C", lcsc="C16103", price=0.1017, desc="Schottky 40 V 5 A, SMC"),
    "SS34":   dict(mfr="MDD", mpn="SS34", lcsc="C8678", price=0.0344, desc="Schottky 40 V 3 A, SMA"),
    "USBC":   dict(mfr="Korean Hroparts", mpn="TYPE-C-31-M-12", lcsc="C165948", price=0.1866,
                   desc="USB-C 2.0 receptacle, 16 pin, SMD"),
    "PH2":    dict(mfr="JST", mpn="B2B-PH-K-S(LF)(SN)", lcsc="C5251182", price=0.1427,
                   desc="JST PH 2-pin vertical header, 2.0 mm (speaker)"),
    "SH4":    dict(mfr="JST", mpn="SM04B-SRSS-TB(LF)(SN)", lcsc="C160404", price=0.2272,
                   desc="JST SH 4-pin right angle SMD, 1.0 mm (Qwiic / STEMMA QT)"),
    "SW":     dict(mfr="XKB Connection", mpn="TS-1187A-B-A-B", lcsc="C318884", price=0.0197,
                   desc="Tactile switch SMD 5.1 x 5.1 mm"),
    "FUSEH":  dict(mfr="Littelfuse", mpn="178.6165.0002", lcsc="C207061", price=1.9852,
                   desc="PCB fuse holder for ATO blade fuses, 30 A (fit a 10 A ATO fuse)"),
    "TERM":   dict(mfr="Cixi Kefa", mpn="KF301-5.0-2P", lcsc="C474881", price=0.1015,
                   desc="Screw terminal 2-pin, 5.0 mm, 17 A, 14-22 AWG"),
    "H3":     dict(mfr="BOOMELE", mpn="2.54-1*3PPin", lcsc="C49257", price=0.029, desc="Pin header 1x3 2.54 mm vertical"),
    "H6":     dict(mfr="SHOU HAN", mpn="SH-PZ254V-1x6P", lcsc="C55629813", price=0.0461, desc="Pin header 1x6 2.54 mm vertical"),
    "H10":    dict(mfr="BOOMELE", mpn="2.54-1*10PPin", lcsc="C57369", price=0.0726, desc="Pin header 1x10 2.54 mm vertical"),
}

PARTS = []


def part(ref, symbol, value, footprint, pins, pos, src=None, block="", bom=True, dnp=False):
    PARTS.append(dict(ref=ref, symbol=symbol, value=value, footprint=footprint, pins=pins,
                      x=pos[0], y=pos[1], rot=pos[2], src=SRC.get(src) if src else None,
                      block=block, bom=bom, dnp=dnp))


# ---------------------------------------------------------------- power input
part("J1", "Connector:Screw_Terminal_01x02", "5V 10A IN",
     "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal",
     {"1": "VIN_RAW", "2": "GND"}, (13.0, 69.0, 270), "TERM", "power")
part("F1", "Device:Fuse", "ATO 10A", "Fuse:FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165",
     {"1": "VIN_RAW", "2": "VIN_FUSED"}, (23.0, 72.0, 0), "FUSEH", "power")
part("Q1", "Transistor_FET:AON6411", "AON6411", "Package_DFN_QFN:AO_DFN-8-1EP_5.55x5.2mm_P1.27mm_EP4.12x4.6mm",
     {"1": "+5V_SERVO", "2": "+5V_SERVO", "3": "+5V_SERVO", "4": "Q1_GATE", "5": "VIN_FUSED"},
     (44.0, 73.0, 180), "PFET", "power")
part("R1", "Device:R", "10k", R0603, {"1": "Q1_GATE", "2": "GND"}, (46.2, 67.2, 90), "R10k", "power")
part("C1", "Device:C_Polarized", "2200uF 16V", "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm",
     {"1": "+5V_SERVO", "2": "GND"}, (54.0, 75.0, 90), "C2200u", "power")
part("D1", "Device:D_Schottky", "SS54C", "Diode_SMD:D_SMC", {"1": "+5V", "2": "+5V_SERVO"},
     (54.0, 61.0, 0), "SS54", "power")
part("C2", "Device:C", "22uF", C0805, {"1": "+5V", "2": "GND"}, (47.0, 59.0, 90), "C22u", "power")
part("R2", "Device:R", "1k", R0603, {"1": "+5V_SERVO", "2": "LED2_A"}, (64.0, 77.6, 0), "R1k", "power")
part("LED2", "Device:LED", "RED servo 5V", LED0603, {"1": "GND", "2": "LED2_A"}, (68.0, 77.6, 180), "LEDr", "power")

# ---------------------------------------------------------------- USB-C
part("J2", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
     {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND",
      "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
      "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN",
      "A8": None, "B8": None, "SH": "GND"}, (3.6, 22.0, 270), "USBC", "usb")
part("U5", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
     {"1": "USB_DP", "6": "USB_DP", "3": "USB_DN", "4": "USB_DN", "2": "GND", "5": "VBUS"},
     (12.5, 22.0, 0), "ESD", "usb")
part("R4", "Device:R", "5.1k", R0603, {"1": "CC1", "2": "GND"}, (11.0, 16.5, 0), "R5k1", "usb")
part("R5", "Device:R", "5.1k", R0603, {"1": "CC2", "2": "GND"}, (11.0, 27.5, 0), "R5k1", "usb")
part("D2", "Device:D_Schottky", "SS34", "Diode_SMD:D_SMA", {"1": "+5V", "2": "VBUS"}, (14.0, 32.0, 0), "SS34", "usb")

# ---------------------------------------------------------------- 3.3 V
part("U3", "Regulator_Linear:AP7361C-33E", "AP7361C-33E", "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
     {"1": "+5V", "2": "GND", "3": "+3V3"}, (30.0, 30.0, 0), "LDO", "3v3")
part("C3", "Device:C", "10uF", C0805, {"1": "+5V", "2": "GND"}, (23.5, 27.6, 0), "C10u", "3v3")
part("C4", "Device:C", "22uF", C0805, {"1": "+3V3", "2": "GND"}, (23.5, 32.4, 0), "C22u", "3v3")
part("R3", "Device:R", "1k", R0603, {"1": "+3V3", "2": "LED1_A"}, (17.0, 8.0, 0), "R1k", "3v3")
part("LED1", "Device:LED", "GREEN 3V3", LED0603, {"1": "GND", "2": "LED1_A"}, (21.0, 8.0, 180), "LEDg", "3v3")

# ---------------------------------------------------------------- MCU
ESP_PINS = {
    "1": "GND", "2": "+3V3", "3": "EN",
    "4": "I2S_BCLK", "5": "I2S_LRCLK", "6": "I2S_DOUT", "7": "AMP_SD",
    "8": "MIC_SCK", "9": "MIC_WS", "10": "MIC_SD",
    "11": None, "12": None,                     # IO18, IO8 spare (not broken out)
    "13": "USB_DN", "14": "USB_DP",             # IO19, IO20
    "15": None, "16": None,                     # IO3, IO46 strapping: left alone
    "17": "SERVO1_PWM", "18": "SERVO2_PWM", "19": "SERVO3_PWM",
    "20": "SERVO4_PWM", "21": "SERVO5_PWM", "22": "SERVO6_PWM",   # IO9..IO14
    "23": "GPIO21", "24": None,                 # IO21 to breakout, IO47 spare
    "25": "NEO_DIN_3V3",                        # IO48
    "26": None,                                 # IO45 strapping: left alone
    "27": "BOOT",                               # IO0
    "28": None, "29": None, "30": None,         # IO35-37 used by octal PSRAM
    "31": "GPIO38", "32": "GPIO39", "33": "GPIO40",
    "34": "I2C_SDA", "35": "I2C_SCL",           # IO41, IO42
    "36": "U0RXD", "37": "U0TXD", "38": "GPIO2", "39": "GPIO1",
    "40": "GND", "41": "GND",
}
part("U1", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1-N16R8", "lamp:ESP32-S3-WROOM-1_Drill0.3",
     ESP_PINS, (50.0, 13.1, 0), "ESP32", "mcu")
part("C5", "Device:C", "10uF", C0805, {"1": "+3V3", "2": "GND"}, (36.5, 8.2, 90), "C10u", "mcu")
part("C6", "Device:C", "100nF", C0603, {"1": "+3V3", "2": "GND"}, (38.6, 8.2, 90), "C100n", "mcu")
part("R6", "Device:R", "10k", R0603, {"1": "+3V3", "2": "EN"}, (36.5, 12.6, 90), "R10k", "mcu")
part("C7", "Device:C", "1uF", C0603, {"1": "EN", "2": "GND"}, (38.6, 12.6, 90), "C1u", "mcu")
part("SW1", "Switch:SW_Push", "EN", "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
     {"1": "EN", "2": "GND"}, (31.0, 12.0, 0), "SW", "mcu")
part("R7", "Device:R", "10k", R0603, {"1": "+3V3", "2": "BOOT"}, (61.5, 28.5, 0), "R10k", "mcu")
part("SW2", "Switch:SW_Push", "BOOT", "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
     {"1": "BOOT", "2": "GND"}, (67.0, 30.0, 0), "SW", "mcu")

# ---------------------------------------------------------------- audio
part("U2", "Audio:MAX98357A", "MAX98357A", "Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm",
     {"1": "I2S_DOUT", "2": None, "3": "GND", "4": "AMP_SD_MODE", "7": "+5V", "8": "+5V",
      "9": "SPK_P", "10": "SPK_N", "11": "GND", "14": "I2S_LRCLK", "15": "GND", "16": "I2S_BCLK",
      "17": "GND"}, (18.0, 40.0, 0), "AMP", "audio")
part("C8", "Device:C", "10uF", C0805, {"1": "+5V", "2": "GND"}, (18.0, 46.8, 0), "C10u", "audio")
part("C9", "Device:C", "100nF", C0603, {"1": "+5V", "2": "GND"}, (18.0, 44.2, 0), "C100n", "audio")
part("R8", "Device:R", "1M", R0603, {"1": "AMP_SD", "2": "AMP_SD_MODE"}, (13.5, 41.0, 90), "R1M", "audio")
part("J3", "Connector_Generic:Conn_01x02", "SPEAKER", "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
     {"1": "SPK_P", "2": "SPK_N"}, (3.5, 40.0, 90), "PH2", "audio")
part("J6", "Connector_Generic:Conn_01x06", "INMP441 MIC", HDR % 6,
     {"1": "+3V3", "2": "GND", "3": "MIC_SCK", "4": "MIC_WS", "5": "MIC_SD", "6": "GND"},
     (2.8, 48.0, 0), "H6", "audio")

# ---------------------------------------------------------------- NeoPixel, I2C, breakout
part("U4", "74xGxx:74AHCT1G125", "74AHCT1G125", "Package_TO_SOT_SMD:SOT-23-5",
     {"1": "GND", "2": "NEO_DIN_3V3", "3": "GND", "4": "NEO_DOUT_5V", "5": "+5V"}, (84.0, 48.0, 0), "BUF", "io")
part("C10", "Device:C", "100nF", C0603, {"1": "+5V", "2": "GND"}, (84.0, 44.6, 0), "C100n", "io")
part("R9", "Device:R", "330", R0603, {"1": "NEO_DOUT_5V", "2": "NEO_DIN"}, (89.5, 49.0, 0), "R330", "io")
part("J5", "Connector_Generic:Conn_01x03", "NEOPIXEL", HDR % 3, {"1": "+5V", "2": "NEO_DIN", "3": "GND"},
     (97.2, 49.0, 0), "H3", "io")
part("C11", "Device:C", "22uF", C0805, {"1": "+5V", "2": "GND"}, (91.5, 53.5, 90), "C22u", "io")
part("J4", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "QWIIC VL53L1X",
     "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
     {"1": "GND", "2": "+3V3", "3": "I2C_SDA", "4": "I2C_SCL", "MP": "GND"}, (96.5, 14.0, 90), "SH4", "io")
part("R10", "Device:R", "4.7k", R0603, {"1": "+3V3", "2": "I2C_SDA"}, (89.0, 12.5, 0), "R4k7", "io")
part("R11", "Device:R", "4.7k", R0603, {"1": "+3V3", "2": "I2C_SCL"}, (89.0, 15.5, 0), "R4k7", "io")
part("J7", "Connector_Generic:Conn_01x10", "BREAKOUT", HDR % 10,
     {"1": "+3V3", "2": "GND", "3": "U0TXD", "4": "U0RXD", "5": "GPIO1", "6": "GPIO2",
      "7": "GPIO38", "8": "GPIO39", "9": "GPIO40", "10": "GPIO21"}, (97.2, 21.0, 0), "H10", "io")

# ---------------------------------------------------------------- servos
SERVO_X0 = 63.5
SERVO_DX = 5.08
for i in range(6):
    x = SERVO_X0 + i * SERVO_DX
    n = i + 1
    part("R%d" % (12 + i), "Device:R", "220", R0603, {"1": "SERVO%d_PWM" % n, "2": "SERVO%d_SIG" % n},
         (x, 63.0, 90), "R220", "servo")
    part("J%d" % (10 + i), "Connector_Generic:Conn_01x03", "SERVO%d" % n, HDR % 3,
         {"1": "GND", "2": "+5V_SERVO", "3": "SERVO%d_SIG" % n}, (x, 73.08, 180), "H3", "servo")

# ---------------------------------------------------------------- mechanical
for i, (x, y) in enumerate([(4.0, 4.0), (96.0, 4.0), (4.0, 76.0), (96.0, 76.0)]):
    part("H%d" % (i + 1), "Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", {},
         (x, y, 0), None, "mech", bom=False)

# Power nets get PWR_FLAGs in the schematic (nets fed only through passives/connectors).
PWR_FLAG_NETS = ["GND", "+5V", "+5V_SERVO", "VIN_RAW", "VIN_FUSED", "VBUS"]

# Net classes (track width mm). Nets not listed use Default (0.25 mm).
NETCLASS = {
    "Power": dict(width=0.8, clearance=0.2, via=(0.8, 0.4), nets=["+5V"]),
    "Rail": dict(width=0.5, clearance=0.2, via=(0.8, 0.4), nets=["+3V3", "VBUS", "GND"]),
    "HighCurrent": dict(width=2.0, clearance=0.3, via=(1.0, 0.5), nets=["+5V_SERVO", "VIN_RAW", "VIN_FUSED"]),
}

# Schematic blocks: (key, title, column). Blocks are stacked top to bottom inside each column.
BLOCKS = [
    ("power", "Power input: 5 V 10 A terminal, ATO fuse, reverse polarity P-FET, servo rail", 0),
    ("usb", "USB-C (native USB on GPIO19/20), ESD, VBUS OR-ing diode", 0),
    ("3v3", "3.3 V LDO and power LED", 0),
    ("mcu", "ESP32-S3-WROOM-1-N16R8, EN and BOOT", 1),
    ("audio", "Audio: MAX98357A amp + speaker, INMP441 mic header", 1),
    ("io", "NeoPixel level shifter, Qwiic I2C (VL53L1X 0x29), breakout", 2),
    ("servo", "Servo headers (GND-5V-SIG), LEDC PWM with series resistors", 2),
    ("mech", "Mounting holes", 2),
]
SCH_COLUMNS = [(15, 185), (210, 185), (405, 185)]   # (x, width) in sheet mm


def nets():
    out = {}
    for p in PARTS:
        for pin, n in p["pins"].items():
            if n:
                out.setdefault(n, []).append((p["ref"], pin))
    return out


if __name__ == "__main__":
    for n, pins in sorted(nets().items()):
        print("%-14s %2d  %s" % (n, len(pins), " ".join("%s.%s" % rp for rp in pins)))
