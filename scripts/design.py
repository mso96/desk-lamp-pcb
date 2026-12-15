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
REV = "B"
COPPER_MM = 0.070           # finished outer copper, 2 oz

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
HDR = "Connector_PinHeader_2.54mm:PinHeader_1x%02d_P2.54mm_Vertical"

# Sourcing data keyed by a short part key. price = USD per unit at qty 10 from the
# JLCPCB/LCSC parts search (see data/parts_lookup.json, looked up 2026-12-14 and 2026-12-15).
# alt=True: generic part, an equivalent (same value, rating, package) is acceptable.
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
                   desc="P-MOSFET -20 V -85 A, max 2.5 mOhm at Vgs -4.5 V, Vgs max +-12 V, DFN 5x6 (reverse polarity)"),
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
    # rev B additions
    "R100k":  dict(mfr="UNI-ROYAL", mpn="0603WAF1003T5E", lcsc="C25803", price=0.0020, desc="100k 1% 0603 resistor"),
    "R47k":   dict(mfr="UNI-ROYAL", mpn="0603WAF4702T5E", lcsc="C25819", price=0.0033, desc="47k 1% 0603 resistor"),
    "R33":    dict(mfr="UNI-ROYAL", mpn="0603WAF330JT5E", lcsc="C23140", price=0.0018, desc="33R 1% 0603 resistor"),
    "TVS":    dict(mfr="Littelfuse", mpn="SMBJ5.0A", lcsc="C83333", price=0.1043,
                   desc="TVS diode unidirectional, 5.0 V standoff, 6.4 V min breakdown, 9.2 V clamp at 65 A, 600 W, SMB"),
    "BUF8":   dict(mfr="Texas Instruments", mpn="SN74AHCT541PWR", lcsc="C50989", price=0.3255,
                   desc="Octal buffer, TTL-level inputs, 5 V outputs, 8 mA, TSSOP-20 (servo signals)"),
    "C1000u": dict(mfr="SamYoung", mpn="NXA 10V1000 M 8*15", lcsc="C350135", price=0.1958,
                   desc="1000uF 10V radial electrolytic, D8 x 15 mm, P3.5 mm, 87 mOhm"),
}
for _k in ("R10k", "R5k1", "R4k7", "R1k", "R330", "R220", "R1M", "R100k", "R47k", "R33",
           "C100n", "C1u", "C10u", "C22u", "LEDr", "LEDg", "H3", "H6", "H10"):
    SRC[_k]["alt"] = True

# Project-local footprints (kicad/lib/lamp.pretty, built by make_local_lib.py)
FP_USBC = "lamp:USB_C_Receptacle_HRO_TYPE-C-31-M-12_2oz"
FP_PFET = "lamp:AON6411_DFN5x6_LCSC"
FP_KF301 = "lamp:TerminalBlock_KF301-5.0-2P"
FP_PH2 = "lamp:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical_2oz"

PARTS = []


def part(ref, symbol, value, footprint, pins, pos, src=None, block="", bom=True, dnp=False):
    PARTS.append(dict(ref=ref, symbol=symbol, value=value, footprint=footprint, pins=pins,
                      x=pos[0], y=pos[1], rot=pos[2], src=SRC.get(src) if src else None, srckey=src,
                      block=block, bom=bom, dnp=dnp))


# ---------------------------------------------------------------- power input
part("J1", "Connector:Screw_Terminal_01x02", "5V 10A IN", FP_KF301,
     {"1": "VIN_RAW", "2": "GND"}, (13.0, 69.0, 270), "TERM", "power")
part("F1", "Device:Fuse", "ATO 10A", "Fuse:FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165",
     {"1": "VIN_RAW", "2": "VIN_FUSED"}, (23.0, 72.0, 0), "FUSEH", "power")
part("Q1", "Transistor_FET:AON6411", "AON6411", FP_PFET,
     {"1": "+5V_SERVO", "2": "+5V_SERVO", "3": "+5V_SERVO", "4": "Q1_GATE", "5": "VIN_FUSED"},
     (44.0, 73.0, 180), "PFET", "power")
