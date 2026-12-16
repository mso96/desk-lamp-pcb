"""Generate kicad/desk-lamp-pcb.kicad_pcb from design.py.

Footprints are copied from the KiCad stock libraries (plus kicad/lib/lamp.pretty), pads get the
nets from design.py, and the board gets its outline, copper zones, a few hand-placed tracks in the
high-current area, and silkscreen labels. Routed tracks/vias from Freerouting (SES) are merged in
when routes are given.
"""
import copy
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
from kicadlib import footprint, uid, ROOT
from sexp import dump, find, find_all, Sym

S = Sym
OX, OY = 50.0, 40.0          # board origin on the KiCad page
OUT = os.path.join(ROOT, "kicad", D.PROJECT + ".kicad_pcb")
SCH_FILE = D.PROJECT + ".kicad_sch"

# Footprints whose pads connect solidly (no thermal spokes) to zones: high-current parts.
SOLID_ZONE = {"J1", "F1", "C1", "Q1", "D1", "D3", "J9", "C12", "TP1"} | {"J%d" % (10 + i) for i in range(6)}
# Footprints whose pads do not connect to zones at all. J2: the narrow GND pads between signal pads
# can neither get two thermal spokes nor a solid connection without sub-0.2 mm copper necks, so they
# are tied to the shell pads with routed tracks instead.
NO_ZONE = {"J2"}

# ----------------------------------------------------------------------------- copper areas
# Polygons in board coordinates. These are also exported to Freerouting as keepouts so that
# the autorouter leaves the high-current copper alone.
ZONE_VIN_RAW = [(9.4, 66.0), (28.6, 66.0), (28.6, 77.8), (17.2, 77.8), (17.2, 71.9), (9.4, 71.9)]
ZONE_VIN_FUSED = [(29.6, 69.4), (46.0, 69.4), (46.0, 77.8), (29.6, 77.8)]
# Servo rail: Q1 -> neck -> D1/D3/R18 area, servo header strip along the bottom edge, and a branch up
# the right edge to the ring power terminal J9 and its bulk cap C12.
ZONE_5V_SERVO = [(46.2, 79.2), (46.2, 72.0), (48.5, 72.0), (48.5, 65.5), (53.0, 65.5), (53.0, 58.4),
                 (57.8, 58.4), (57.8, 56.9), (59.4, 56.9), (59.4, 58.4),
                 (61.5, 58.4), (61.5, 69.3), (90.6, 69.3), (90.6, 62.4), (83.6, 62.4), (83.6, 58.2),
                 (97.9, 58.2), (97.9, 70.5), (91.8, 70.5), (91.8, 79.2)]
# Bottom layer region kept as solid GND (servo and power return path).
KEEP_B_GND = [(8.0, 65.2), (92.5, 65.2), (92.5, 79.4), (8.0, 79.4)]

TOP_ZONES = [("VIN_RAW", ZONE_VIN_RAW), ("VIN_FUSED", ZONE_VIN_FUSED), ("+5V_SERVO", ZONE_5V_SERVO)]


def board_poly(inset=0.0):
    """Rounded-rectangle outline as a polygon (board coords)."""
    w, h, r = D.BOARD_W, D.BOARD_H, D.CORNER_R
    pts = []
    for cx, cy, a0 in ((w - r, r, -90), (w - r, h - r, 0), (r, h - r, 90), (r, r, 180)):
        for k in range(0, 91, 15):
            a = math.radians(a0 + k)
            pts.append((cx + (r - inset) * math.cos(a), cy + (r - inset) * math.sin(a)))
    return pts


# ----------------------------------------------------------------------------- manual copper
def _pad_abs(ref, padnum):
    for pd in pads_abs():
        if pd["ref"] == ref and pd["num"] == padnum:
            return pd["x"], pd["y"]
    raise KeyError((ref, padnum))


