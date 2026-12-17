#!/usr/bin/env python3
"""Check the roadmap-pages redesign: structure, wiring, links, JSON-LD, figure honesty.

Run from the repo root:  python3 scripts/check_roadmap_pages.py
Exit 0 = all checks pass; exit 1 = at least one failure (printed with FAIL:).
"""
import json
import re
import sys
from urllib.parse import unquote
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["accreditation.html", "organised-clinic.html", "practice-income.html"]
failures = []


def check(label, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {label}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        failures.append(label)


# ---- 1. Pages exist with the expected structure ---------------------------------
for page in PAGES:
    p = ROOT / page
    check(f"{page} exists", p.exists())
    if not p.exists():
        continue
    html = p.read_text(encoding="utf-8")

    check(f"{page}: roadmap rail is an <ol> with 5 steps",
          html.count('<ol class="roadmap-rail">') == 1 and html.count('<li class="roadmap-step">') == 5)
    check(f"{page}: worth band present", 'class="worth-band"' in html)
    check(f"{page}: FAQ section present", 'class="faq-grid"' in html)
    check(f"{page}: canonical set", f'https://cliniciq.com.au/{page}' in html)
    check(f"{page}: styles.css v4.0", 'styles.css?v=4.0' in html)

    # JSON-LD blocks parse
    blocks = re.findall(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', html, re.S)
    parsed, bad = 0, []
    for b in blocks:
        try:
            json.loads(b)
            parsed += 1
        except json.JSONDecodeError as e:
            bad.append(str(e))
    check(f"{page}: {len(blocks)} JSON-LD blocks parse", not bad, "; ".join(bad))
    check(f"{page}: FAQPage schema present", any('"@type": "FAQPage"' in b for b in blocks))

    # Internal links resolve (relative hrefs -> files; #anchors -> ids on page)
    ids = set(re.findall(r'id="([^"]+)"', html))
    problems = []
    img_srcs = [m for m in re.findall(r'<img[^>]+src="([^"]+)"', html) if not m.startswith(("http", "data:"))]
    for src in img_srcs:
        target = unquote(src.split("?")[0])
        if target and not (ROOT / target).exists():
            problems.append("img: " + src)
    for href in re.findall(r'<a[^>]+href="([^"]+)"', html):
        if href.startswith(("http", "mailto:", "tel:", "#")):
            if href.startswith("#") and len(href) > 1 and href[1:] not in ids:
                problems.append(f"anchor {href} not found")
            continue
        target = unquote(href.split("#")[0].split("?")[0]).lstrip("/")
        if target and not (ROOT / target).exists():
            problems.append(href)
    check(f"{page}: all internal links resolve", not problems, ", ".join(problems[:5]))

# ---- 2. Homepage router + cross-wiring ------------------------------------------
index = (ROOT / "index.html").read_text(encoding="utf-8")
check("index.html: path router section present", 'id="paths"' in index and "Choose your path" in index)
check("index.html: problem-solution section removed", 'id="problem-solution"' not in index)
for page in PAGES:
    check(f"index.html links {page}", f'href="{page}"' in index)

sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
for page in PAGES:
    check(f"sitemap.xml lists {page}", page in sitemap)

for txt in ["llms.txt", "llms-full.txt"]:
    t = (ROOT / txt).read_text(encoding="utf-8")
    for page in PAGES:
        check(f"{txt} lists {page}", page in t)

checklists = (ROOT / "downloads" / "checklists.html").read_text(encoding="utf-8")
check("downloads/checklists.html links accreditation.html", '../accreditation.html' in checklists)

blog_links = {
    "blog/6th-edition-readiness.html": "../accreditation.html",
    "blog/gp-vaccine-fridge-management.html": "../organised-clinic.html",
    "blog/cdm-mbs-items-practice-nurses.html": "../practice-income.html",
}
for post, link in blog_links.items():
    check(f"{post} links {link}", link in (ROOT / post).read_text(encoding="utf-8"))

# ---- 3. Honesty audit: every dollar figure traces to a linked source page -------
# figure -> pages allowed to publish it
SOURCES = {
    "$25.9": ["blog/gp-vaccine-fridge-management.html"],
    "747,000": ["blog/gp-vaccine-fridge-management.html"],
    "$4,500": ["blog/gp-vaccine-fridge-management.html"],
    "$2,300": ["blog/gp-vaccine-fridge-management.html"],
    "hundreds of dollars a quarter": ["blog/gp-clinic-stock-take-checklist.html"],
    "$71.00": ["blog/medicare-healthy-kids-check-gp-practice.html"],
    "$321.75": ["blog/medicare-healthy-kids-check-gp-practice.html"],
    "$87.10": ["blog/medicare-healthy-kids-check-gp-practice.html"],
    "$365,000": ["blog/medicare-healthy-kids-check-gp-practice.html"],
    "10997": ["blog/cdm-mbs-items-practice-nurses.html", "blog/medicare-healthy-kids-check-gp-practice.html"],
    "$5 per SWPE": ["blog/pip-qi-quarterly-submission.html"],
    "$12,500": ["blog/pip-qi-quarterly-submission.html"],
    "$6,250": ["blog/pip-qi-quarterly-submission.html"],
    "$25,000": ["blog/pip-qi-quarterly-submission.html"],
    "10,000 SWPE": ["blog/pip-qi-quarterly-submission.html"],
    "A$166": ["blog/pipqboard-cubiko-comparison.html", "blog/pip-qi-tools-comparison.html"],
    "$126": ["automations.html", "blog/pipqboard-cubiko-comparison.html"],
    "$99": ["automations.html", "nursepod.html", "ciqventory.html", "pipqi.html", "docsert.html", "camog.html"],
    "$39": ["automations.html", "nursepod.html", "ciqventory.html", "pipqi.html", "docsert.html", "camog.html"],
    "$29": ["automations.html", "nursepod.html", "ciqventory.html", "pipqi.html", "docsert.html", "camog.html"],
}
# first-party pricing claims are allowed anywhere (they are our own prices)
OWN_PRICING = {"$99", "$39", "$29", "$126"}

for page in PAGES:
    html = (ROOT / page).read_text(encoding="utf-8")
    hrefs = " ".join(re.findall(r'href="([^"]+)"', html))
    # strip the schema blocks: figures there mirror visible copy
    visible = re.sub(r'<script type="application/ld\+json">.*?</script>', "", html, flags=re.S)
    visible = re.sub(r"<[^>]+>", " ", visible)

    unknown = []
    for fig, allowed in SOURCES.items():
        if fig not in visible:
            continue
        if fig in OWN_PRICING:
            continue  # first-party pricing, allowed on any page
        linked = any(src in hrefs or Path(src).name in hrefs for src in allowed)
        published = any(fig in (ROOT / src).read_text(encoding="utf-8") for src in allowed)
        if not (linked and published):
            unknown.append(f"{fig} (linked={linked}, in-source={published})")
    check(f"{page}: every dollar figure traces to a linked published source", not unknown, "; ".join(unknown))

    # no invented first-party savings claims
    banned = ["95% time reduction", "30% revenue increase", "hours saved per week", "12 hours per week"]
    hits = [b for b in banned if b.lower() in visible.lower()]
    check(f"{page}: no invented savings claims", not hits, "; ".join(hits))

# ---- 4. RACGP endorsement guard on the accreditation page ------------------------
acc = (ROOT / "accreditation.html").read_text(encoding="utf-8").lower()
check("accreditation.html: no RACGP-endorsement phrasing",
      not re.search(r"(?<!not )endorsed by the racgp", acc)
      and "racgp-approved" not in acc
      and not re.search(r"racgp approved", acc))

print()
if failures:
    print(f"{len(failures)} check(s) FAILED:")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print("All roadmap-page checks passed.")
