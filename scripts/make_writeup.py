"""Render the manager write-up (exported from the Claude Doc as Markdown) as a PDF in the same style as REPORT.pdf.

    python scripts/make_writeup.py <exported.md>      -> reports/TILT_writeup.md + reports/TILT_writeup.pdf
"""
import os, sys, subprocess
import markdown

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INK, MUTED, GRID = "#17212b", "#5b6977", "#dde3e9"

src = open(sys.argv[1]).read()
src = src.replace("Dec 27, 2026 · @Thiago", "Thiago Fausto · December 27, 2026")
src = src.replace("*Image: Forward test equity: emotional agent vs disciplined twin*", "![Forward test equity](figures/equity_forward.png)")
src = src.replace("*Image: Backtest equity: emotional agent vs disciplined twin*", "![Backtest equity](figures/equity_backtest.png)")
src = src.replace("7 pages with every figure and the decision log of the worst week; attached at the end of this doc.",
                  "REPORT.pdf, sent with this write-up: every figure and the decision log of the worst week.")
src = "\n".join(l for l in src.splitlines() if not l.startswith("Full report: TILT"))
open(os.path.join(ROOT, "reports", "TILT_writeup.md"), "w").write(src)

body = markdown.markdown(src, extensions=["tables", "fenced_code"])
html = f"""<!doctype html><html><head><meta charset="utf-8"><title>TILT write-up</title><style>
@page {{ size: Letter; margin: 16mm 15mm; }}
body {{ font-family: Inter, system-ui, sans-serif; color: {INK}; font-size: 10.2pt; line-height: 1.45; }}
h1 {{ font-size: 21pt; margin: 0 0 6px; }} h2 {{ font-size: 13.5pt; margin: 20px 0 6px; border-bottom: 1px solid {GRID}; padding-bottom: 3px; }}
h1 + p {{ color: {MUTED}; margin-top: 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.6pt; margin: 6px 0 10px; }}
th, td {{ border-bottom: 1px solid {GRID}; padding: 3px 5px; text-align: left; vertical-align: top; }}
th {{ color: {MUTED}; font-weight: 600; }}
img {{ width: 100%; margin: 4px 0 8px; }} code {{ font-family: "DejaVu Sans Mono", monospace; font-size: 8.5pt; }}
tr, img {{ page-break-inside: avoid; }} h2 {{ page-break-after: avoid; }}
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
