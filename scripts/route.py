"""Specctra DSN export for Freerouting and SES import back into gen_pcb.

KiCad's own DSN exporter lives in the pcbnew GUI/Python API, which this build does not use, so the
board is described to Freerouting directly from design.py + the footprint pad data.
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
import gen_pcb as G
from kicadlib import footprint, ROOT
from sexp import parse, find, find_all, q

ROUTE_DIR = os.path.join(ROOT, "routing")
DSN = os.path.join(ROUTE_DIR, D.PROJECT + ".dsn")
SES = os.path.join(ROUTE_DIR, D.PROJECT + ".ses")

# Nets carried only by copper zones and hand-placed copper; Freerouting leaves them alone.
ZONE_ONLY = {"+5V_SERVO", "VIN_RAW", "VIN_FUSED"}
CLEARANCE = D.DEFAULT_CLEARANCE


def um(v):
    return int(round(v * 1000))


def pt(x, y):
    return "%d %d" % (um(x), -um(y))


def inside(poly, x, y):
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def antenna_keepout():
    """The module footprint's own keepout zone, in board coordinates."""
    u1 = next(p for p in D.PARTS if p["ref"] == "U1")
    fp = footprint(u1["footprint"])
    out = []
    for z in find_all(fp, "zone"):
        pts = find(find(z, "polygon"), "pts")
        poly = []
        for xy in find_all(pts, "xy"):
            dx, dy = G.rot_xy(float(xy[1]), float(xy[2]), u1["rot"])
            poly.append((u1["x"] + dx, max(-1.0, u1["y"] + dy)))
        out.append(poly)
    return out


def keepouts():
    top = [poly for _, poly in G.TOP_ZONES]
    bot = [G.KEEP_B_GND]
    ant = antenna_keepout()
    return top + ant, bot + ant


def padstack_for(pd):
    ang = round(pd["angle"]) % 180
    if ang not in (0, 90):
        raise ValueError("pad angle %s not supported (%s %s)" % (pd["angle"], pd["ref"], pd["num"]))
    w, h = (pd["w"], pd["h"]) if ang == 0 else (pd["h"], pd["w"])
    layers = ["F.Cu", "B.Cu"] if pd["kind"] == "thru_hole" else ["F.Cu"]
    shape = pd["shape"]
    if shape == "circle":
        name = "C%d_%s" % (um(w), "".join(l[0] for l in layers))
        shapes = ["(shape (circle %s %d 0 0))" % (l, um(w)) for l in layers]
    elif shape == "oval" and abs(w - h) > 1e-6:
        name = "O%dx%d_%s" % (um(w), um(h), "".join(l[0] for l in layers))
        if w > h:
            seg = "%d 0 %d 0" % (-um((w - h) / 2), um((w - h) / 2))
            wd = um(h)
        else:
            seg = "0 %d 0 %d" % (-um((h - w) / 2), um((h - w) / 2))
            wd = um(w)
        shapes = ["(shape (path %s %d %s))" % (l, wd, seg) for l in layers]
    else:
        name = "R%dx%d_%s" % (um(w), um(h), "".join(l[0] for l in layers))
        shapes = ["(shape (rect %s %d %d %d %d))" % (l, -um(w / 2), -um(h / 2), um(w / 2), um(h / 2))
                  for l in layers]
    return name, "(padstack %s\n      %s\n      (attach off))" % (q(name), "\n      ".join(shapes))