def manual_copper():
    """Hand-placed tracks and vias: (x1,y1,x2,y2,width,layer,net) and (x,y,size,drill,net)."""
    tr, vi = [], []

    def path(pts, w, net, layer="F.Cu"):
        for a, b in zip(pts, pts[1:]):
            tr.append((a[0], a[1], b[0], b[1], w, layer, net))

    # Q1 gate to R1, R1 to a GND via
    g = _pad_abs("Q1", "4")
    r1a = _pad_abs("R1", "1")
    r1b = _pad_abs("R1", "2")
    path([g, (g[0], 69.2), (r1a[0], 68.65), r1a], 0.3, "Q1_GATE")
    path([r1b, (r1b[0], 65.0)], 0.4, "GND")
    vi.append((r1b[0], 65.0, 0.8, 0.4, "GND"))
    # servo power LED: R2 -> LED2 -> GND via
    r2b = _pad_abs("R2", "2")
    la = _pad_abs("LED2", "2")
    lk = _pad_abs("LED2", "1")
    path([r2b, la], 0.3, "LED2_A")
    path([lk, (lk[0] + 1.4, lk[1])], 0.4, "GND")
    vi.append((lk[0] + 1.4, lk[1], 0.8, 0.4, "GND"))
    # MAX98357A: GND pins into the exposed pad + via, VDD pins joined with a short stub
    ux, uy = 18.0, 40.0
    for local, inner in (((-1.4375, 0.25), (-0.4, 0.25)), ((1.4375, -0.25), (0.4, -0.25)),
                         ((-0.25, -1.4375), (-0.25, -0.4))):
        path([(ux + local[0], uy + local[1]), (ux + inner[0], uy + inner[1])], 0.25, "GND")
    vi.append((ux, uy, 0.7, 0.3, "GND"))
    path([(ux + 0.25, uy + 1.4375), (ux + 0.75, uy + 1.4375), (ux + 0.75, uy + 2.8)], 0.25, "+5V")
    # D3 TVS anode: short wide strap to two GND vias (the anode pad sits inside the servo-rail zone)
    a = _pad_abs("D3", "2")
    vy = a[1] + 2.15
    path([a, (a[0], vy)], 1.2, "GND")
    path([(a[0] - 0.7, vy), (a[0] + 0.7, vy)], 0.8, "GND")
    vi.append((a[0] - 0.7, vy, 0.8, 0.4, "GND"))
    vi.append((a[0] + 0.7, vy, 0.8, 0.4, "GND"))
    return tr, vi


# ----------------------------------------------------------------------------- footprints
_fp_cache = {}


def rot_xy(x, y, deg):
    a = math.radians(deg)
    return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))


_nc = None


def nc_nets():
    """KiCad gives every unconnected symbol pin its own net 'unconnected-(REF-PIN-PadN)'.
    The board must carry the same names for schematic parity."""
    global _nc
    if _nc is None:
        from kicadlib import flat_symbol, symbol_pins
        _nc = {}
        for p in D.PARTS:
            for pin in symbol_pins(flat_symbol(p["symbol"])):
                if not p["pins"].get(pin["num"]):
                    _nc[(p["ref"], pin["num"])] = "unconnected-(%s-%s-Pad%s)" % (p["ref"], pin["name"], pin["num"])
    return _nc


def pad_net(p, num):
    return p["pins"].get(num) or nc_nets().get((p["ref"], num))


def net_numbers():
    names = sorted(set(D.nets().keys()) | set(nc_nets().values()))
    return {n: i + 1 for i, n in enumerate(names)}


_pads = None


