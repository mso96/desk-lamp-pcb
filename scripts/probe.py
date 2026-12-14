import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, find_all

SYM = "/Users/sefaoruc/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
_cache = {}


def lib(name):
    if name not in _cache:
        _cache[name] = parse(open(os.path.join(SYM, name + ".kicad_sym")).read())
    return _cache[name]


def get(libname, sym):
    L = lib(libname)
    for s in find_all(L, "symbol"):
        if s[1] == sym:
            return s
    raise KeyError(sym)


for arg in (sys.argv[1:] if __name__ == "__main__" else []):
    ln, sn = arg.split(":")
    s = get(ln, sn)
    ext = find(s, "extends")
    print("==", arg, "extends", ext)
    for p in find_all(s, "property"):
        if p[1] in ("Footprint", "Value", "ki_fp_filters"):
            print("  prop", p[1], p[2])
    base = get(ln, ext[1]) if ext else s
    for u in find_all(base, "symbol"):
        for pin in find_all(u, "pin"):
            at = find(pin, "at")
            name = find(pin, "name")[1]
            num = find(pin, "number")[1]
            hide = "hide" in [str(x) for x in pin] or (find(pin, "hide") is not None)
            print("  %s pin %s %-12s %-14s at %s len %s %s" % (u[1], num, name, pin[1], at[1:], find(pin, "length")[1], "HIDDEN" if hide else ""))