def write_dsn():
    os.makedirs(ROUTE_DIR, exist_ok=True)
    top_ko, bot_ko = keepouts()
    pads = G.pads_abs()
    padstacks = {}
    images = {}
    pin_names = {}
    nets = {}
    dropped = []
    for pd in pads:
        ref = pd["ref"]
        img = images.setdefault(ref, [])
        if pd["kind"] == "np_thru_hole":
            img.append("(keepout \"\" (circle F.Cu %d %s))" % (um(pd["w"] + 0.2), pt(pd["x"] - _part(ref)["x"], pd["y"] - _part(ref)["y"])))
            img.append("(keepout \"\" (circle B.Cu %d %s))" % (um(pd["w"] + 0.2), pt(pd["x"] - _part(ref)["x"], pd["y"] - _part(ref)["y"])))
            continue
        name, text = padstack_for(pd)
        padstacks[name] = text
        base = pd["num"] or "NC"
        k = pin_names.get((ref, base), 0)
        pin_names[(ref, base)] = k + 1
        pname = base if k == 0 else "%s@%d" % (base, k)
        p = _part(ref)
        img.append("(pin %s %s %s)" % (q(name), q(pname), pt(pd["x"] - p["x"], pd["y"] - p["y"])))
        net = pd["net"]
        if not net or net in ZONE_ONLY:
            continue
        # reachability: a pad covered by keepouts on all its layers is left to the zones
        on_top = not any(inside(k_, pd["x"], pd["y"]) for k_ in top_ko)
        on_bot = pd["kind"] == "thru_hole" and not any(inside(k_, pd["x"], pd["y"]) for k_ in bot_ko)
        if not (on_top or on_bot):
            if net != "GND" and net not in ("LED2_A",):
                raise ValueError("pad %s.%s on net %s is unreachable" % (ref, pd["num"], net))
            dropped.append("%s.%s" % (ref, pd["num"]))
            continue
        nets.setdefault(net, []).append("%s-%s" % (ref, pname))

    tr, vi = G.manual_copper()
    vias_used = {(0.8, 0.4), (0.7, 0.3), (1.0, 0.5)}
    lines = []
    w = lines.append
    w('(pcb %s' % q(D.PROJECT + ".dsn"))
    w('  (parser (string_quote ") (space_in_quoted_tokens on) (host_cad "desk-lamp-pcb scripts") (host_version "1"))')
    w('  (resolution um 10)')
    w('  (unit um)')
    w('  (structure')
    w('    (layer F.Cu (type signal) (property (index 0)))')
    w('    (layer B.Cu (type signal) (property (index 1)))')
    outline = G.board_poly(0.3)
    w('    (boundary (path pcb 0 %s))' % " ".join(pt(x, y) for x, y in outline + outline[:1]))
    for poly in top_ko:
        w('    (keepout "" (polygon F.Cu 0 %s))' % " ".join(pt(x, y) for x, y in poly))
    for poly in bot_ko:
        w('    (keepout "" (polygon B.Cu 0 %s))' % " ".join(pt(x, y) for x, y in poly))
    w('    (via "Via[0-1]_800:400_um" "Via[0-1]_1000:500_um")')
    w('    (rule (width 250) (clearance %d) (clearance %d (type default_smd)) (clearance %d (type smd_smd)))'
      % (um(CLEARANCE) + 1, um(CLEARANCE) + 1, um(CLEARANCE) + 1))
    w('  )')
    w('  (placement')
    for p in D.PARTS:
        if p["ref"] in images:
            w('    (component %s (place %s %s front 0))' % (q("IMG_" + p["ref"]), q(p["ref"]), pt(p["x"], p["y"])))
    w('  )')
    w('  (library')
    for ref, img in images.items():
        w('    (image %s' % q("IMG_" + ref))
        for line in img:
            w('      ' + line)
        w('    )')
    for text in padstacks.values():
        w('    ' + text)
    for d_, dr in sorted(vias_used):
        w('    (padstack "Via[0-1]_%d:%d_um" (shape (circle F.Cu %d 0 0)) (shape (circle B.Cu %d 0 0)) (attach off))'
          % (um(d_), um(dr), um(d_), um(d_)))
    w('  )')
    w('  (network')
    for n, pins in sorted(nets.items()):
        w('    (net %s (pins %s))' % (q(n), " ".join(q(x) if " " in x else x for x in pins)))
    classed = set()
    for cname, nc in D.NETCLASS.items():
        members = [n for n in nc["nets"] if n in nets]
        classed |= set(members)
        if not members:
            continue
        via = "Via[0-1]_%d:%d_um" % (um(nc["via"][0]), um(nc["via"][1]))
        w('    (class %s %s (circuit (use_via %s)) (rule (width %d) (clearance %d)))'
          % (q(cname), " ".join(q(n) for n in members), q(via), um(nc["width"]), um(max(nc["clearance"], CLEARANCE)) + 1))
    rest = [n for n in nets if n not in classed]
    w('    (class "Default" %s (circuit (use_via "Via[0-1]_800:400_um")) (rule (width 250) (clearance %d)))'
      % (" ".join(q(n) for n in sorted(rest)), um(CLEARANCE) + 1))
    w('  )')
    w('  (wiring')
    for (x1, y1, x2, y2, wd, layer, net) in tr:
        if net in nets:
            w('    (wire (path %s %d %s %s) (net %s) (type protect))' % (layer, um(wd), pt(x1, y1), pt(x2, y2), q(net)))
    for (x, y, size, drill, net) in vi:
        if net in nets:
            w('    (via "Via[0-1]_%d:%d_um" %s (net %s) (type protect))' % (um(size), um(drill), pt(x, y), q(net)))
    w('  )')
    w(')')
    with open(DSN, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", DSN, "nets", len(nets), "pads left to zones:", " ".join(dropped))


_parts = {p["ref"]: p for p in D.PARTS}


def _part(ref):
    return _parts[ref]


def read_ses(path=SES):
    s = parse(open(path).read())
    routes = find(s, "routes")
    res = find(routes, "resolution")
    scale = 1000.0 * float(res[2])  # units per mm
    tracks, vias = [], []
    netout = find(routes, "network_out")
    for net in find_all(netout, "net"):
        name = str(net[1])
        for wire in find_all(net, "wire"):
            t = find(wire, "type")
            if t is not None and str(t[1]) in ("protect", "fix"):
                continue
            path = find(wire, "path")
            layer = str(path[1])
            width = float(path[2]) / scale
            coords = [float(v) / scale for v in path[3:]]
            pts = [(coords[i], -coords[i + 1]) for i in range(0, len(coords), 2)]
            for a, b in zip(pts, pts[1:]):
                if a != b:
                    tracks.append((a[0], a[1], b[0], b[1], round(width, 4), layer, name))
        for via in find_all(net, "via"):
            t = find(via, "type")
            if t is not None and str(t[1]) in ("protect", "fix"):
                continue
            m = re.search(r"_(\d+):(\d+)_um", str(via[1]))
            size, drill = int(m.group(1)) / 1000.0, int(m.group(2)) / 1000.0
            vias.append((float(via[2]) / scale, -float(via[3]) / scale, size, drill, name))
    return tracks, vias


if __name__ == "__main__":
    write_dsn()
