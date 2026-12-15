"""Debug helper: print footprint pads or symbol pins.

  python3 scripts/fpinfo.py Lib:Footprint ...      pad geometry
  python3 scripts/fpinfo.py sym:Lib:Symbol ...     symbol pins
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicadlib import flat_symbol, footprint, symbol_pins
from sexp import find, find_all


def show_fp(fid):
    fp = footprint(fid)
    d = find(fp, "descr")
    print("==", fid)
    print("  ", d[1] if d else "")
    for pad in find_all(fp, "pad"):
        at = find(pad, "at")
        size = find(pad, "size")
        drill = find(pad, "drill")
        layers = " ".join(str(x) for x in find(pad, "layers")[1:])
        print("   pad %-4s %-12s %-10s at (%7.3f, %7.3f) size %.3f x %.3f drill %s  %s" % (
            pad[1], pad[2], pad[3], float(at[1]), float(at[2]), float(size[1]), float(size[2]),
            " ".join(str(x) for x in drill[1:]) if drill else "-", layers))
    for lay in ("F.CrtYd", "F.Fab"):
        xs, ys = [], []
        for g in fp:
            if isinstance(g, list) and g and g[0] in ("fp_line", "fp_rect", "fp_circle") and find(g, "layer")[1] == lay:
                for k in ("start", "end", "center"):
                    e = find(g, k)
                    if e:
                        xs.append(float(e[1]))
                        ys.append(float(e[2]))
        if xs:
            print("   %s x %.2f..%.2f y %.2f..%.2f" % (lay, min(xs), max(xs), min(ys), max(ys)))


def show_sym(sid):
    f = flat_symbol(sid)
    print("==", sid)
    for x in f:
        if isinstance(x, list) and x and x[0] == "property" and x[1] in ("Description", "ki_fp_filters"):
            print("  ", x[1], ":", x[2])
    for p in symbol_pins(f):
        print("   pin %-4s %-10s %-14s unit %d%s" % (p["num"], p["name"], p["type"], p["unit"],
                                                  " hidden" if p["hidden"] else ""))


def main():
    for a in sys.argv[1:]:
        if a.startswith("sym:"):
            show_sym(a[4:])
        else:
            show_fp(a)


if __name__ == "__main__":
    main()
