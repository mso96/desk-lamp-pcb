import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, find_all

FP = "/Users/sefaoruc/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"


def bbox(f, layer):
    xs, ys = [], []
    for g in f:
        if not isinstance(g, list) or g[0] not in ("fp_line", "fp_rect", "fp_circle", "fp_poly", "fp_arc"):
            continue
        ly = find(g, "layer")
        if not ly or ly[1] != layer:
            continue
        if g[0] == "fp_circle":
            c = find(g, "center"); e = find(g, "end")
            r = ((float(c[1]) - float(e[1])) ** 2 + (float(c[2]) - float(e[2])) ** 2) ** 0.5
            xs += [float(c[1]) - r, float(c[1]) + r]; ys += [float(c[2]) - r, float(c[2]) + r]
            continue
        for k in ("start", "end", "mid"):
            p = find(g, k)
            if p:
                xs.append(float(p[1])); ys.append(float(p[2]))
        pts = find(g, "pts")
        if pts:
            for xy in find_all(pts, "xy"):
                xs.append(float(xy[1])); ys.append(float(xy[2]))
    if not xs:
        return None
    return (min(xs), min(ys), max(xs), max(ys))


for arg in sys.argv[1:]:
    lib, name = arg.split(":")
    f = parse(open(os.path.join(FP, lib + ".pretty", name + ".kicad_mod")).read())
    print("%-60s crt=%s fab=%s" % (name[:60], bbox(f, "F.CrtYd"), bbox(f, "F.Fab")))