def pads_abs():
    """Absolute pad data for every copper pad: used by the DSN exporter and manual routing."""
    global _pads
    if _pads is not None:
        return _pads
    out = []
    for p in D.PARTS:
        fp = footprint(p["footprint"])
        for pad in find_all(fp, "pad"):
            layers = [str(x) for x in find(pad, "layers")[1:]]
            if not any(l.endswith(".Cu") for l in layers):
                continue
            at = find(pad, "at")
            lx, ly = float(at[1]), float(at[2])
            pa = float(at[3]) if len(at) > 3 else 0.0
            dx, dy = rot_xy(lx, ly, p["rot"])
            size = find(pad, "size")
            drill = find(pad, "drill")
            out.append(dict(ref=p["ref"], num=str(pad[1]), kind=str(pad[2]), shape=str(pad[3]),
                            x=p["x"] + dx, y=p["y"] + dy, angle=(pa + p["rot"]) % 360,
                            w=float(size[1]), h=float(size[2]), layers=layers,
                            drill=float(drill[-1]) if drill else 0.0,
                            net=p["pins"].get(str(pad[1])) if pad[1] != "" else None))
    _pads = out
    return out


def place_footprint(p, netnum):
    src = footprint(p["footprint"])
    rot = p["rot"]
    node = [S("footprint"), p["footprint"], [S("layer"), "F.Cu"], [S("uuid"), uid("fp", p["ref"])],
            [S("at"), p["x"] + OX, p["y"] + OY, rot] if rot else [S("at"), p["x"] + OX, p["y"] + OY]]
    counter = [0]

    def fix(n):
        if isinstance(n, list) and n:
            if n[0] == "uuid":
                counter[0] += 1
                n[1] = uid("fpitem", p["ref"], counter[0])
            for c in n:
                fix(c)

    for item in src[2:]:
        if isinstance(item, list) and item and item[0] in ("version", "generator", "generator_version", "layer"):
            continue
        item = copy.deepcopy(item)
        if isinstance(item, list) and item and item[0] == "property":
            if item[1] == "Reference":
                item[2] = p["ref"]
            elif item[1] == "Value":
                item[2] = p["value"]
        if isinstance(item, list) and item and item[0] in ("property", "fp_text", "pad"):
            at = find(item, "at")
            if at is not None and rot:
                ang = float(at[3]) if len(at) > 3 else 0.0
                at[3:] = [(ang + rot) % 360]
        if isinstance(item, list) and item and item[0] == "zone":
            # footprint-owned zones are stored in absolute board coordinates
            for poly in find_all(item, "polygon"):
                for xy in find_all(find(poly, "pts"), "xy"):
                    dx, dy = rot_xy(float(xy[1]), float(xy[2]), rot)
                    xy[1], xy[2] = p["x"] + OX + dx, p["y"] + OY + dy
        if isinstance(item, list) and item and item[0] == "pad" and item[1] != "":
            net = pad_net(p, str(item[1]))
            if net:
                item.append([S("net"), netnum[net], net])
        if isinstance(item, list) and item and item[0] == "property":
            src = p.get("src") or {}
            if item[1] == "Datasheet":
                item[2] = "~"
            elif item[1] == "Description":
                item[2] = src.get("desc", "")
            elif item[1] == "Reference" and re.match(
                    r"^(R\d+|C\d+|LED\d+|H\d+|TP\d+|J1|J3|J5|J6|J7|J8|J9|U1|U4|U7|D3)$", p["ref"]):
                # small passives: refdes stays on the fab layer only, silkscreen is too tight
                ly = find(item, "layer")
                ly[1] = "F.Fab"
        fix(item)
        node.append(item)
    src = p.get("src") or {}
    have = {str(x[1]) for x in find_all(node, "property")}
    extra = [("Manufacturer", src.get("mfr")), ("MPN", src.get("mpn")), ("LCSC", src.get("lcsc"))]
    if "Description" not in have:
        extra.append(("Description", src.get("desc", "")))
    if "Datasheet" not in have:
        extra.append(("Datasheet", "~"))
    for key, val in extra:
        if val is not None:
            node.append([S("property"), key, val, [S("at"), 0, 0, 0], [S("unlocked"), S("yes")],
                         [S("layer"), "F.Fab"], [S("hide"), S("yes")],
                         [S("uuid"), uid("fpprop", p["ref"], key)],
                         [S("effects"), [S("font"), [S("size"), 1, 1], [S("thickness"), 0.15]]]])
    # link to schematic symbol
    idx = 5
    node.insert(idx, [S("path"), "/" + uid("sym", p["ref"])])
    node.insert(idx + 1, [S("sheetname"), "/"])
    node.insert(idx + 2, [S("sheetfile"), SCH_FILE])
    if p["ref"] in SOLID_ZONE:
        node.insert(idx + 3, [S("zone_connect"), 2])
    elif p["ref"] in NO_ZONE:
        node.insert(idx + 3, [S("zone_connect"), 0])
    if not p["bom"]:
        attr = find(node, "attr")
        if attr is not None and S("exclude_from_bom") not in attr:
            attr.append(S("exclude_from_bom"))
    return node


