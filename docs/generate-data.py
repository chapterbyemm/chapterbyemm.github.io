#!/usr/bin/env python3
"""
Regenerates the CMS-managed parts of assets/js/data.js from the JSON files
the admin panel (Decap CMS at /admin) edits:

    _data/products.json  ->  the PRODUCTS array
    _data/site.json      ->  announcement bar, contact details, socials,
                             free-shipping threshold

Runs automatically via .github/workflows/cms-sync.yml after every save in
the admin panel. Can also be run by hand:

    python3 docs/generate-data.py
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parent.parent
DATA_JS = ROOT / "assets" / "js" / "data.js"
SIZES_ALL = ["XS", "S", "M", "L", "XL", "XXL"]

def q(s):
    return json.dumps(str(s), ensure_ascii=False)

def product_block(p):
    sizes = p.get("sizes") or SIZES_ALL
    sizes_js = "SIZES_ALL" if sorted(sizes) == sorted(SIZES_ALL) else json.dumps(sizes)
    compare = p.get("compareAt")
    compare_js = "null" if compare in (None, "", 0) else str(int(compare))
    badge = p.get("badge") or ""
    badge_js = "null" if badge in ("", "none") else q(badge)
    images = p.get("images") or []
    images_js = ",\n".join("      " + q(i) for i in images)
    return f"""  {{
    id: {q(p["id"])},
    name: {q(p["name"])},
    price: {int(p["price"])},
    compareAt: {compare_js},
    categories: {json.dumps(p.get("categories") or [])},
    images: [
{images_js},
    ],
    colors: {json.dumps(p.get("colors") or [])},
    sizes: {sizes_js},
    soldOut: {json.dumps(p.get("soldOut") or [])},
    badge: {badge_js},
    description:
      {q(p.get("description", ""))},
    fabric: {q(p.get("fabric", ""))},
    fit: {q(p.get("fit", ""))},
    care: {q(p.get("care", ""))},
    rating: {p.get("rating", 5)},
    reviewCount: {int(p.get("reviewCount", 0))},
  }}"""

def main():
    src = DATA_JS.read_text()
    products = json.loads((ROOT / "_data" / "products.json").read_text())["products"]
    site = json.loads((ROOT / "_data" / "site.json").read_text())

    # ---- PRODUCTS block between markers ----
    start = "/* CMS-PRODUCTS-START (auto-generated from _data/products.json — do not edit by hand) */"
    end = "/* CMS-PRODUCTS-END */"
    a, b = src.index(start), src.index(end)
    body = ",\n".join(product_block(p) for p in products)
    src = src[:a] + start + "\nconst PRODUCTS = [\n" + body + ",\n];\n" + end + src[b + len(end):]

    # ---- targeted SITE fields ----
    def set_field(pattern, replacement):
        nonlocal src
        new, n = re.subn(pattern, replacement, src, count=1)
        if n != 1:
            sys.exit(f"generate-data.py: could not find field for pattern {pattern!r}")
        src = new

    set_field(r'(announcement: )"[^"]*"', r'\1' + q(site["announcement"]))
    set_field(r'(\bemail: )"[^"]*"', r'\1' + q(site["email"]))
    set_field(r'(\bwhatsapp: )"[^"]*"', r'\1' + q(site["whatsapp"]))
    set_field(r'(whatsappDisplay: )"[^"]*"', r'\1' + q(site["whatsappDisplay"]))
    set_field(r'(\blocation: )"[^"]*"', r'\1' + q(site["location"]))
    set_field(r'(freeShippingThreshold: )\d+', r'\g<1>' + str(int(site["freeShippingThreshold"])))
    set_field(r'(instagram: )"[^"]*"', r'\1' + q(site["instagram"]))
    set_field(r'(facebook: )"[^"]*"', r'\1' + q(site["facebook"]))
    set_field(r'(\betsy: )"[^"]*"', r'\1' + q(site["etsy"]))
    # keep the handle shown on the site in step with the instagram URL
    handle = site["instagram"].rstrip("/").rsplit("/", 1)[-1]
    set_field(r'(instagramHandle: )"[^"]*"', r'\1' + q("@" + handle.lstrip("@")))

    DATA_JS.write_text(src)
    print(f"data.js regenerated: {len(products)} products")

if __name__ == "__main__":
    main()
