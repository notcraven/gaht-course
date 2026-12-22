"""Build the site search index from the finished HTML in _site/ (standard library only)."""
import html, json, re
from pathlib import Path

DROP = re.compile(r"<(script|style|svg|button|nav|template|select)\b.*?</\1>", re.S | re.I)


def text(s):
    s = re.sub(r"<(input|textarea)\b[^>]*>", " ", DROP.sub(" ", s))
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def first(rx, s, default=""):
    m = re.search(rx, s, re.S)
    return text(m.group(1)) if m else default


def build(site: Path, titles):
    out = []
    pages = sorted(site.glob("modules/*/*.html")) + \
        [site / f"{n}.html" for n in ("before-you-begin", "support", "ask", "sources", "accessibility")]
    for p in pages:
        t = p.read_text(encoding="utf-8")
        if 'class="card soon"' in t:
            continue
        rel = p.relative_to(site).as_posix()
        main = re.search(r"<main\b[^>]*>(.*)</main>", t, re.S).group(1)
        h1 = first(r"<h1[^>]*>(.*?)</h1>", main)
        where = f"Module {int(p.parent.name)}: {titles[int(p.parent.name)]}" if rel.startswith("modules/") else "About the course"
        secs = re.split(r'(?=<section [^>]*class="screen")', main.split("</article>")[0])
        if len(secs) > 1:
            for s in secs[1:]:
                n = re.search(r'data-screen="(\d+)"', s).group(1)
                h = first(r"<h2[^>]*>(.*?)</h2>", s, h1)
                out.append(dict(t=f"{h1}: {h}", w=where, u=f"{rel}#s{n}", x=text(s)))
        else:
            out.append(dict(t=h1, w=where, u=rel, x=text(main)))
    (site / "assets/js/search-index.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(out)
