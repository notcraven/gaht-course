"""Site checks: links, script errors, sideways scrolling, and axe (WCAG 2.2 AA plus best practices)
in dark, light, quiet, focus and largest-text modes, at desktop and phone widths.
Run `python build.py`, serve _site on port 8765, then run this.
Needs playwright and `npm install --prefix /tmp axe-core@4`."""
import re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT = Path(__file__).resolve().parents[2] / "_site"; U = "http://localhost:8765/"
pages = [p.relative_to(OUT).as_posix() for p in sorted(OUT.rglob("*.html"))]
if "--only" in sys.argv:       # e.g. "check.py dark --only atlas/rage"
    i = sys.argv.index("--only"); pages = [p for p in pages if any(p.startswith(x) for x in sys.argv[i + 1:])]; del sys.argv[i:]
bad = []
for p in pages:
    for h in re.findall(r'(?:href|src)="([^"#?]+)', (OUT / p).read_text()):
        if re.match(r"https?:|mailto:|tel:", h) or p == "404.html": continue
        if not ((OUT / p).parent / h).resolve().exists(): bad.append((p, h))
print("broken links:", bad)
axe = open("/tmp/node_modules/axe-core/axe.min.js").read()
modes = {"dark": {}, "light": {"theme": "light"}, "quiet-xl-light": {"theme": "light", "quiet": "on", "size": "xl", "spacing": "xl"}, "focus": {"focus": "on"}, "quiet": {"quiet": "on"}}
if len(sys.argv) > 1: modes = {k: modes[k] for k in sys.argv[1:]}   # e.g. "check.py dark light", to split a long run
with sync_playwright() as pw:
    b = pw.chromium.launch(); n = 0; errs = []
    for name, rs in modes.items():
        for w in ((1280, 390) if name in ("dark", "light", "quiet-xl-light") else (1280,)):
            c = b.new_context(viewport={"width": w, "height": 900}); pg = c.new_page()
            pg.on("pageerror", lambda e: errs.append((pg.url, str(e))))
            pg.goto(U); pg.evaluate("r=>{localStorage.setItem('sn-reading',JSON.stringify(r));localStorage.setItem('sn-view','\"all\"')}", rs)
            for p in pages:
                pg.goto(U + p); pg.add_script_tag(content=axe)
                v = pg.evaluate("axe.run({runOnly:['wcag2a','wcag2aa','wcag21aa','wcag22aa','best-practice']}).then(r=>r.violations.map(v=>[v.id,v.nodes.length,v.nodes[0].target.join(' '),v.nodes[0].failureSummary.slice(0,230)]))")
                over = pg.evaluate("document.documentElement.scrollWidth-innerWidth")
                if over > 0: print("overflow", name, w, p, over); n += 1
                for x in v: print(name, w, p, x); n += 1
            c.close()
    print("violations:", n, "script errors:", errs)
    b.close()
