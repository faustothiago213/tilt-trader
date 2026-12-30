"""Render the manager write-up (exported from the Claude Doc as Markdown) as a PDF in the same style as REPORT.pdf.

    python scripts/make_writeup.py <exported.md>      -> reports/TILT_writeup.md + reports/TILT_writeup.pdf
"""
import os, re, sys, subprocess
import markdown

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INK, MUTED, GRID = "#17212b", "#5b6977", "#dde3e9"

src = open(sys.argv[1]).read()
# byline "Dec 30, 2026 · @Thiago" -> "Thiago Fausto · December 30, 2026"
MONTHS = dict(Jan="January", Feb="February", Mar="March", Apr="April", May="May", Jun="June", Jul="July",
              Aug="August", Sep="September", Oct="October", Nov="November", Dec="December")
src, n = re.subn(r"^(\w{3}) (\d{1,2}), (\d{4}) · @Thiago\s*$", lambda m: f"Thiago Fausto · {MONTHS[m[1]]} {m[2]}, {m[3]}", src, count=1, flags=re.M)
if n != 1:
    raise SystemExit("byline not found")
# the doc's pictures come out of the export as "*Image: <alt text>*" lines; put the report's figures back in their place
FIGS = [("Forward test equity", "figures/equity_forward.png"), ("Backtest equity", "figures/equity_backtest.png"),
        ("six-month period", "figures/history.png"), ("What it learned", "figures/learning.png")]
lines = []
for l in src.splitlines():
    if l.startswith("*Image: "):
        alt = l[len("*Image: "):].rstrip("*")
        fig = next((f for key, f in FIGS if key in alt), None)
        if fig is None:
            raise SystemExit(f"no figure for picture: {alt}")
        l = f"![{alt}]({fig})"
    lines.append(l)
src = "\n".join(lines)
src = src.replace("; attached at the end of this doc.", "; sent with this write-up as TILT_report.pdf.")
src = "\n".join(l for l in src.splitlines() if not l.startswith("Full report: TILT"))
open(os.path.join(ROOT, "reports", "TILT_writeup.md"), "w").write(src)

body = markdown.markdown(src, extensions=["tables", "fenced_code"])
# keep short tables on one page (long ones may still break between rows)
body = re.sub(r"<table>.*?</table>", lambda m: m.group(0).replace("<table>", '<table style="break-inside: avoid">', 1)
              if re.search(r"<th>(Metric|Habit|Setting|Result)</th>", m.group(0)) else m.group(0), body, flags=re.S)
html = f"""<!doctype html><html><head><meta charset="utf-8"><title>TILT write-up</title><style>
@page {{ size: Letter; margin: 14mm 15mm; }}
body {{ font-family: Inter, system-ui, sans-serif; color: {INK}; font-size: 10pt; line-height: 1.4; }}
h1 {{ font-size: 21pt; margin: 0 0 6px; }} h2 {{ font-size: 13.5pt; margin: 16px 0 6px; border-bottom: 1px solid {GRID}; padding-bottom: 3px; }}
h1 + p {{ color: {MUTED}; margin-top: 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.3pt; margin: 4px 0 8px; }}
th, td {{ border-bottom: 1px solid {GRID}; padding: 2px 5px; text-align: left; vertical-align: top; }}
th {{ color: {MUTED}; font-weight: 600; }}
img {{ width: 100%; margin: 4px 0 8px; }} code {{ font-family: "DejaVu Sans Mono", monospace; font-size: 8.5pt; }}
tr, img {{ page-break-inside: avoid; }} h2 {{ page-break-after: avoid; break-after: avoid; }}
p:has(+ table), p:not(:has(img)):has(+ p > img), p:has(+ ul), p:has(+ ol) {{ break-after: avoid; }}
img {{ max-height: 2.15in; object-fit: contain; }}
a {{ color: #3c6fb0; }} </style></head><body>{body}</body></html>"""
hp = os.path.join(ROOT, "reports", "TILT_writeup.html")
open(hp, "w").write(html)
out = os.path.join(ROOT, "reports", "TILT_writeup.pdf")
js = f"""const {{ chromium }} = require('playwright');
(async () => {{ const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://{hp}'); await p.waitForTimeout(500);
  await p.pdf({{ path: '{out}', format: 'Letter', printBackground: true }});
  await b.close(); }})();"""
jf = os.path.join(ROOT, "reports", ".writeup.js"); open(jf, "w").write(js)
subprocess.run(["node", jf], check=True); os.remove(jf); os.remove(hp)
print("wrote", out)
