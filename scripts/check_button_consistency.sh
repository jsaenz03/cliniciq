#!/usr/bin/env bash
# Button consistency check for the ClinicIQ site.
# Verifies every text button renders in one of the defined tiers:
#   standard CTA : 58px tall, padding 14x28 (desktop) | 48px, 12x20 (<=640px)
#   compact      : 44px tall, padding 10x20 (filter chips + download buttons)
#   nav pill     : 48px tall, padding 6x20, radius 8px
# Uses agent-browser (headless Chrome via CDP) against a throwaway local server.
# Usage: bash scripts/check_button_consistency.sh
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT=8973
SESSION=btncheck-$$
NODE=$(command -v node)
AB=agent-browser

# --- serve the site ---
python3 -m http.server $PORT --bind 127.0.0.1 --directory "$ROOT" >/dev/null 2>&1 &
SRV_PID=$!
trap 'kill $SRV_PID 2>/dev/null; $AB close --session $SESSION >/dev/null 2>&1' EXIT
sleep 1

PAGES="index about accreditation automations blog booking calculators camog ciqventory contact docsert downloads downloads/checklists downloads/templates faq glossary nursepod pipqi practice-income organised-clinic privacy-policy security sources-methodology terms-of-service websites 404 blog/pipqboard-cubiko-comparison blog/vaccine-cold-chain-checklist"
MOBILE_PAGES="index downloads blog contact automations"

$AB set viewport 1440 900 --session $SESSION >/dev/null

collect() { # $1=outfile
  $AB eval --stdin --json --session $SESSION <<'JS' > "$1" 2>/dev/null
(() => {
  const SEL = 'a.btn, button.btn, input[type="submit"].btn, button[type="submit"], .nav-cta, .filter-btn, .download-btn, .practice-cta, .load-map-btn, .calculate-btn';
  const out = [];
  for (const el of document.querySelectorAll(SEL)) {
    if (!el.offsetWidth || !el.offsetHeight) continue;
    const text = (el.innerText || '').trim().replace(/\s+/g, ' ');
    if (!text) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    out.push({ cls: (el.className + '').trim(), h: el.offsetHeight, w: el.offsetWidth,
      pad: cs.paddingTop + ' ' + cs.paddingLeft, radius: cs.borderRadius });
  }
  return JSON.stringify({ vw: innerWidth, buttons: out });
})();
JS
}

fail=0
check() { # $1=outfile $2=label
  python3 - "$1" "$2" <<'PY' || fail=1
import json, sys
path, label = sys.argv[1], sys.argv[2]
d = json.load(open(path))
r = d.get('data', {}).get('result')
r = json.loads(r) if isinstance(r, str) else r
vw, buttons = r['vw'], r['buttons']
mobile = vw <= 640
std_pad, std_h = ('12px 20px', 48) if mobile else ('14px 28px', 58)
bad = []
for b in buttons:
    cls = b['cls']
    if any(t in cls for t in ('nav-cta',)):
        if b['h'] != 48 or b['radius'] != '8px':
            bad.append(f"nav {b['h']}px r={b['radius']} [{cls}]")
        continue
    if 'filter-btn' in cls or 'download-btn' in cls:
        if b['h'] != 44 or b['pad'] != '10px 20px':
            bad.append(f"compact {b['h']}px pad={b['pad']} [{cls}]")
        continue
    if b['pad'] != std_pad or b['h'] != std_h:
        bad.append(f"standard {b['h']}px pad={b['pad']} [{cls}]")
if bad:
    print(f"FAIL {label} ({len(bad)} of {len(buttons)} buttons off-spec):")
    for x in bad[:12]:
        print("   ", x)
else:
    print(f"PASS {label}: {len(buttons)} buttons on-spec")
PY
}

for p in $PAGES; do
  $AB open "http://127.0.0.1:$PORT/$p.html" --session $SESSION >/dev/null 2>&1
  $AB wait 1000 --session $SESSION >/dev/null 2>&1
  collect /tmp/btncheck.json
  check /tmp/btncheck.json "desktop $p"
done

$AB set viewport 390 844 --session $SESSION >/dev/null
for p in $MOBILE_PAGES; do
  $AB open "http://127.0.0.1:$PORT/$p.html" --session $SESSION >/dev/null 2>&1
  $AB wait 1000 --session $SESSION >/dev/null 2>&1
  collect /tmp/btncheck.json
  check /tmp/btncheck.json "mobile  $p"
done

if [ "$fail" = "0" ]; then echo "ALL CHECKS PASS"; else echo "CHECKS FAILED"; exit 1; fi