# ----------------------------------------------------------------------------- board items
def stroke(w=0.1):
    return [S("stroke"), [S("width"), w], [S("type"), S("default")]]


def outline():
    w, h, r = D.BOARD_W, D.BOARD_H, D.CORNER_R
    items = []
    lines = [((r, 0), (w - r, 0)), ((w, r), (w, h - r)), ((w - r, h), (r, h)), ((0, h - r), (0, r))]
    for i, (a, b) in enumerate(lines):
        items.append([S("gr_line"), [S("start"), a[0] + OX, a[1] + OY], [S("end"), b[0] + OX, b[1] + OY],
                      stroke(0.1), [S("layer"), "Edge.Cuts"], [S("uuid"), uid("edge", i)]])
    k = math.sqrt(0.5)
    arcs = [((w - r, 0), (w - r + r * k, r - r * k), (w, r)),
            ((w, h - r), (w - r + r * k, h - r + r * k), (w - r, h)),
            ((r, h), (r - r * k, h - r + r * k), (0, h - r)),
            ((0, r), (r - r * k, r - r * k), (r, 0))]
    for i, (a, m, b) in enumerate(arcs):
        items.append([S("gr_arc"), [S("start"), a[0] + OX, a[1] + OY], [S("mid"), m[0] + OX, m[1] + OY],
                      [S("end"), b[0] + OX, b[1] + OY], stroke(0.1), [S("layer"), "Edge.Cuts"],
                      [S("uuid"), uid("edgearc", i)]])
    return items


def zone(net, netnum, layer, pts, name, priority, solid, clearance):
    z = [S("zone"), [S("net"), netnum[net]], [S("net_name"), net], [S("layer"), layer],
         [S("uuid"), uid("zone", name)], [S("name"), name], [S("hatch"), S("edge"), 0.5]]
    if priority:
        z.append([S("priority"), priority])
    z.append([S("connect_pads")] + ([S("yes")] if solid else []) + [[S("clearance"), clearance]])
    z += [[S("min_thickness"), 0.25], [S("filled_areas_thickness"), S("no")],
          [S("fill"), S("yes"), [S("thermal_gap"), 0.4], [S("thermal_bridge_width"), 0.5],
           [S("island_removal_mode"), 0]],
          [S("polygon"), [S("pts")] + [[S("xy"), x + OX, y + OY] for x, y in pts]]]
    return z


def silk_text(text, x, y, size=1.0, rot=0, just=None, key=None):
    eff = [S("effects"), [S("font"), [S("size"), size, size], [S("thickness"), 0.15 * size / 1.0]]]
    if just:
        eff.append([S("justify"), S(just)])
    return [S("gr_text"), text, [S("at"), x + OX, y + OY, rot], [S("layer"), "F.SilkS"],
            [S("uuid"), uid("silk", key or text, x, y)], eff]


