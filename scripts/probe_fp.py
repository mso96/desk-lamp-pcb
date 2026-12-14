import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, find_all

FP = "/Users/sefaoruc/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
for arg in sys.argv[1:]:
    lib, name = arg.split(":")
    f = parse(open(os.path.join(FP, lib + ".pretty", name + ".kicad_mod")).read())
    pads = find_all(f, "pad")
    print("==", arg, "attr", find(f, "attr"))
    seen = {}
    for p in pads:
        at = find(p, "at")[1:]
        size = find(p, "size")[1:]
        seen.setdefault(p[1], []).append((str(p[2]), str(p[3]), at, size))
    for k, v in seen.items():
        print("  pad %-5r x%d %s" % (k, len(v), v[0]))
