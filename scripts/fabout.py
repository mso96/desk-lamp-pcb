"""Turn kicad-cli BOM / position exports into PCBWay PCBA files (CSV and XLSX) and a cost sheet.

Column names and order follow PCBWay's own templates (checked 2026-12-15):
  BOM:      https://www.pcbway.com/img/images/pcbway/Sample_BOM_PCBWay.xlsx  (header row of the sample)
  Centroid: https://www.pcbway.com/img/images/pcbway/a-sample-of-PCBWay-Centroid-File.txt
            linked from https://www.pcbway.com/helpcenter/pcb_assembly_ordering/What_files_are_requested_for_assembly_production_.html
            which asks for units in mm. Values carry an "mm" suffix the way the sample carries "mil".
"""
import csv
import os
import re
import sys
import zipfile
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
from kicadlib import footprint
from sexp import find

BOM_COLS = ["Item #", "*Designator", "*Qty", "Manufacturer", "*Mfg Part #", "Description / Value",
            "*Package/Footprint", "Type", "Your Instructions / Notes"]
CPL_COLS = ["Designator", "Footprint", "Mid X", "Mid Y", "Ref X", "Ref Y", "Pad X", "Pad Y", "TB",
            "Rotation", "Comment"]
COST_COLS = ["Item #", "Designator", "Qty", "Mfg Part #", "LCSC Part #", "Unit Price USD (qty 10)",
             "Ext Price USD"]

# Assembly notes for parts with a polarity or orientation to check
POLARITY = {
    "C2200u": "polarized: + lead in the square pad (marked +)",
    "C1000u": "polarized: + lead in the square pad (marked +)",
    "SS54": "cathode band to the silkscreen bar", "SS34": "cathode band to the silkscreen bar",
    "TVS": "cathode band to the silkscreen bar (towards +5V_SERVO)",
    "LEDr": "cathode to pad 1", "LEDg": "cathode to pad 1",
    "TERM": "wire entry towards the board edge",
}


def mount_type(fp_id):
    attr = find(footprint(fp_id), "attr")
    kinds = [str(x) for x in attr[1:]] if attr else []
    return "THT" if "through_hole" in kinds else "SMD"


PACKAGES = {
    "SOT-23-6": "SOT-23-6", "SOT-23-5": "SOT-23-5", "SOT-223-3_TabPin2": "SOT-223",
    "TSSOP-20_4.4x6.5mm_P0.65mm": "TSSOP-20", "D_SMA": "SMA (DO-214AC)", "D_SMB": "SMB (DO-214AA)",
    "D_SMC": "SMC (DO-214AB)", "TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm": "TQFN-16 3x3 mm",
    "AON6411_DFN5x6_LCSC": "DFN 5x6 (8L, EP)", "ESP32-S3-WROOM-1_Drill0.3": "ESP32-S3-WROOM-1 module",
    "USB_C_Receptacle_HRO_TYPE-C-31-M-12_2oz": "USB-C 16P SMD (HRO TYPE-C-31-M-12)",
    "TerminalBlock_KF301-5.0-2P": "Screw terminal 2P 5.0 mm THT",
    "JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical_2oz": "JST PH 2P THT",
    "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal": "JST SH 4P SMD right angle",
    "FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165": "ATO fuse holder THT",
    "CP_Radial_D12.5mm_P5.00mm": "Radial D12.5 P5.0 THT", "CP_Radial_D8.0mm_P3.50mm": "Radial D8 P3.5 THT",
    "SW_Push_1P1T_XKB_TS-1187A": "SMD 5.1x5.1 mm",
    "PinHeader_1x03_P2.54mm_Vertical": "Header 1x3 2.54 THT",
    "PinHeader_1x06_P2.54mm_Vertical": "Header 1x6 2.54 THT",
    "PinHeader_1x10_P2.54mm_Vertical": "Header 1x10 2.54 THT",
}


def package(fp_id):
    name = fp_id.split(":")[1]
    for key in ("0603", "0805"):
        if "_%s_" % key in name:
            return key
    return PACKAGES.get(name, name)


def ref_key(r):
    return (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))


def sort_refs(refs):
    return sorted(refs, key=ref_key)


def write_xlsx(path, header, rows, sheet="Sheet1"):
    def cell(ref, v):
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return '<c r="%s"><v>%s</v></c>' % (ref, v)
        return '<c r="%s" t="inlineStr"><is><t>%s</t></is></c>' % (ref, escape(str(v)))

    def col(i):
        s = ""
        i += 1
        while i:
            i, r = divmod(i - 1, 26)
            s = chr(65 + r) + s
        return s

    xml_rows = []
    for ri, row in enumerate([header] + rows):
        cells = "".join(cell("%s%d" % (col(ci), ri + 1), v) for ci, v in enumerate(row))
        xml_rows.append('<row r="%d">%s</row>' % (ri + 1, cells))
    sheet_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                 '<sheetData>%s</sheetData></worksheet>' % "".join(xml_rows))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                   '</Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                   '</Relationships>')
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                   '<sheets><sheet name="%s" sheetId="1" r:id="rId1"/></sheets></workbook>' % escape(sheet))
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
                   '</Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", sheet_xml)


