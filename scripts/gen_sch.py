"""Generate kicad/desk-lamp-pcb.kicad_sch from design.py.

Every connected pin gets a short wire stub and a global label carrying the net name; unconnected
pins get a no-connect flag. Symbols are flow-placed per functional block.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
from kicadlib import flat_symbol, symbol_pins, uid, ROOT
from sexp import dump, Sym, fmt

S = Sym
GRID = 2.54
STUB = 2.54
OUT = os.path.join(ROOT, "kicad", D.PROJECT + ".kicad_sch")
ROOT_UUID = uid("root-sheet")


def snap(v, g=1.27):
    return round(v / g) * g


def font(size=1.27, **kw):
    f = [S("font"), [S("size"), size, size]]
    if kw.get("bold"):
        f.append([S("bold"), S("yes")])
    return f


def effects(justify=None, hide=False, size=1.27, bold=False):
    e = [S("effects"), font(size, bold=bold)]
    if justify:
        e.append([S("justify")] + [S(j) for j in justify.split()])
    if hide:
        e.append([S("hide"), S("yes")])
    return e


def outward(angle):
    a = math.radians(angle)
    return (-round(math.cos(a)), round(math.sin(a)))


def label_angle(d):
    return {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[d]


def label_len(name):
    return 1.0 * len(name) + 3.0


class Placed:
    def __init__(self, p, flat, pins):
        self.p = p
        self.flat = flat
        self.pins = pins
        # group pins by position
        groups = {}
        for pin in pins:
            groups.setdefault((pin["x"], pin["y"]), []).append(pin)
        self.groups = []
        for (x, y), plist in groups.items():
            nets = {self.p["pins"].get(pp["num"]) for pp in plist}
            nets.discard(None)
            if len(nets) > 1:
                raise ValueError("%s stacked pins with different nets %s" % (p["ref"], nets))
            net = nets.pop() if nets else None
            nc_type = all(pp["type"] == "no_connect" for pp in plist)
            self.groups.append(dict(x=x, y=y, angle=plist[0]["angle"], net=net, nc_type=nc_type,
                                    nums=[pp["num"] for pp in plist]))
        # extents in sheet-relative coords (y down)
        xs, ys = [-2.54, 2.54], [-2.54, 2.54]
        for g in self.groups:
            sx, sy = g["x"], -g["y"]
            xs.append(sx); ys.append(sy)
            if g["net"]:
                dx, dy = outward(g["angle"])
                ln = STUB + label_len(g["net"])
                xs.append(sx + dx * ln); ys.append(sy + dy * ln)
        has_lr = any(outward(g["angle"])[0] != 0 for g in self.groups)
        xs.append(max(xs) + (12 if not has_lr else 4))
        self.bbox = (min(xs), min(ys) - 3.0, max(xs), max(ys) + 3.0)


def build():
    lib_syms = {}
    placed = []
    for p in D.PARTS:
        if p["symbol"] not in lib_syms:
            lib_syms[p["symbol"]] = flat_symbol(p["symbol"])
        flat = lib_syms[p["symbol"]]
        pins = symbol_pins(flat)
        known = {pp["num"] for pp in pins}
        for num in p["pins"]:
            if num not in known:
                raise ValueError("%s has no pin %s" % (p["ref"], num))
        placed.append(Placed(p, flat, pins))

    # PWR_FLAG pseudo-parts
    flag_flat = flat_symbol("power:PWR_FLAG")
    lib_syms["power:PWR_FLAG"] = flag_flat
    flags = []
    for i, net in enumerate(D.PWR_FLAG_NETS):
        fp = dict(ref="#FLG%02d" % (i + 1), symbol="power:PWR_FLAG", value="PWR_FLAG", footprint="",
                  pins={"1": net}, block="power", bom=False, src=None, dnp=False)
        flags.append(Placed(fp, flag_flat, symbol_pins(flag_flat)))

    items = []
    # block flow placement, blocks stacked per column
    col_y = [25.0 for _ in D.SCH_COLUMNS]
    max_y = 0.0
    for key, title, col in D.BLOCKS:
        bx, width = D.SCH_COLUMNS[col]
        by = col_y[col]
        members = [pl for pl in placed if pl.p["block"] == key]
        if key == "power":
            members += flags
        items.append([S("text"), title, [S("exclude_from_sim"), S("no")], [S("at"), bx, by, 0],
                      effects("left bottom", size=2.0, bold=True), [S("uuid"), uid("blocktitle", key)]])
        cx, cy, rowh = bx, by + 5.0, 0.0
        for pl in members:
            x0, y0, x1, y1 = pl.bbox
            w, h = x1 - x0, y1 - y0
            if cx + w > bx + width and cx > bx:
                cx, cy, rowh = bx, cy + rowh + 4.0, 0.0
            pl.X = snap(cx - x0, GRID)
            pl.Y = snap(cy - y0, GRID)
            cx += w + 5.0
            rowh = max(rowh, h)
        col_y[col] = cy + rowh + 18.0
        max_y = max(max_y, col_y[col])
    notes_y = max_y

    def sym_instance(pl):
        p = pl.p
        X, Y = pl.X, pl.Y
        x0, y0, x1, y1 = pl.bbox
        is_flag = p["ref"].startswith("#")
        top = Y + min(-g["y"] for g in pl.groups) if pl.groups else Y - 2.54
        bot = Y + max(-g["y"] for g in pl.groups) if pl.groups else Y + 2.54
        has_lr = any(outward(g["angle"])[0] != 0 for g in pl.groups)
        horiz2 = len(pl.groups) == 2 and all(outward(g["angle"])[1] == 0 for g in pl.groups)
        if is_flag:
            rpos, vpos = (X, Y - 5.0), (X, Y - 3.5)
            just = None
        elif horiz2:
            rpos, vpos = (X, Y - 3.81), (X, Y + 3.81)
            just = None
        elif not has_lr:
            rpos, vpos = (X + 2.54, Y - 1.27), (X + 2.54, Y + 1.27)
            just = "left"
        else:
            rpos, vpos = (X + 3.81, top - 1.27), (X + 3.81, bot + 1.27)
            just = "left"
        src = p.get("src") or {}
        props = [
            ("Reference", p["ref"], rpos, False),
            ("Value", p["value"], vpos, is_flag),
            ("Footprint", p["footprint"], (X, Y), True),
            ("Datasheet", "~", (X, Y), True),
            ("Description", src.get("desc", ""), (X, Y), True),
        ]
        if src:
            props += [("Manufacturer", src["mfr"], (X, Y), True), ("MPN", src["mpn"], (X, Y), True),
                      ("LCSC", src["lcsc"], (X, Y), True)]
        node = [S("symbol"), [S("lib_id"), p["symbol"]], [S("at"), X, Y, 0], [S("unit"), 1],
                [S("exclude_from_sim"), S("yes" if is_flag else "no")],
                [S("in_bom"), S("yes" if p["bom"] else "no")],
                [S("on_board"), S("no" if is_flag else "yes")],
                [S("dnp"), S("yes" if p.get("dnp") else "no")],
                [S("uuid"), uid("sym", p["ref"])]]
        for name, val, (px, py), hide in props:
            if not hide and name in ("Reference", "Value"):
                node.append([S("property"), name, val, [S("at"), px, py, 0], effects(just)])
            else:
                node.append([S("property"), name, val, [S("at"), px, py, 0], effects(None, hide=hide)])
        for pin in pl.pins:
            node.append([S("pin"), pin["num"], [S("uuid"), uid("pin", p["ref"], pin["num"])]])
        node.append([S("instances"), [S("project"), D.PROJECT,
                                      [S("path"), "/" + ROOT_UUID, [S("reference"), p["ref"]], [S("unit"), 1]]]])
        return node

    for pl in placed + flags:
        items.append(sym_instance(pl))
        for g in pl.groups:
            px, py = pl.X + g["x"], pl.Y - g["y"]
            tag = (pl.p["ref"], g["nums"][0])
            if g["net"] is None:
                if not g["nc_type"]:
                    items.append([S("no_connect"), [S("at"), px, py], [S("uuid"), uid("nc", *tag)]])
                continue
            dx, dy = outward(g["angle"])
            ex, ey = px + dx * STUB, py + dy * STUB
            items.append([S("wire"), [S("pts"), [S("xy"), px, py], [S("xy"), ex, ey]],
                          [S("stroke"), [S("width"), 0], [S("type"), S("default")]],
                          [S("uuid"), uid("wire", *tag)]])
            ang = label_angle((dx, dy))
            just = "left" if ang in (0, 90) else "right"
            items.append([S("global_label"), g["net"], [S("shape"), S("passive")], [S("at"), ex, ey, ang],
                          [S("fields_autoplaced"), S("yes")], effects(just), [S("uuid"), uid("gl", *tag)],
                          [S("property"), "Intersheetrefs", "${INTERSHEET_REFS}", [S("at"), ex, ey, 0],
                           effects(just, hide=True)]])

    # notes block
    notes = (
        "Notes\n"
        "- ESP32-S3-WROOM-1-N16R8: GPIO26-37 reserved (flash/octal PSRAM), not used.\n"
        "- Strapping pins GPIO0 (BOOT button), GPIO3, GPIO45, GPIO46 carry no other function.\n"
        "- GPIO19/20 = native USB D-/D+. GPIO43/44 = UART0 TX/RX on breakout J7.\n"
        "- I2C bus (GPIO41 SDA, GPIO42 SCL, 4.7k pull-ups to 3V3): VL53L1X default address 0x29.\n"
        "- Servo PWM from LEDC on GPIO9-14 -> U6 74AHCT541 (5 V) -> 220R -> J10-J15; 100k pull-downs\n"
        "  hold the lines low during reset. Servo 5V comes only from J1.\n"
        "- USB VBUS and the servo rail feed the logic +5V rail through Schottky diodes D2 and D1.\n"
        "- D3 SMBJ5.0A clamps the protected rail after Q1; a supply above about 6.4 V is shorted\n"
        "  through D3 until F1 opens. A reversed supply is blocked by Q1 and does not reach D3.\n"
        "- GPIO8 (ADC1_CH7) reads +5V_SERVO x 47/147 (5.0 V -> 1.60 V, 5.5 V -> 1.76 V).\n"
        "- J9 feeds large NeoPixel rings from +5V_SERVO (not through D1). Use J9 or J5 pin 1, never both.\n"
        "- MAX98357A: GAIN_SLOT open = 9 dB. SD_MODE driven from GPIO7 via 1M: low = shutdown,\n"
        "  high = (L+R)/2 mono with the internal pull-down.")
    items.append([S("text"), notes, [S("exclude_from_sim"), S("no")], [S("at"), 15, snap(notes_y, GRID), 0],
                  effects("left top", size=1.5), [S("uuid"), uid("notes")]])
    paper = "A2" if notes_y + 40 < 400 else "A1"
    print("schematic content height %.0f mm -> paper %s" % (notes_y + 40, paper))

    sch = [S("kicad_sch"), [S("version"), 20250114], [S("generator"), "eeschema"],
           [S("generator_version"), "9.0"], [S("uuid"), ROOT_UUID], [S("paper"), paper],
           [S("title_block"), [S("title"), "Desk lamp controller (ESP32-S3, servos, audio)"],
            [S("date"), "2026-12-15"], [S("rev"), D.REV],
            [S("comment"), 1, "Hardware licence CERN-OHL-P-2.0"],
            [S("comment"), 2, "Generated by scripts/gen_sch.py from scripts/design.py"]],
           [S("lib_symbols")] + list(lib_syms.values())]
    sch += items
    sch.append([S("sheet_instances"), [S("path"), "/", [S("page"), "1"]]])
    sch.append([S("embedded_fonts"), S("no")])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(dump(sch) + "\n")
    print("wrote", OUT, "symbols:", len(placed), "flags:", len(flags))


if __name__ == "__main__":
    build()