def silk_items():
    t = []
    t.append(silk_text("5V 10A IN", 13.0, 64.6, 1.0, key="vin"))
    t.append(silk_text("+", 6.6, 69.0, 1.5, key="vin+"))
    t.append(silk_text("-", 6.6, 74.0, 1.5, key="vin-"))
    t.append(silk_text("FUSE 10A ATO", 29.4, 78.5, 0.8, key="fuse"))
    for i in range(6):
        x = D.SERVO_X0 + i * D.SERVO_DX
        # left of each series resistor; S1 goes right of R12 because D3 sits on its left
        t.append(silk_text("S%d" % (i + 1), x + 0.75 if i == 0 else x - 1.95, 64.0, 0.8, rot=90,
                           key="servo%d" % i))
    t.append(silk_text("SIG", 92.4, 68.0, 0.8, just="left", key="sig"))
    t.append(silk_text("5V", 92.4, 70.54, 0.8, just="left", key="5v"))
    t.append(silk_text("GND", 92.4, 73.08, 0.8, just="left", key="gnd"))
    t.append(silk_text("USB", 8.0, 13.2, 1.0, key="usb"))
    # speaker: J8 screw terminal and J3 JST PH in parallel
    t.append(silk_text("+", 11.5, 31.5, 1.2, key="spk+"))
    t.append(silk_text("-", 11.5, 36.5, 1.2, key="spk-"))
    t.append(silk_text("SPK", 11.5, 34.0, 0.8, rot=90, key="spk"))
    t.append(silk_text("SPK", 7.6, 43.0, 0.8, rot=90, key="spkph"))
    for i, name in enumerate(["3V3", "GND", "SCK", "WS", "SD", "L/R"]):
        t.append(silk_text(name, 4.6, 48.5 + i * 2.54, 0.8, just="left", key="mic" + name))
    t.append(silk_text("MIC", 8.4, 47.4, 1.0, key="mic"))
    for i, name in enumerate(["5V", "DIN", "GND"]):
        t.append(silk_text(name, 95.6, D.NEO_Y + i * 2.54, 0.8, just="right", key="neo" + name))
    t.append(silk_text("NEOPIXEL", 95.6, D.NEO_Y - 1.9, 0.8, just="right", key="neo"))
    # ring power terminal J9 (fed from the protected main input)
    t.append(silk_text("+ RING 5V", 94.9, 65.4, 0.8, key="ring+"))
    t.append(silk_text("QWIIC", 92.0, 9.6, 0.8, key="qwiic"))
    for i, name in enumerate(["3V3", "GND", "TX", "RX", "IO1", "IO2", "IO38", "IO39", "IO40", "IO21"]):
        t.append(silk_text(name, 95.6, D.BREAKOUT_Y + i * 2.54, 0.8, just="right", key="bo" + name))
    t.append(silk_text("EN", 31.0, 16.0, 0.8, key="en"))
    t.append(silk_text("BOOT", 67.0, 34.0, 0.8, key="boot"))
    # test points
    t.append(silk_text("VSERVO", 75.0, 77.4, 0.8, just="left", key="tp1"))
    for key, x, name in (("tp2", 37.0, "5V"), ("tp3", 40.5, "3V3"), ("tp4", 44.0, "GND")):
        t.append(silk_text(name, x, 39.9, 0.8, key=key))
    t.append(silk_text("desk-lamp-pcb rev %s" % D.REV, 40.0, 50.0, 1.2, key="title"))
    t.append(silk_text("CERN-OHL-P-2.0", 40.0, 52.2, 0.8, key="lic"))
    return t


