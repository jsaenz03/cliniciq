#!/usr/bin/env python3
"""Publish-sanity check for the 19/12/2026 ships: flu vaccine blog post + ADM checklist PDF.

Asserts the wiring is complete and self-consistent. Exits non-zero on the first
broken expectation. Run: python3 -I scripts/check_blog_publish.py
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLU = "blog/flu-vaccine-stock-management-gp-australia.html"
PDF = "downloads/checklists/Free_ADM_Privacy_Checklist.pdf"
checks = []


def check(name, cond, detail=""):
    checks.append((name, bool(cond), detail))


flu = (ROOT / FLU).read_text()

# 1. Flu page: canonical matches file, all four JSON-LD blocks parse
check("flu: canonical matches file", 'href="https://cliniciq.com.au/blog/flu-vaccine-stock-management-gp-australia.html"' in flu)
ld_blocks = re.findall(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', flu, re.S)
check("flu: 4 JSON-LD blocks", len(ld_blocks) == 4, f"found {len(ld_blocks)}")
parsed = 0
types = []
for b in ld_blocks:
    try:
        types.append(json.loads(b).get("@type"))
        parsed += 1
    except json.JSONDecodeError as e:
        check("flu: JSON-LD parse", False, str(e))
check("flu: JSON-LD all parse", parsed == 4, str(types))
check("flu: schema types", types == ["Organization", "BreadcrumbList", "BlogPosting", "FAQPage"], str(types))

# 2. Flu page: broken repo-path link replaced; internal links resolve
check("flu: broken /content/ link gone", "/content/2026-10-12-ciqventory-stock-template.md" not in flu)
check("flu: stock-take checklist link present", "gp-clinic-stock-take-checklist.html" in flu)
check("flu: no pricing claim", re.search(r"\$\d+\s*(/|per)\s*(month|yr|year)", flu) is None)
check("flu: no AIR bulk import claim", "AIR bulk import" not in flu)
for m in re.findall(r'href="((?!https?://|#|mailto:)[^"]+?)(?:[#"][^"]*)?"', flu):
    path = m.split("#")[0]
    if not path.endswith(".html"):
        continue
    # root-absolute (/x.html, the noscript-footer convention) resolves from site root
    target = (ROOT / path.lstrip("/")) if path.startswith("/") else (ROOT / "blog" / path)
    check(f"flu: internal link resolves: {m}", target.resolve().exists())

# 3. blog.html wiring: card + JSON-LD entry
blog = (ROOT / "blog.html").read_text()
check("blog.html: card link", "blog/flu-vaccine-stock-management-gp-australia.html" in blog)
check("blog.html: card date", "19 Dec 26" in blog)
check("blog.html: JSON-LD entry", '"datePublished": "2026-12-19"' in blog)
check("blog.html: card order (flu before pipqboard)", blog.index("flu-vaccine-stock-management") < blog.index("pipqboard-cubiko-comparison"))

# 4. Sitemap: flu URL + downloads lastmod bump; XML well-formed
import xml.etree.ElementTree as ET
sm = (ROOT / "sitemap.xml").read_text()
check("sitemap: well-formed xml", ET.fromstring(sm) is not None)
check("sitemap: flu url", "blog/flu-vaccine-stock-management-gp-australia.html" in sm)
check("sitemap: downloads lastmod bumped", re.search(r"downloads\.html</loc>\s*<lastmod>2026-12-19</lastmod>", sm) is not None)

# 5. llms.txt + llms-full.txt entries
for name in ("llms.txt", "llms-full.txt"):
    txt = (ROOT / name).read_text()
    check(f"{name}: flu entry", "flu-vaccine-stock-management-gp-australia" in txt)
    check(f"{name}: flu entry first in Blog", txt.index("flu-vaccine-stock-management") < txt.index("PipQBoard vs Cubiko"))

# 6. ADM checklist PDF shipped + wired
check("pdf: file exists", (ROOT / PDF).exists(), f"{(ROOT / PDF).stat().st_size} bytes" if (ROOT / PDF).exists() else "")
dl = (ROOT / "downloads.html").read_text()
check("downloads.html: ADM row", "Free_ADM_Privacy_Checklist.pdf" in dl)
check("downloads.html: ADM row above accreditation", dl.index("Free_ADM_Privacy_Checklist.pdf") < dl.index("Free_Accreditation_Checklist.pdf"))
check("downloads.html: reframed IN FORCE wording", "in force since 10 December 2026" in dl)
check("downloads.html: no stale 'publish by 9 December'", "by 9 December" not in dl)
post = (ROOT / "blog/privacy-act-adm-transparency.html").read_text()
check("privacy post: cross-link to PDF", "Free_ADM_Privacy_Checklist.pdf" in post)

# 7. PDF source hygiene: no em-dashes, no stale deadline wording
src = pathlib.Path("/Users/cliniciq/cliniciq-apps/adm-checklist-build/html/adm-privacy-checklist.html")
if src.exists():
    t = src.read_text()
    check("pdf source: no em-dashes", "\u2014" not in t and "&mdash;" not in t)
    check("pdf source: no stale deadline dates", "8 December 2026" not in t and "9 December 2026" not in t)

# 8. Chat SVG path on the new page matches repo canonical
check("flu: chat SVG path canonical", "M20 2H4C2.9 2 2 2.9 2 4V16C2 17.1 2.9 18 4 18H8L12 22L16 18H20C21.1 18 22 17.1 22 16V4C22 2.9 21.1 2 20 2Z" in flu)

failed = [c for c in checks if not c[1]]
for name, ok, detail in checks:
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))
print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")
sys.exit(1 if failed else 0)
