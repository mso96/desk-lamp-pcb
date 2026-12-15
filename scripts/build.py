"""Full build: libraries, project, schematic, board, routing, checks and fab outputs.

Usage:
  python3 scripts/build.py            # reuse routing/desk-lamp-pcb.ses if present
  python3 scripts/build.py --route    # run Freerouting again first
Needs kicad-cli (KiCad 10) on PATH; --route also needs Java and tools/freerouting/*.jar.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
import fabout
import gen_pcb
import gen_pro
import gen_sch
import make_local_lib
import route
from kicadlib import ROOT

KDIR = os.path.join(ROOT, "kicad")
FAB = os.path.join(ROOT, "fab")
REP = os.path.join(FAB, "reports")
GERB = os.path.join(FAB, "gerbers")
DOCS = os.path.join(ROOT, "docs")
SCH = os.path.join(KDIR, D.PROJECT + ".kicad_sch")
PCB = os.path.join(KDIR, D.PROJECT + ".kicad_pcb")
JAVA = os.environ.get("JAVA", "/opt/homebrew/opt/openjdk/bin/java")
JAR = os.environ.get("FREEROUTING_JAR", os.path.join(ROOT, "tools", "freerouting", "freerouting-2.6.0.jar"))


def cli(*args, check=True):
    cmd = ["kicad-cli"] + list(args)
    r = subprocess.run(cmd, capture_output=True, text=True)
    out = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "Fontconfig" not in l)
    if args and args[0] == "pcb" and args[1] == "render" and r.returncode == 0:
        out = "rendered " + args[-2]
    if out.strip():
        print("   " + out.strip().replace("\n", "\n   "))
    if check and r.returncode != 0:
        raise SystemExit("kicad-cli failed: %s" % " ".join(cmd))
    return r


def freeroute(passes=40):
    print("== Freerouting (%d passes max)" % passes)
    with open(os.path.join(route.ROUTE_DIR, "freerouting.log"), "w") as log:
        subprocess.run([JAVA, "-Djava.awt.headless=true", "-jar", JAR, "-de", route.DSN, "-do", route.SES,
                        "-mp", str(passes), "--gui.enabled=false"], stdout=log, stderr=subprocess.STDOUT, check=True)
    tail = open(os.path.join(route.ROUTE_DIR, "freerouting.log")).read().splitlines()[-8:]
    print("   " + "\n   ".join(tail))


def report_counts(path):
    d = json.load(open(path))
    out = {}
    for key in ("violations", "unconnected_items", "schematic_parity"):
        for v in d.get(key, []):
            k = (key, v.get("severity"), v.get("type"))
            out[k] = out.get(k, 0) + 1
    for sheet in d.get("sheets", []):
        for v in sheet.get("violations", []):
            k = ("erc", v.get("severity"), v.get("type"))
            out[k] = out.get(k, 0) + 1
    return out


def placement_check():
    """Unrouted board + DRC, listing everything except missing connections."""
    out = os.path.join(ROOT, "routing", "tmp", "place-drc.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cli("pcb", "drc", "--refill-zones", "--severity-all", "--format", "json", "-o", out, PCB, check=False)
    d = json.load(open(out))
    n = 0
    for v in d.get("violations", []):
        if v.get("type") in ("unconnected_items",):
            continue
        n += 1
        print("   %-8s %-26s %s" % (v["severity"], v["type"], " | ".join(i["description"] for i in v["items"])))
    print("   placement issues:", n)


def main():
    do_route = "--route" in sys.argv
    for a in sys.argv[1:]:
        if a.startswith("--skip="):           # debug: --place --skip=U6,R22 leaves footprints out
            os.environ["LAMP_SKIP_FP"] = a[7:]
    for d in (REP, GERB, DOCS):
        os.makedirs(d, exist_ok=True)

    print("== generate")
    make_local_lib.main()
    gen_pro.main()
    gen_sch.build()
    cli("sch", "upgrade", "--force", SCH)
    gen_pcb.build()
    if "--place" in sys.argv:
        placement_check()
        return
    route.write_dsn()
    if do_route or not os.path.exists(route.SES):
        freeroute()
    tracks, vias = route.read_ses()
    gen_pcb.build(routes=(tracks, vias))

    print("== fill zones, DRC, ERC")
    cli("pcb", "drc", "--refill-zones", "--save-board", "-o", os.path.join(REP, "drc_fill.rpt"), PCB)
    os.remove(os.path.join(REP, "drc_fill.rpt"))
    cli("sch", "erc", "--severity-all", "-o", os.path.join(REP, "erc.rpt"), SCH)
    cli("sch", "erc", "--severity-all", "--format", "json", "-o", os.path.join(REP, "erc.json"), SCH)
    cli("pcb", "drc", "--schematic-parity", "--severity-all", "-o", os.path.join(REP, "drc.rpt"), PCB)
    cli("pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json",
        "-o", os.path.join(REP, "drc.json"), PCB)

    print("== fab outputs")
    shutil.rmtree(GERB, ignore_errors=True)
    os.makedirs(GERB)
    cli("pcb", "export", "gerbers", "-o", GERB + "/",
        "--layers", "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "--subtract-soldermask", PCB)
    cli("pcb", "export", "drill", "-o", GERB + "/", "--format", "excellon", "--excellon-units", "mm",
        "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2", PCB)
    zpath = os.path.join(FAB, D.PROJECT + "-gerbers.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(glob.glob(os.path.join(GERB, "*"))):
            z.write(f, os.path.basename(f))
    print("   wrote", zpath)
    raw_pos = os.path.join(REP, "kicad-pos.csv")
    cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
        "--use-drill-file-origin", "-o", raw_pos, PCB)
    raw_bom = os.path.join(REP, "kicad-bom.csv")
    cli("sch", "export", "bom", "-o", raw_bom,
        "--fields", "Reference,Value,Footprint,${QUANTITY},Manufacturer,MPN,LCSC,Description,${DNP}",
        "--labels", "Refs,Value,Footprint,Qty,Manufacturer,MPN,LCSC,Description,DNP",
        "--group-by", "MPN,Footprint", "--exclude-dnp", SCH)
    fabout.make_bom(raw_bom, os.path.join(FAB, D.PROJECT + "-bom.csv"), os.path.join(FAB, D.PROJECT + "-cost.csv"))
    fabout.make_cpl(raw_pos, os.path.join(FAB, D.PROJECT + "-cpl.csv"), gen_pcb.pads_abs())

    print("== docs")
    cli("sch", "export", "pdf", "-o", os.path.join(DOCS, "schematic.pdf"), SCH)
    for side in ("top", "bottom"):
        cli("pcb", "render", "--side", side, "--width", "1600", "--height", "1200", "--quality", "high",
            "--background", "opaque", "-o", os.path.join(DOCS, "render-%s.png" % side), PCB)

    print("== summary")
    for name in ("erc.json", "drc.json"):
        counts = report_counts(os.path.join(REP, name))
        print("  ", name, "total", sum(counts.values()))
        for (k, sev, t), n in sorted(counts.items()):
            print("     %-18s %-8s %-30s %d" % (k, sev, t, n))


if __name__ == "__main__":
    main()