part("R1", "Device:R", "10k", R0603, {"1": "Q1_GATE", "2": "GND"}, (46.2, 67.2, 90), "R10k", "power")
# D3 sits on the protected rail after Q1: a swapped supply is blocked by Q1 and never reaches it,
# an over-voltage supply is clamped (9.2 V at 65 A) and the fault current opens F1.
part("D3", "Diode:SMAJ5.0A", "SMBJ5.0A", "Diode_SMD:D_SMB", {"1": "+5V_SERVO", "2": "GND"},
     (59.8, 62.0, 270), "TVS", "power")
part("C1", "Device:C_Polarized", "2200uF 16V", "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm",
     {"1": "+5V_SERVO", "2": "GND"}, (54.5, 75.0, 90), "C2200u", "power")
part("D1", "Device:D_Schottky", "SS54C", "Diode_SMD:D_SMC", {"1": "+5V", "2": "+5V_SERVO"},
     (52.4, 61.0, 0), "SS54", "power")
part("C2", "Device:C", "22uF", C0805, {"1": "+5V", "2": "GND"}, (46.4, 59.0, 90), "C22u", "power")
part("R2", "Device:R", "1k", R0603, {"1": "+5V_SERVO", "2": "LED2_A"}, (64.0, 77.6, 0), "R1k", "power")
part("LED2", "Device:LED", "RED servo 5V", LED0603, {"1": "GND", "2": "LED2_A"}, (68.0, 77.6, 180), "LEDr", "power")
# main-input sense: +5V_SERVO -> 100k -> VIN_SENSE -> 47k || 100nF -> GND, read on GPIO8 (ADC1_CH7)
part("R18", "Device:R", "100k", R0603, {"1": "+5V_SERVO", "2": "VIN_SENSE"}, (58.6, 56.8, 90), "R100k", "power")
part("R19", "Device:R", "47k", R0603, {"1": "VIN_SENSE", "2": "GND"}, (38.4, 21.8, 0), "R47k", "power")
part("C14", "Device:C", "100nF", C0603, {"1": "VIN_SENSE", "2": "GND"}, (38.4, 23.6, 0), "C100n", "power")
# test points (bare THT pads, not assembled)
TP_FP = "TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm"
part("TP1", "Connector:TestPoint", "+5V_SERVO", TP_FP, {"1": "+5V_SERVO"}, (73.0, 77.4, 0), None, "power", bom=False)
part("TP2", "Connector:TestPoint", "+5V", TP_FP, {"1": "+5V"}, (37.0, 37.5, 0), None, "power", bom=False)
part("TP3", "Connector:TestPoint", "+3V3", TP_FP, {"1": "+3V3"}, (40.5, 37.5, 0), None, "power", bom=False)
part("TP4", "Connector:TestPoint", "GND", TP_FP, {"1": "GND"}, (44.0, 37.5, 0), None, "power", bom=False)

# ---------------------------------------------------------------- USB-C
part("J2", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", FP_USBC,
     {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND",
      "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
      "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN",
      "A8": None, "B8": None, "SH": "GND"}, (3.6, 22.0, 270), "USBC", "usb")
part("U5", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
     {"1": "USB_DP", "6": "USB_DP", "3": "USB_DN", "4": "USB_DN", "2": "GND", "5": "VBUS"},
     (12.5, 22.0, 0), "ESD", "usb")
part("R4", "Device:R", "5.1k", R0603, {"1": "CC1", "2": "GND"}, (11.0, 16.5, 0), "R5k1", "usb")
part("R5", "Device:R", "5.1k", R0603, {"1": "CC2", "2": "GND"}, (11.0, 27.5, 0), "R5k1", "usb")
part("D2", "Device:D_Schottky", "SS34", "Diode_SMD:D_SMA", {"1": "+5V", "2": "VBUS"}, (16.4, 32.0, 0), "SS34", "usb")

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
    "11": None,                                 # IO18 spare (not broken out)
    "12": "VIN_SENSE",                          # IO8 = ADC1_CH7, main 5 V input sense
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
part("J8", "Connector:Screw_Terminal_01x02", "SPEAKER", FP_KF301,
     {"1": "SPK_P", "2": "SPK_N"}, (5.4, 31.5, 270), "TERM", "audio")
