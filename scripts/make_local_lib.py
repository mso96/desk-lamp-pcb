"""Build the project-local footprint library kicad/lib/lamp.pretty.

All of these start from a KiCad 10 stock footprint and change only what is listed:

ESP32-S3-WROOM-1_Drill0.3
    Exposed-pad thermal vias 0.2 -> 0.3 mm drill, 0.7 mm pad (0.2 mm ring for the 2 oz via rule).
USB_C_Receptacle_HRO_TYPE-C-31-M-12_2oz
    Pad positions from the HRO drawing (VBUS/GND pads at +-2.40 / +-3.20 mm; KiCad uses +-2.45 /
    +-3.25). Signal pads 0.30 -> 0.27 mm and VBUS/GND pads 0.60 -> 0.55 mm wide so every pad gap is
    >= 0.23 mm (PCBWay 2 oz outer layer: 8 mil = 0.203 mm space). Shell pads 1.0 -> 1.25 mm wide
    (0.325 mm ring), rear shell slot 1.2 -> 1.4 mm long as on the HRO drawing. No silkscreen outline.
AON6411_DFN5x6_LCSC
    Land pattern of the LCSC/EasyEDA footprint for C81007 (pads 0.58 x 1.08 mm, rows 5.67 mm apart,
    drain pad 4.1 x 4.6 mm), on the outline of KiCad's AO_DFN-8. Pinout 1-3 S, 4 G, 5-8 + EP D
    (AON6411 datasheet rev 1.1).
TerminalBlock_KF301-5.0-2P
    Phoenix MKDS 1,5 5.0 mm footprint with the 1.4 mm drill of the Kefa KF301-5.0-2P land
    (LCSC C474881); the MKDS outline (10 x 9.8 mm) is larger than the KF301 body (about 10 x 7.7 mm).
JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical_2oz
    Pads 1.2 -> 1.4 mm wide (0.325 mm ring around the 0.75 mm hole, 0.6 mm gap).
"""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicadlib import FP_DIR, ROOT, uid
from sexp import parse, dump, find, find_all, Sym

S = Sym
OUT = os.path.join(ROOT, "kicad", "lib", "lamp.pretty")


def load(lib, name):
    return parse(open(os.path.join(FP_DIR, lib + ".pretty", name + ".kicad_mod"), encoding="utf-8").read())


def save(fp, name, note):
    fp[1] = name
    d = find(fp, "descr")
    d[1] = d[1] + " (" + note + ")"
    with open(os.path.join(OUT, name + ".kicad_mod"), "w", encoding="utf-8") as f:
        f.write(dump(fp) + "\n")


def esp32():
    fp = load("RF_Module", "ESP32-S3-WROOM-1")
    n = 0
    for pad in find_all(fp, "pad"):
        if pad[2] == "thru_hole":
            d = find(pad, "drill")
            if float(d[1]) < 0.3:
                d[1] = 0.3
                n += 1
            s = find(pad, "size")
            if float(s[1]) < 0.7:
                s[1] = s[2] = 0.7
    save(fp, "ESP32-S3-WROOM-1_Drill0.3", "EP vias 0.3 mm drill / 0.7 mm pad for desk-lamp-pcb")
    return n


def usbc():
    fp = load("Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-12")
    power_x = {"A1": -3.2, "B12": -3.2, "A12": 3.2, "B1": 3.2, "A4": -2.4, "B9": -2.4, "A9": 2.4, "B4": 2.4}
    for pad in find_all(fp, "pad"):
        num = str(pad[1])
        at, size = find(pad, "at"), find(pad, "size")
        if pad[2] == "smd":
            if num in power_x:
                at[1] = power_x[num]
                size[1] = 0.55
            else:
                size[1] = 0.27
        elif pad[2] == "thru_hole":
            drill = find(pad, "drill")
            size[1] = 1.25
            if abs(float(at[2]) - 1.05) < 0.01:          # rear shell tab
                drill[3] = 1.4
                size[2] = 2.05
            else:                                       # front shell tab
                size[2] = 2.35
    # silkscreen outline removed: it crosses the wider shell pads and runs off the board edge
    fp[:] = [it for it in fp if not (isinstance(it, list) and it and it[0] in ("fp_line", "fp_arc", "fp_poly")
                                     and str(find(it, "layer")[1]) == "F.SilkS")]
    save(fp, "USB_C_Receptacle_HRO_TYPE-C-31-M-12_2oz",
         "pads per HRO drawing, narrowed for 2 oz copper spacing, wider shell rings")