def header():
    layers = [S("layers"),
              [0, "F.Cu", S("signal")], [2, "B.Cu", S("signal")],
              [9, "F.Adhes", S("user"), "F.Adhesive"], [11, "B.Adhes", S("user"), "B.Adhesive"],
              [13, "F.Paste", S("user")], [15, "B.Paste", S("user")],
              [5, "F.SilkS", S("user"), "F.Silkscreen"], [7, "B.SilkS", S("user"), "B.Silkscreen"],
              [1, "F.Mask", S("user")], [3, "B.Mask", S("user")],
              [17, "Dwgs.User", S("user"), "User.Drawings"], [19, "Cmts.User", S("user"), "User.Comments"],
              [21, "Eco1.User", S("user"), "User.Eco1"], [23, "Eco2.User", S("user"), "User.Eco2"],
              [25, "Edge.Cuts", S("user")], [27, "Margin", S("user")],
              [31, "F.CrtYd", S("user"), "F.Courtyard"], [29, "B.CrtYd", S("user"), "B.Courtyard"],
              [35, "F.Fab", S("user")], [33, "B.Fab", S("user")]]
    stack = [S("stackup"),
             [S("layer"), "F.SilkS", [S("type"), "Top Silk Screen"], [S("color"), "White"]],
             [S("layer"), "F.Paste", [S("type"), "Top Solder Paste"]],
             [S("layer"), "F.Mask", [S("type"), "Top Solder Mask"], [S("color"), "Green"], [S("thickness"), 0.01]],
             [S("layer"), "F.Cu", [S("type"), "copper"], [S("thickness"), D.COPPER_MM]],
             [S("layer"), "dielectric 1", [S("type"), "core"],
              [S("thickness"), round(1.6 - 2 * D.COPPER_MM - 2 * 0.01, 3)], [S("material"), "FR4"],
              [S("epsilon_r"), 4.5], [S("loss_tangent"), 0.02]],
             [S("layer"), "B.Cu", [S("type"), "copper"], [S("thickness"), D.COPPER_MM]],
             [S("layer"), "B.Mask", [S("type"), "Bottom Solder Mask"], [S("color"), "Green"], [S("thickness"), 0.01]],
             [S("layer"), "B.Paste", [S("type"), "Bottom Solder Paste"]],
             [S("layer"), "B.SilkS", [S("type"), "Bottom Silk Screen"], [S("color"), "White"]],
             [S("copper_finish"), "HAL lead-free"], [S("dielectric_constraints"), S("no")]]
    setup = [S("setup"), stack, [S("pad_to_mask_clearance"), 0],
             [S("allow_soldermask_bridges_in_footprints"), S("no")],
             [S("tenting"), S("front"), S("back")],
             [S("aux_axis_origin"), OX, OY + D.BOARD_H], [S("grid_origin"), OX, OY]]
    return [S("kicad_pcb"), [S("version"), 20241229], [S("generator"), "pcbnew"],
            [S("generator_version"), "9.0"],
            [S("general"), [S("thickness"), 1.6], [S("legacy_teardrops"), S("no")]],
            [S("paper"), "A4"],
            [S("title_block"), [S("title"), "Desk lamp controller"], [S("date"), "2026-12-15"],
             [S("rev"), D.REV], [S("comment"), 1, "CERN-OHL-P-2.0"]],
            layers, setup]


def _seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def _inside(poly, x, y):
    c = False
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def courtyards():
    out = []
    for p in D.PARTS:
        fp = footprint(p["footprint"])
        xs, ys = [], []
        for g in fp:
            if isinstance(g, list) and g and g[0] in ("fp_line", "fp_rect") and find(g, "layer")[1] == "F.CrtYd":
                for k in ("start", "end"):
                    e = find(g, k)
                    xs.append(float(e[1])); ys.append(float(e[2]))
        if not xs:
            continue
        corners = [rot_xy(x, y, p["rot"]) for x in (min(xs), max(xs)) for y in (min(ys), max(ys))]
        cx = [p["x"] + c[0] for c in corners]
        cy = [p["y"] + c[1] for c in corners]
        out.append((min(cx), min(cy), max(cx), max(cy)))
    return out