part("J3", "Connector_Generic:Conn_01x02", "SPEAKER", FP_PH2,
     {"1": "SPK_P", "2": "SPK_N"}, (3.5, 44.0, 90), "PH2", "audio")
part("J6", "Connector_Generic:Conn_01x06", "INMP441 MIC", HDR % 6,
     {"1": "+3V3", "2": "GND", "3": "MIC_SCK_J", "4": "MIC_WS_J", "5": "MIC_SD", "6": "GND"},
     (2.8, 48.5, 0), "H6", "audio")
# source termination for the mic clock lines that run on a cable to the lamp head
part("R20", "Device:R", "33", R0603, {"1": "MIC_SCK", "2": "MIC_SCK_J"}, (38.4, 16.4, 0), "R33", "audio")
part("R21", "Device:R", "33", R0603, {"1": "MIC_WS", "2": "MIC_WS_J"}, (38.4, 18.2, 0), "R33", "audio")

# ---------------------------------------------------------------- NeoPixel, I2C, breakout
part("U4", "74xGxx:74AHCT1G125", "74AHCT1G125", "Package_TO_SOT_SMD:SOT-23-5",
     {"1": "GND", "2": "NEO_DIN_3V3", "3": "GND", "4": "NEO_DOUT_5V", "5": "+5V"}, (85.0, 47.0, 0), "BUF", "io")
part("C10", "Device:C", "100nF", C0603, {"1": "+5V", "2": "GND"}, (85.0, 43.6, 0), "C100n", "io")
part("R9", "Device:R", "330", R0603, {"1": "NEO_DOUT_5V", "2": "NEO_DIN"}, (90.2, 47.5, 0), "R330", "io")
NEO_Y = 46.5
part("J5", "Connector_Generic:Conn_01x03", "NEOPIXEL", HDR % 3, {"1": "+5V", "2": "NEO_DIN", "3": "GND"},
     (97.2, NEO_Y, 0), "H3", "io")
part("C11", "Device:C", "22uF", C0805, {"1": "+5V", "2": "GND"}, (90.6, 51.6, 0), "C22u", "io")
# big-ring power: J9 feeds the ring straight from the protected main input, C12 buffers it
part("J9", "Connector:Screw_Terminal_01x02", "RING PWR", FP_KF301,
     {"1": "+5V_SERVO", "2": "GND"}, (94.88, 61.5, 90), "TERM", "io")
part("C12", "Device:C_Polarized", "1000uF 10V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
     {"1": "+5V_SERVO", "2": "GND"}, (84.8, 59.5, 90), "C1000u", "io")
part("J4", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "QWIIC VL53L1X",
     "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
     {"1": "GND", "2": "+3V3", "3": "I2C_SDA", "4": "I2C_SCL", "MP": "GND"}, (96.5, 14.0, 90), "SH4", "io")
part("R10", "Device:R", "4.7k", R0603, {"1": "+3V3", "2": "I2C_SDA"}, (89.0, 12.5, 0), "R4k7", "io")
part("R11", "Device:R", "4.7k", R0603, {"1": "+3V3", "2": "I2C_SCL"}, (89.0, 15.5, 0), "R4k7", "io")
# ESD clamp on the Qwiic lines (cable to the lamp head)
part("U7", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
     {"1": "I2C_SDA", "6": "I2C_SDA", "3": "I2C_SCL", "4": "I2C_SCL", "2": "GND", "5": "+3V3"},
     (91.5, 19.5, 0), "ESD", "io")
BREAKOUT_Y = 20.0
part("J7", "Connector_Generic:Conn_01x10", "BREAKOUT", HDR % 10,
     {"1": "+3V3", "2": "GND", "3": "U0TXD", "4": "U0RXD", "5": "GPIO1", "6": "GPIO2",
      "7": "GPIO38", "8": "GPIO39", "9": "GPIO40", "10": "GPIO21"}, (97.2, BREAKOUT_Y, 0), "H10", "io")