def _write(out_csv, header, rows, sheet):
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    write_xlsx(out_csv[:-4] + ".xlsx", header, rows, sheet)


def _expand_refs(field):
    refs = []
    for x in (x.strip() for x in field.split(",")):
        m = re.match(r"^([A-Z#]+)(\d+)-([A-Z#]+)(\d+)$", x)
        if m:
            refs += ["%s%d" % (m.group(1), i) for i in range(int(m.group(2)), int(m.group(4)) + 1)]
        elif x:
            refs.append(x)
    return sort_refs(refs)


def make_bom(raw_csv, out_csv, cost_csv):
    """PCBWay BOM (template columns) plus a separate cost sheet with LCSC prices."""
    parts = {p["ref"]: p for p in D.PARTS}
    rows, cost = [], []
    total = 0.0
    nparts = 0
    with open(raw_csv, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            refs = _expand_refs(r["Refs"])
            if not refs or refs[0].startswith("#"):
                continue
            p = parts[refs[0]]
            if not p["bom"]:
                continue
            src = p["src"] or {}
            qty = int(r["Qty"])
            price = src.get("price")
            ext = round(price * qty, 4) if price is not None else ""
            total += ext or 0.0
            nparts += qty
            values = sorted({parts[x]["value"] for x in refs})
            desc = src.get("desc", "")
            if len(values) == 1 and values[0].split()[0] not in desc:
                desc = "%s - %s" % (values[0], desc)
            notes = ["LCSC %s" % src["lcsc"] if src.get("lcsc") else "",
                     "equivalent part OK" if src.get("alt") else "no substitute without approval",
                     POLARITY.get(p.get("srckey"), "")]
            item = len(rows) + 1
            rows.append([item, ",".join(refs), qty, src.get("mfr", ""), src.get("mpn", ""), desc,
                         package(p["footprint"]), mount_type(p["footprint"]),
                         "; ".join(n for n in notes if n)])
            cost.append([item, ",".join(refs), qty, src.get("mpn", ""), src.get("lcsc", ""),
                         price if price is not None else "", ext])
    cost.append(["", "TOTAL per board", nparts, "", "", "", round(total, 2)])
    _write(out_csv, BOM_COLS, rows, "BOM")
    _write(cost_csv, COST_COLS, cost, "Cost")
    print("   BOM: %d lines, %d parts, parts cost %.2f USD per board (qty 10 pricing)" % (len(rows), nparts, total))
    return len(rows), nparts, total


def make_cpl(raw_csv, out_csv, pads):
    """PCBWay centroid file. Ref = footprint origin (kicad-cli position export), Mid = centre of the
    copper pads, Pad = pad 1 (A1 for the USB-C receptacle). Origin bottom-left board corner,
    mm, y up."""
    rows = []
    parts = {p["ref"]: p for p in D.PARTS}
    bom_refs = {p["ref"] for p in D.PARTS if p["bom"]}

    def mm(v):
        return "%.4fmm" % v

    with open(raw_csv, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ref = r["Ref"]
            if ref not in bom_refs:
                continue
            p = parts[ref]
            xs, ys = [], []
            for pd in (pd for pd in pads if pd["ref"] == ref):
                w, h = (pd["h"], pd["w"]) if round(pd["angle"]) % 180 == 90 else (pd["w"], pd["h"])
                xs += [pd["x"] - w / 2, pd["x"] + w / 2]
                ys += [pd["y"] - h / 2, pd["y"] + h / 2]
            midx, midy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            pp = [pd for pd in pads if pd["ref"] == ref and pd["num"]]
            p1 = next((pd for pd in pp if pd["num"] in ("1", "A1")), pp[0])
            refx, refy = float(r["PosX"]), float(r["PosY"])
            if abs(refx - p["x"]) > 0.01 or abs(refy - (D.BOARD_H - p["y"])) > 0.01:
                raise SystemExit("position export of %s does not match design.py" % ref)
            rows.append([ref, package(p["footprint"]), mm(midx), mm(D.BOARD_H - midy), mm(refx), mm(refy),
                         mm(p1["x"]), mm(D.BOARD_H - p1["y"]),
                         "T" if r["Side"].lower().startswith("top") else "B",
                         "%.2f" % (float(r["Rot"]) % 360), p["value"]])
    rows.sort(key=lambda x: ref_key(x[0]))
    _write(out_csv, CPL_COLS, rows, "Centroid")
    print("   CPL: %d placements" % len(rows))
    return len(rows)


