"""Turn kicad-cli BOM / position exports into PCBWay-style BOM and CPL files (CSV and XLSX)."""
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

BOM_COLS = ["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value",
            "Package / Footprint", "Type", "Supplier", "Supplier Part #", "Supplier Link",
            "Unit Price USD (qty 10)", "Ext Price USD"]
CPL_COLS = ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]


def mount_type(fp_id):
    attr = find(footprint(fp_id), "attr")
    kinds = [str(x) for x in attr[1:]] if attr else []
    return "THT" if "through_hole" in kinds else "SMD"


def package(fp_id):
    name = fp_id.split(":")[1]
    for key in ("0603", "0805"):
        if "_%s_" % key in name:
            return key
    return name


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


def make_bom(raw_csv, out_csv):
    parts = {p["ref"]: p for p in D.PARTS}
    rows = []
    total = 0.0
    nparts = 0
    with open(raw_csv, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            refs = []
            for x in (x.strip() for x in r["Refs"].split(",")):
                m = re.match(r"^([A-Z#]+)(\d+)-([A-Z#]+)(\d+)$", x)
                if m:
                    refs += ["%s%d" % (m.group(1), i) for i in range(int(m.group(2)), int(m.group(4)) + 1)]
                elif x:
                    refs.append(x)
            refs = sort_refs(refs)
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
            rows.append([len(rows) + 1, ",".join(refs), qty, src.get("mfr", ""), src.get("mpn", ""),
                         (src.get("desc", "") if len(refs) > 1 else "%s - %s" % (r["Value"], src.get("desc", ""))), package(p["footprint"]),
                         mount_type(p["footprint"]), "LCSC", src.get("lcsc", ""),
                         "https://www.lcsc.com/product-detail/%s.html" % src["lcsc"] if src.get("lcsc") else "",
                         price if price is not None else "", ext])
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(BOM_COLS)
        w.writerows(rows)
    write_xlsx(out_csv[:-4] + ".xlsx", BOM_COLS, rows, "BOM")
    print("   BOM: %d lines, %d parts, parts cost %.2f USD per board (qty 10 pricing)" % (len(rows), nparts, total))
    return len(rows), nparts, total


def make_cpl(raw_csv, out_csv):
    rows = []
    bom_refs = {p["ref"] for p in D.PARTS if p["bom"]}
    with open(raw_csv, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["Ref"] not in bom_refs:
                continue
            rows.append([r["Ref"], "%.4f" % float(r["PosX"]), "%.4f" % float(r["PosY"]),
                         "Top" if r["Side"].lower().startswith("top") else "Bottom",
                         "%.1f" % (float(r["Rot"]) % 360)])
    rows.sort(key=lambda x: ref_key(x[0]))
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CPL_COLS)
        w.writerows(rows)
    write_xlsx(out_csv[:-4] + ".xlsx", CPL_COLS, rows, "CPL")
    print("   CPL: %d placements" % len(rows))
