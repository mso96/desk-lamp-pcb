"""Build the project-local footprint library kicad/lib/lamp.pretty.

ESP32-S3-WROOM-1_Drill0.3: the stock footprint with the exposed-pad thermal vias changed from
0.2 mm to 0.3 mm drill (0.6 mm pad, 0.15 mm annular ring) so the board meets a 0.3 mm minimum drill.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicadlib import FP_DIR, ROOT
from sexp import parse, dump, find, find_all, Sym

OUT = os.path.join(ROOT, "kicad", "lib", "lamp.pretty")


def main():
    os.makedirs(OUT, exist_ok=True)
    src = os.path.join(FP_DIR, "RF_Module.pretty", "ESP32-S3-WROOM-1.kicad_mod")
    fp = parse(open(src, encoding="utf-8").read())
    fp[1] = "ESP32-S3-WROOM-1_Drill0.3"
    n = 0
    for pad in find_all(fp, "pad"):
        if pad[2] == "thru_hole":
            d = find(pad, "drill")
            if float(d[1]) < 0.3:
                d[1] = 0.3
                n += 1
            s = find(pad, "size")
            if float(s[1]) < 0.6:
                s[1] = s[2] = 0.6
    descr = find(fp, "descr")
    descr[1] = descr[1] + " (EP via drill changed to 0.3 mm for desk-lamp-pcb)"
    with open(os.path.join(OUT, fp[1] + ".kicad_mod"), "w", encoding="utf-8") as f:
        f.write(dump(fp) + "\n")
    print("lamp.pretty: ESP32 footprint written, %d vias changed" % n)


if __name__ == "__main__":
    main()