def _pad(num, x, y, w, h, layers, shape="rect"):
    return [S("pad"), num, S("smd"), S(shape), [S("at"), x, y], [S("size"), w, h],
            [S("layers")] + layers, [S("uuid"), uid("lamp-pfet-pad", num, x, y)]]


def pfet():
    fp = load("Package_DFN_QFN", "AO_DFN-8-1EP_5.55x5.2mm_P1.27mm_EP4.12x4.6mm")
    keep = []
    for item in fp:
        if isinstance(item, list) and item and item[0] == "pad":
            continue
        if isinstance(item, list) and item and item[0] in ("fp_line", "fp_rect", "fp_poly", "fp_circle"):
            layer = str(find(item, "layer")[1])
            if layer in ("F.CrtYd", "F.SilkS"):
                continue
        keep.append(item)
    fp[:] = keep
    cu = ["F.Cu", "F.Mask", "F.Paste"]
    for k in range(4):
        y = -1.905 + k * 1.27
        fp.append(_pad(str(k + 1), -2.835, y, 1.08, 0.58, cu))     # 1-3 source, 4 gate
        fp.append(_pad("5", 2.835, y, 1.08, 0.58, cu))             # drain leads
    fp.append(_pad("5", 0.695, 0.0, 4.1, 4.6, ["F.Cu", "F.Mask"]))  # drain pad, paste below
    for px in (-0.3, 1.69):
        for py in (-1.15, 1.15):
            fp.append([S("pad"), "", S("smd"), S("rect"), [S("at"), px, py], [S("size"), 1.6, 1.8],
                       [S("layers"), "F.Paste"], [S("uuid"), uid("lamp-pfet-paste", px, py)]])

    def line(x1, y1, x2, y2, layer, w):
        return [S("fp_line"), [S("start"), x1, y1], [S("end"), x2, y2],
                [S("stroke"), [S("width"), w], [S("type"), S("solid")]], [S("layer"), layer],
                [S("uuid"), uid("lamp-pfet-line", layer, x1, y1, x2, y2)]]

    fp.append([S("fp_rect"), [S("start"), -3.65, -2.9], [S("end"), 3.65, 2.9],
               [S("stroke"), [S("width"), 0.05], [S("type"), S("solid")]], [S("fill"), S("no")],
               [S("layer"), "F.CrtYd"], [S("uuid"), uid("lamp-pfet-crtyd")]])
    fp.append(line(-2.6, -2.75, 2.6, -2.75, "F.SilkS", 0.12))
    fp.append(line(-2.6, 2.75, 2.6, 2.75, "F.SilkS", 0.12))
    fp.append(line(-3.6, -2.75, -2.9, -2.75, "F.SilkS", 0.12))       # pin 1 mark
    save(fp, "AON6411_DFN5x6_LCSC", "land pattern from LCSC C81007 footprint for desk-lamp-pcb")


def kf301():
    fp = load("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal")
    for pad in find_all(fp, "pad"):
        find(pad, "drill")[1] = 1.4
    # drop the pin-1 arrow: it sits outside the body on the wire side and would cross the board edge
    # at J9; pin 1 keeps its rounded-square pad and the board has +/- labels at every terminal
    fp[:] = [it for it in fp if not (isinstance(it, list) and it and it[0] == "fp_poly"
                                     and str(find(it, "layer")[1]) == "F.SilkS")]
    save(fp, "TerminalBlock_KF301-5.0-2P", "1.4 mm drill per Kefa KF301-5.0-2P land, desk-lamp-pcb")


def ph2():
    fp = load("Connector_JST", "JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical")
    for pad in find_all(fp, "pad"):
        find(pad, "size")[1] = 1.4
    save(fp, "JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical_2oz", "pads 1.4 mm wide for a 0.325 mm ring")


def main():
    os.makedirs(OUT, exist_ok=True)
    n = esp32()
    usbc()
    pfet()
    kf301()
    ph2()
    print("lamp.pretty: ESP32 (%d vias changed), USB-C, AON6411, KF301, JST PH written" % n)


if __name__ == "__main__":
    main()
