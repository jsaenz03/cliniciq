#!/usr/bin/env python3
"""Unified-footer drift check.

The site footer lives in ONE place: the FOOTER_HTML template in script.js
("UNIFIED SITE FOOTER" section). Every page carries only:

    <div id="site-footer"></div>   <- JS injects the real footer here
    <noscript> ... legal links ... </noscript>

This check fails when:
  - a site page is missing the mount / noscript fallback
  - a page still has a hard-coded <footer class="footer"> outside <noscript>
  - script.js / styles.css cache-bust versions have drifted apart across pages
  - a footer template link points to a file or #anchor that doesn't exist
  - the noscript (c) year is not the current year (bump it each January)

Run:  python3 scripts/check_footer.py
"""
import datetime
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_V = "2.6"
STYLES_V = "4.0"
SKIP_DIRS = {"videos", "scripts", "node_modules", ".zcode", ".git"}

site_pages = sorted(
    p for p in ROOT.rglob("*.html")
    if not any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts)
    and not p.name.startswith("_")
)

failures = []


def fail(page, msg):
    failures.append(f"{page.relative_to(ROOT)}: {msg}")


def check_link_targets(template_html):
    """Every href in the JS footer template must resolve to a real file + anchor."""
    for href in re.findall(r'href="([^"]+)"', template_html):
        path_part, _, anchor = href.partition("#")
        # "/#anchor" means the homepage
        target = ROOT / (path_part.lstrip("/") or "index.html")
        if not target.is_file():
            failures.append(f"script.js footer template: link target missing: {href}")
            continue
        if anchor:
            page_html = target.read_text(encoding="utf-8")
            if f'id="{anchor}"' not in page_html:
                failures.append(f"script.js footer template: #{anchor} not found in {target.name}")


# --- script.js: extract the footer template and its hrefs ---
script_js = (ROOT / "script.js").read_text(encoding="utf-8")
m = re.search(r"UNIFIED SITE FOOTER[\s\S]*?`([\s\S]*?)`", script_js)
if not m:
    failures.append("script.js: UNIFIED SITE FOOTER template block not found")
else:
    check_link_targets(m.group(1))

# --- per-page structural checks ---
for page in site_pages:
    html = page.read_text(encoding="utf-8")

    mount_count = html.count('<div id="site-footer"></div>')
    if mount_count != 1:
        fail(page, f"expected exactly 1 site-footer mount, found {mount_count}")
        continue

    noscripts = re.findall(r"<noscript>([\s\S]*?)</noscript>", html)
    if len(noscripts) != 1 or "footer-legal" not in noscripts[0]:
        fail(page, "expected exactly 1 <noscript> block with the footer-legal fallback")
        continue

    year = str(datetime.date.today().year)
    if f"&copy; {year}" not in noscripts[0]:
        fail(page, f"noscript fallback (c) year is not current ({year}) — bump it each January")

    noscript_spans = [mm.span() for mm in re.finditer(r"<noscript>[\s\S]*?</noscript>", html)]
    for mm in re.finditer(r'<footer class="footer">', html):
        if not any(a <= mm.start() < b for a, b in noscript_spans):
            fail(page, "hard-coded <footer class=\"footer\"> found outside <noscript> — edit script.js instead")

    if not re.search(r'(?:\.\./)?script\.js\?v=' + re.escape(SCRIPT_V) + r'"', html):
        fail(page, f"script.js tag is not ?v={SCRIPT_V}")

    for css_v in re.findall(r"styles\.css\?v=([\w.\-]+)", html):
        if css_v != STYLES_V:
            fail(page, f"styles.css version ?v={css_v} drifted (expected ?v={STYLES_V})")

# --- version unification across the repo ---
versions = set(re.findall(r"script\.js\?v=([\d.]+)", script_js))
for page in site_pages:
    versions |= set(re.findall(r"script\.js\?v=([\d.]+)", page.read_text(encoding="utf-8")))
if len(versions) > 1:
    failures.append(f"script.js cache-bust versions drifted across pages: {sorted(versions)} (expected only {SCRIPT_V})")

print(f"Scanned {len(site_pages)} pages")
if failures:
    print(f"FAIL — {len(failures)} problem(s):")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print("PASS — unified footer consistent on all pages")
