"""Query the public JLCPCB/LCSC parts search for C-numbers, stock and price.

Results are cached in data/parts_lookup.json so the BOM build does not need network access.
Usage: python3 scripts/lookup_parts.py "keyword1" "keyword2" ...
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "parts_lookup.json")
URL = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"


def query(keyword, n=5):
    body = json.dumps({"keyword": keyword, "currentPage": 1, "pageSize": n}).encode()
    req = urllib.request.Request(URL, data=body, headers={
        "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    out = []
    for c in (d.get("data") or {}).get("componentPageInfo", {}).get("list") or []:
        price10 = None
        for p in c.get("componentPrices") or []:
            if p["startNumber"] <= 10 and (p["endNumber"] == -1 or p["endNumber"] >= 10):
                price10 = p["productPrice"]
        if price10 is None and c.get("componentPrices"):
            price10 = c["componentPrices"][0]["productPrice"]
        out.append({
            "lcsc": c.get("componentCode"),
            "mpn": c.get("componentModelEn"),
            "mfr": c.get("componentBrandEn"),
            "package": c.get("componentSpecificationEn"),
            "desc": c.get("describe"),
            "type": c.get("componentLibraryType"),
            "stock": c.get("stockCount"),
            "price10": price10,
            "url": c.get("lcscGoodsUrl"),
        })
    return out


def main():
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    for kw in sys.argv[1:]:
        try:
            res = query(kw)
        except Exception as e:  # network errors are reported, not fatal
            print("!!", kw, e)
            continue
        cache[kw] = res
        print("==", kw)
        for r in res[:5]:
            print("   %-9s %-28s %-22s %-14s %-8s stock=%-7s $%s" % (
                r["lcsc"], (r["mpn"] or "")[:28], (r["mfr"] or "")[:22], (r["package"] or "")[:14],
                r["type"], r["stock"], r["price10"]))
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(cache, open(CACHE, "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
