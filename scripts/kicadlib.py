"""Access to KiCad stock symbol/footprint libraries plus the project-local 'lamp' library."""
import copy
import os
import uuid

from sexp import parse, find, find_all, Sym

KICAD_APP = os.environ.get("KICAD_APP", os.path.expanduser("~/Applications/KiCad/KiCad.app"))
SHARED = os.path.join(KICAD_APP, "Contents", "SharedSupport")
SYM_DIR = os.path.join(SHARED, "symbols")
FP_DIR = os.path.join(SHARED, "footprints")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_FP = {"lamp": os.path.join(ROOT, "kicad", "lib", "lamp.pretty")}

NS = uuid.UUID("6f3c1c4e-2b7d-4f0e-9c55-3d1a7e8b9f01")


def uid(*parts):
    """Deterministic UUID so regenerated files diff cleanly."""
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


_symlibs = {}


def symlib(name):
    if name not in _symlibs:
        _symlibs[name] = parse(open(os.path.join(SYM_DIR, name + ".kicad_sym"), encoding="utf-8").read())
    return _symlibs[name]


def _get(lib, name):
    for s in find_all(symlib(lib), "symbol"):
        if s[1] == name:
            return s
    raise KeyError("%s:%s" % (lib, name))


def flat_symbol(lib_id):
    """Return a flattened copy of a library symbol named 'Lib:Name' as needed in lib_symbols."""
    lib, name = lib_id.split(":")
    s = _get(lib, name)
    ext = find(s, "extends")
    if ext:
        base = copy.deepcopy(_get(lib, ext[1]))
        out = [Sym("symbol"), lib_id]
        props = find_all(s, "property")
        prop_names = {p[1] for p in props}
        for item in base[2:]:
            if isinstance(item, list) and item and item[0] == "property":
                if item[1] in prop_names:
                    continue
                out.append(item)
            elif isinstance(item, list) and item and item[0] == "symbol":
                sub = item[:]
                sub[1] = sub[1].replace(ext[1] + "_", name + "_", 1)
                out.append(sub)
            else:
                out.append(item)
        # insert derived properties after flags
        idx = next(i for i, x in enumerate(out) if isinstance(x, list) and x and x[0] == "symbol" and i > 1)
        for p in reversed(props):
            out.insert(idx, copy.deepcopy(p))
        return out
    out = copy.deepcopy(s)
    out[1] = lib_id
    return out


def symbol_pins(flat):
    """List of pins: dict(num, name, type, x, y, angle, hidden, unit)."""
    pins = []
    for sub in find_all(flat, "symbol"):
        unit = int(sub[1].rsplit("_", 2)[-2])
        for p in find_all(sub, "pin"):
            at = find(p, "at")
            hidden = any((isinstance(x, Sym) and x == "hide") for x in p) or \
                (find(p, "hide") is not None and find(p, "hide")[1:] in ([], [Sym("yes")]))
            pins.append(dict(num=str(find(p, "number")[1]), name=str(find(p, "name")[1]), type=str(p[1]),
                             x=float(at[1]), y=float(at[2]), angle=float(at[3]) if len(at) > 3 else 0.0,
                             hidden=hidden, unit=unit))
    return pins


def footprint(lib_id):
    lib, name = lib_id.split(":")
    if lib in LOCAL_FP:
        path = os.path.join(LOCAL_FP[lib], name + ".kicad_mod")
    else:
        path = os.path.join(FP_DIR, lib + ".pretty", name + ".kicad_mod")
    return parse(open(path, encoding="utf-8").read())
