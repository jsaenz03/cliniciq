#!/usr/bin/env python3
"""Publish-sanity check for the 19/12/2026 ships: flu vaccine post, ADM checklist
PDF, cyber security post and Camog FAQ post.

Asserts the wiring is complete and self-consistent. Exits non-zero on the first
broken expectation. Run: python3 -I scripts/check_blog_publish.py
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PDF = "downloads/checklists/Free_ADM_Privacy_Checklist.pdf"

PAGES = {
    "flu": "blog/flu-vaccine-stock-management-gp-australia.html",
    "cyber": "blog/cyber-security-gp-clinics.html",
    "camog": "blog/camog-clinical-photo-documentation-faq.html",
    "nursepod": "blog/nursepod-shared-task-management.html",
}
# new cards in blog.html, in expected newest-first display order after the flu card
CARD_ORDER = ["flu-vaccine-stock-management-gp-australia", "cyber-security-gp-clinics", "camog-clinical-photo-documentation-faq", "nursepod-shared-task-management"]
checks = []


def check(name, cond, detail=""):
    checks.append((name, bool(cond), detail))


# ---------- per-post page checks ----------
for key, rel in PAGES.items():
    slug = pathlib.Path(rel).stem
    page = (ROOT / rel).read_text()
    check(f"{key}: canonical matches file", f'href="https://cliniciq.com.au/{rel}"' in page)
    ld_blocks = re.findall(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', page, re.S)
    check(f"{key}: 4 JSON-LD blocks", len(ld_blocks) == 4, f"found {len(ld_blocks)}")
    types = []
    for b in ld_blocks:
        try:
            types.append(json.loads(b).get("@type"))
        except json.JSONDecodeError as e:
            check(f"{key}: JSON-LD parse", False, str(e))
    check(f"{key}: schema types", types == ["Organization", "BreadcrumbList", "BlogPosting", "FAQPage"], str(types))
    check(f"{key}: datePublished 2026-12-19", '"datePublished": "2026-12-19"' in page)
    for artefact in ("DRAFT", "notes_for_reviewer", "EDITORIAL BLOCK", "PUBLISH-DAY", "status:"):
        check(f"{key}: no '{artefact}' artefact", artefact not in page)
    # internal links resolve (root-absolute resolve from site root)
    for m in re.findall(r'href="((?!https?://|#|mailto:)[^"]+?)(?:[#"][^"]*)?"', page):
        path = m.split("#")[0]
        if not path.endswith(".html"):
            continue
        target = (ROOT / path.lstrip("/")) if path.startswith("/") else (ROOT / "blog" / path)
        check(f"{key}: internal link resolves: {m}", target.resolve().exists())

for key, rel in PAGES.items():
    _m = re.search(r'<meta name="description" content="([^"]+)"', (ROOT / rel).read_text())
    check(f"{key}: meta description <= 165 chars", _m is not None and len(_m.group(1)) <= 165, str(len(_m.group(1)) if _m else "missing"))

flu = (ROOT / PAGES["flu"]).read_text()
cyber = (ROOT / PAGES["cyber"]).read_text()
camog = (ROOT / PAGES["camog"]).read_text()
nursepod = (ROOT / PAGES["nursepod"]).read_text()

# ---------- flu specifics ----------
check("flu: broken /content/ link gone", "/content/2026-10-12-ciqventory-stock-template.md" not in flu)
check("flu: stock-take checklist link present", "gp-clinic-stock-take-checklist.html" in flu)
check("flu: no pricing claim", re.search(r"\$\d+\s*(/|per)\s*(month|yr|year)", flu) is None)
check("flu: no AIR bulk import claim", "AIR bulk import" not in flu)
check("flu: chat SVG path canonical", "M20 2H4C2.9 2 2 2.9 2 4V16C2 17.1 2.9 18 4 18H8L12 22L16 18H20C21.1 18 22 17.1 22 16V4C22 2.9 21.1 2 20 2Z" in flu)

# ---------- cyber specifics ----------
ld_cyber = {}
for b in re.findall(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', cyber, re.S):
    d = json.loads(b)
    ld_cyber[d["@type"]] = d
faq_cyber = ld_cyber["FAQPage"]
check("cyber: 4 FAQs in schema", len(faq_cyber["mainEntity"]) == 4)
check("cyber: OAIC numbers present", all(s in cyber for s in ("149 notifications", "667 notifications", "22.3%")))
check("cyber: vendor stats excluded", "$900" not in cyber and "80.9%" not in cyber)
check("cyber: no fear claim", "you will be breached" not in cyber.lower())
check("cyber: incident framed as alleged", "alleged" in cyber and "allegations remain exactly that" in cyber)
check("cyber: C4 and F8 criteria cited", "C4" in cyber and "F8" in cyber)

# ---------- camog specifics ----------
ld_camog = {}
for b in re.findall(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', camog, re.S):
    d = json.loads(b)
    ld_camog[d["@type"]] = d
faq_camog = ld_camog["FAQPage"]
check("camog: 11 FAQs in schema", len(faq_camog["mainEntity"]) == 11, f"got {len(faq_camog['mainEntity'])}")
check("camog: pricing matches product page claims", all(s in camog for s in ("A$179", "A$399", "A$799")))
check("camog: store link present", "apps.microsoft.com/detail/9p26qn81hw16" in camog)
check("camog: no-accreditation-guarantee line", "guarantees an accreditation outcome" in camog)
check("camog: mac direct download claim", "direct download" in camog)
check("camog: no unauthorised AI claims", "AI processing of images" in camog and "no AI processing" in camog.lower() or "no AI processing of images" in camog)
check("camog: chat SVG path canonical", "M20 2H4C2.9 2 2 2.9 2 4V16C2 17.1 2.9 18 4 18H8L12 22L16 18H20C21.1 18 22 17.1 22 16V4C22 2.9 21.1 2 20 2Z" in camog)

# ---------- blog.html wiring ----------
blog = (ROOT / "blog.html").read_text()
for slug in CARD_ORDER:
    check(f"blog.html: card link {slug}", f"blog/{slug}.html" in blog)
    check(f"blog.html: JSON-LD entry {slug}", slug in blog)
# order by the card COMMENT markers (they only exist in the cards region, unlike slugs
# which also appear in the JSON-LD array at the top of the file)
comment_positions = [blog.index(f"<!-- New post - {slug} -->") for slug in CARD_ORDER]
check("blog.html: card order flu->cyber->camog", comment_positions == sorted(comment_positions), str(comment_positions))
check("blog.html: four 19 Dec 26 cards", blog.count("19 Dec 26") >= 4)

# ---------- sitemap ----------
import xml.etree.ElementTree as ET
sm = (ROOT / "sitemap.xml").read_text()
check("sitemap: well-formed xml", ET.fromstring(sm) is not None)
for slug in CARD_ORDER:
    check(f"sitemap: {slug} url", slug in sm)
check("sitemap: downloads lastmod bumped", re.search(r"downloads\.html</loc>\s*<lastmod>2026-12-19</lastmod>", sm) is not None)

# ---------- llms.txt / llms-full.txt ----------
for name in ("llms.txt", "llms-full.txt"):
    txt = (ROOT / name).read_text()
    check(f"{name}: cyber entry", "cyber-security-gp-clinics" in txt)
    check(f"{name}: camog entry", "camog-clinical-photo-documentation-faq" in txt)
    idx_cyber, idx_camog, idx_nur, idx_flu, idx_pip = (txt.index("cyber-security-gp-clinics"), txt.index("camog-clinical-photo-documentation-faq"), txt.index("nursepod-shared-task-management"), txt.index("flu-vaccine-stock-management"), txt.index("PipQBoard vs Cubiko"))
    check(f"{name}: Blog order cyber->camog->nursepod->flu->older", idx_cyber < idx_camog < idx_nur < idx_flu < idx_pip)

# ---------- nursepod specifics ----------
ld_nur = {}
for b in re.findall(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', nursepod, re.S):
    d = json.loads(b)
    ld_nur[d["@type"]] = d
faq_nur = ld_nur["FAQPage"]
check("nursepod: 5 FAQs in schema", len(faq_nur["mainEntity"]) == 5, f"got {len(faq_nur['mainEntity'])}")
check("nursepod: verified features present", all(k in nursepod for k in ("shared team calendar", "policy register", "CPD", "Narsy")))
body_nur = nursepod.split('<div class="article-body">')[1].split('</div><!-- /.article-body -->')[0]
check("nursepod: unverified integrations absent in body", "cIQventory" not in body_nur and "Docsert" not in body_nur)
check("nursepod: no wrong edition month", "July 2026" not in body_nur)
check("nursepod: pricing matches product page", "$39 per month per organisation" in nursepod and "300 tasks" in nursepod)
check("nursepod: no-waitlist claim", "no waitlist form" in nursepod)
check("nursepod: app URL present", "nursepod3.jsaenz.au" in nursepod)

# ---------- ADM checklist PDF ----------
check("pdf: file exists", (ROOT / PDF).exists())
dl = (ROOT / "downloads.html").read_text()
check("downloads.html: ADM row", "Free_ADM_Privacy_Checklist.pdf" in dl)
check("downloads.html: ADM row above accreditation", dl.index("Free_ADM_Privacy_Checklist.pdf") < dl.index("Free_Accreditation_Checklist.pdf"))
check("downloads.html: reframed IN FORCE wording", "in force since 10 December 2026" in dl)
check("downloads.html: no stale 'publish by 9 December'", "by 9 December" not in dl)
check("downloads.html: printable (not one-page) wording", "printable checklist" in dl and "one-page checklist" not in dl)
post = (ROOT / "blog/privacy-act-adm-transparency.html").read_text()
check("privacy post: cross-link to PDF", "Free_ADM_Privacy_Checklist.pdf" in post)
src = pathlib.Path("/Users/cliniciq/cliniciq-apps/adm-checklist-build/html/adm-privacy-checklist.html")
if src.exists():
    t = src.read_text()
    check("pdf source: no em-dashes", "\u2014" not in t and "&mdash;" not in t)
    check("pdf source: no stale deadline dates", "8 December 2026" not in t and "9 December 2026" not in t)

failed = [c for c in checks if not c[1]]
for name, ok, detail in checks:
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))
print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")
sys.exit(1 if failed else 0)