# ---------------------------------------------------------------- servos
SERVO_X0 = 63.5
SERVO_DX = 5.08
# U6 74AHCT541 (5 V supply, TTL inputs) buffers the 3.3 V LEDC outputs. Channels are assigned in
# reverse (SERVO1 -> A5/Y5 ... SERVO6 -> A0/Y0) so the outputs line up with J10..J15 without crossings.
BUF_PINS = {"1": "GND", "19": "GND", "10": "GND", "20": "+5V",     # OE1/OE2 tied low = always enabled
            "8": "GND", "9": "GND",                                 # unused inputs A6, A7
            "11": None, "12": None}                                 # unused outputs Y7, Y6
for i in range(6):
    n = i + 1
    ch = 6 - n                                    # buffer channel A(ch) -> Y(ch)
    BUF_PINS[str(2 + ch)] = "SERVO%d_PWM" % n
    BUF_PINS[str(18 - ch)] = "SERVO%d_BUF" % n
part("U6", "74xx:74AHCT541", "74AHCT541", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", BUF_PINS,
     (73.0, 55.5, 270), "BUF8", "servo")
part("C13", "Device:C", "100nF", C0603, {"1": "+5V", "2": "GND"}, (78.2, 57.6, 90), "C100n", "servo")
for i in range(6):
    x = SERVO_X0 + i * SERVO_DX
    n = i + 1
    # 100k pull-downs keep the servo lines low while the ESP32 is in reset or boot (pins float)
    part("R%d" % (22 + i), "Device:R", "100k", R0603, {"1": "SERVO%d_PWM" % n, "2": "GND"},
         (68.2 + i * 2.3, 49.8, 90), "R100k", "servo")
    part("R%d" % (12 + i), "Device:R", "220", R0603, {"1": "SERVO%d_BUF" % n, "2": "SERVO%d_SIG" % n},
         (x - 0.6, 64.0, 90), "R220", "servo")
    part("J%d" % (10 + i), "Connector_Generic:Conn_01x03", "SERVO%d" % n, HDR % 3,
         {"1": "GND", "2": "+5V_SERVO", "3": "SERVO%d_SIG" % n}, (x, 73.08, 180), "H3", "servo")

# ---------------------------------------------------------------- mechanical
for i, (x, y) in enumerate([(4.0, 4.0), (96.0, 4.0), (4.0, 76.0), (96.0, 76.0)]):
    part("H%d" % (i + 1), "Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", {},
         (x, y, 0), None, "mech", bom=False)

# Power nets get PWR_FLAGs in the schematic (nets fed only through passives/connectors).
PWR_FLAG_NETS = ["GND", "+5V", "+5V_SERVO", "VIN_RAW", "VIN_FUSED", "VBUS"]

# Net classes (track width mm). Nets not listed use Default (0.25 mm).
# Clearances respect PCBWay's 2 oz outer-layer limit (8 mil = 0.203 mm space).
NETCLASS = {
    "Power": dict(width=0.8, clearance=0.22, via=(0.8, 0.4), nets=["+5V"]),
    "Rail": dict(width=0.5, clearance=0.22, via=(0.8, 0.4), nets=["+3V3", "VBUS", "GND"]),
    "HighCurrent": dict(width=2.0, clearance=0.3, via=(1.0, 0.5), nets=["+5V_SERVO", "VIN_RAW", "VIN_FUSED"]),
}
DEFAULT_CLEARANCE = 0.22

# Schematic blocks: (key, title, column). Blocks are stacked top to bottom inside each column.
BLOCKS = [
    ("power", "Power input: terminal, ATO fuse, reverse-polarity P-FET, TVS, servo rail, input sense", 0),
    ("usb", "USB-C (native USB on GPIO19/20), ESD, VBUS OR-ing diode", 0),
    ("3v3", "3.3 V LDO and power LED", 0),
    ("mcu", "ESP32-S3-WROOM-1-N16R8, EN and BOOT", 1),
    ("audio", "Audio: MAX98357A amp + speaker (screw terminal / JST PH), INMP441 mic header", 1),
    ("io", "NeoPixel level shifter and ring power, Qwiic I2C (VL53L1X 0x29) with ESD, breakout", 2),
    ("servo", "Servo outputs: 74AHCT541 5 V buffer, 220R series, headers GND-5V-SIG", 2),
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