def stitch_vias(tracks, vias, pitch=5.0, size=0.8, drill=0.4):
    """GND vias on a grid wherever nothing else is near, tying top and bottom GND pours together."""
    r = size / 2
    gap = 0.35
    pads = pads_abs()
    crt = courtyards()
    keep = [poly for _, poly in TOP_ZONES] + [[(25.0, -1.0), (75.0, -1.0), (75.0, 7.5), (25.0, 7.5)]]
    out = []
    y = 2.5
    while y < D.BOARD_H - 2.0:
        x = 2.5
        while x < D.BOARD_W - 2.0:
            ok = 2.0 <= x <= D.BOARD_W - 2.0 and 2.0 <= y <= D.BOARD_H - 2.0
            ok = ok and not any(_inside(k, x, y) for k in keep)
            ok = ok and not any(a - 0.3 <= x <= c + 0.3 and b - 0.3 <= y <= d + 0.3 for a, b, c, d in crt)
            ok = ok and all(math.hypot(x - hx, y - hy) > 4.5 for hx, hy in
                            [(p["x"], p["y"]) for p in D.PARTS if p["ref"].startswith("H")])
            if ok:
                for (x1, y1, x2, y2, w, layer, net) in tracks:
                    if _seg_dist(x, y, x1, y1, x2, y2) < w / 2 + r + gap:
                        ok = False
                        break
            if ok:
                for (vx, vy, vs, vd, net) in vias + out:
                    if math.hypot(x - vx, y - vy) < vs / 2 + r + gap:
                        ok = False
                        break
            if ok:
                for pd in pads:
                    if math.hypot(x - pd["x"], y - pd["y"]) < math.hypot(pd["w"], pd["h"]) / 2 + r + gap:
                        ok = False
                        break
            if ok:
                out.append((x, y, size, drill, "GND"))
            x += pitch
        y += pitch
    return out


def build(routes=None, out=OUT):
    netnum = net_numbers()
    pcb = header()
    pcb.append([S("net"), 0, ""])
    for n, i in sorted(netnum.items(), key=lambda kv: kv[1]):
        pcb.append([S("net"), i, n])
    skip = set(filter(None, os.environ.get("LAMP_SKIP_FP", "").split(",")))   # debug: leave footprints out
    for p in D.PARTS:
        if p["ref"] not in skip:
            pcb.append(place_footprint(p, netnum))
    pcb += outline()
    pcb += silk_items()
    tr, vi = manual_copper()
    if routes:
        tr = tr + routes[0]
        vi = vi + routes[1]
        st = stitch_vias(tr, vi)
        print("stitching vias:", len(st))
        vi = vi + st
    for i, (x1, y1, x2, y2, w, layer, net) in enumerate(tr):
        pcb.append([S("segment"), [S("start"), x1 + OX, y1 + OY], [S("end"), x2 + OX, y2 + OY],
                    [S("width"), w], [S("layer"), layer], [S("net"), netnum[net]],
                    [S("uuid"), uid("seg", i, x1, y1, x2, y2, layer)]])
    for i, (x, y, size, drill, net) in enumerate(vi):
        pcb.append([S("via"), [S("at"), x + OX, y + OY], [S("size"), size], [S("drill"), drill],
                    [S("layers"), "F.Cu", "B.Cu"], [S("net"), netnum[net]], [S("uuid"), uid("via", i, x, y)]])
    full = board_poly(0.0)
    pcb.append(zone("GND", netnum, "B.Cu", full, "GND_bottom", 0, False, 0.25))
    pcb.append(zone("GND", netnum, "F.Cu", full, "GND_top", 0, False, 0.25))
    for net, pts in TOP_ZONES:
        pcb.append(zone(net, netnum, "F.Cu", pts, net.strip("+") + "_top", 2, True, 0.3))
    pcb.append([S("embedded_fonts"), S("no")])
    with open(out, "w", encoding="utf-8") as f:
        f.write(dump(pcb) + "\n")
    print("wrote", out, "tracks", len(tr), "vias", len(vi))


if __name__ == "__main__":
    build()
