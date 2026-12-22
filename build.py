"""Build the Settling In course into _site/.

    python build.py            # build
    python build.py --serve    # build, then serve at http://localhost:8000

Content lives in content/. Every link in the output is relative.
"""
import json, re, shutil, sys
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "tools"))
import narration  # noqa: E402
import screens  # noqa: E402
import search_index  # noqa: E402

screens.MIN_WORDS = 26          # these lessons are short, so each heading gets its own screen
CONTENT, OUT = ROOT / "content", ROOT / "_site"
SITE_URL = "https://gaht.creativemodecounseling.com/"
HIDE_FROM_SEARCH = True         # set to False when Cort is ready for search engines
SHOW_AUTHOR_LINK = False        # off until Cort asks for it

env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]),
                  trim_blocks=True, lstrip_blocks=True)
env.globals["show_author_link"] = SHOW_AUTHOR_LINK
MD_EXT = ["tables", "admonition", "attr_list", "md_in_html", "sane_lists", "toc"]
NARRATION = {}
LISTEN = {"lesson.html": "[data-screen]", "module_index.html": "[data-listen-read]", "page.html": "[data-listen-read]"}
DESCRIPTIONS = {
    "index.html": "A self-paced course for trans and nonbinary adults on hormones: how feelings and bodies can change, and what helps while you get used to it.",
    "support.html": "Crisis lines you can call, text, or chat with, including one run by trans people.",
}

# small notebooks inside lessons; entries are kept in the browser as sn-log-<key> and shown on My notes
LOGS = {
    "patterns": dict(title="My patterns", add="Add this note", intro="Add one now if something comes to mind, or come back later. Only the first box is needed.",
                     fields=[("a", "What I noticed", "snappy all morning, cried at an ad"), ("b", "When", "Tuesday, day before my shot"), ("c", "What else was going on", "bad sleep, work, family")]),
    "hair": dict(title="My hair plans", add="Add this plan", intro="Only the first box is needed. You can add more than one.",
                 fields=[("a", "The moment", "a windy day, a cousin’s wedding"), ("b", "What I’ll bring or set up", "clips, a cap, an exit"), ("c", "What I’ll say", "")]),
    "joys": dict(title="My good moments", add="Add this moment", intro="Add one now, or whenever one turns up. Only the first box is needed.",
                 fields=[("a", "What happened", "the barista got my name right"), ("b", "How it felt, in any words", "taller, fizzy, quiet"), ("c", "What I’d like to remember", "")]),
    "people": dict(title="My words", add="Add these words", intro="Only the first box is needed. You can add more than one.",
                   fields=[("a", "What I want to say", ""), ("b", "Who it’s for, or when", "my uncle, the front desk"), ("c", "What I’ll do if it goes badly", "")]),
}


def md(text):
    return markdown.markdown(text, extensions=MD_EXT, extension_configs={"toc": {"toc_depth": "2-3"}})


def inline(text):
    return re.sub(r"^<p>(.*)</p>$", r"\1", markdown.markdown(text).strip(), flags=re.S)


def reading(text):
    n = len(text.split())
    lo, hi = max(1, round(n / 220)), max(2, round(n / 130))
    return f"{lo} to {hi}"


def render(template, rel, **ctx):
    ctx.setdefault("root", "../" * rel.count("/"))
    ctx.setdefault("page_url", SITE_URL + ("" if rel == "index.html" else rel))
    ctx.setdefault("description", DESCRIPTIONS.get(rel))
    ctx.setdefault("noindex", HIDE_FROM_SEARCH or rel in ("404.html", "search.html") or template == "stub.html")
    html = env.get_template(template).render(**ctx)
    if template in LISTEN:
        html, need = narration.annotate(html, LISTEN[template])
        NARRATION.update(need)
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(html, encoding="utf-8")


def evidence(text, root):
    """[[ref:n]] links to the Sources page."""
    text = re.sub(r"\{([te]): (.+?)\}", r'<span class="only-\1">\2</span>', text)   # {t: only on testosterone} {e: only on estrogen}
    return re.sub(r"\s*\[\[ref:(\d+)\]\]", rf'<a class="ref" href="{root}sources.html#ref-\1" aria-label="Source \1">[\1]</a>', text)


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    shutil.copy(ROOT / "assets/img/favicon.ico", OUT / "favicon.ico")
    (OUT / ".nojekyll").write_text("")
    cur = yaml.safe_load((CONTENT / "curriculum.yml").read_text(encoding="utf-8"))
    env.globals.update(site=cur["site"], parts=cur["parts"])
    modules = []
    for part in cur["parts"]:
        for m in part["modules"]:
            m.update(part=part, slug=f"{m['number']:02d}")
            modules.append(m)

    private = env.get_template("_private.html").render()
    refs = yaml.safe_load((CONTENT / "pages/references.yml").read_text(encoding="utf-8"))
    sources = "<p>These are the studies and public health pages this course points to.</p><ol class='sources'>" + "".join(
        f'<li id="ref-{r["id"]}" value="{r["id"]}">{inline(r["text"])} <a href="{r["url"]}">Open source {r["id"]}</a></li>' for r in refs) + "</ol>"
    for slug, title, pid in (("before-you-begin", "Before you begin", "about"), ("support", "Support right now", "support"),
                             ("ask", "Ask your prescriber", "ask"), ("accessibility", "Accessibility statement", "accessibility"), ("sources", "Sources", "sources")):
        body = sources if slug == "sources" else md((CONTENT / f"pages/{slug}.md").read_text(encoding="utf-8")).replace("<p>[[private]]</p>", private)
        render("page.html", f"{slug}.html", title=title, kicker=None, page_id=pid, body=body,
               next_link=dict(href="modules/01/index.html", label="Module 1: When Feelings Change Shape") if pid == "about" else None)
    render("mynotes.html", "my-notes.html", page_id="map")

    # modules
    live = [m for m in modules if m.get("live")]
    for a, b in zip(live, live[1:]):
        a["next_live"] = b
    macros = {f"[[log:{k}]]": env.get_template("_log.html").render(k=k, log=v) for k, v in LOGS.items()}

    def fill(chunk):
        h = md(evidence(chunk, "../../"))
        for k, v in macros.items():
            h = h.replace(f"<p>{k}</p>", v)
        assert "[[" not in h, chunk[:80]
        return h
    for m in modules:
        base, mdir = f"modules/{m['slug']}/", CONTENT / "modules" / m["slug"]
        if not m.get("live"):
            render("stub.html", base + "index.html", m=m, page_id="modules")
            continue
        d = yaml.safe_load((mdir / "module.yml").read_text(encoding="utf-8"))
        steps = [dict(slug="index", title="Overview", kind="overview")]
        for i, les in enumerate(d["lessons"], 1):
            text = (mdir / f"{les['slug']}.md").read_text(encoding="utf-8")
            les.update(n=i, minutes=reading(re.sub(r"\[\[[^\]]*\]\]|<[^>]+>", " ", text)), screens=[])
            for k, chunk in enumerate([text] if les.get("one_screen") else screens.split_screens(text), 1):
                h = re.findall(r"(?m)^#{2,3} (.+)$", chunk)
                les["screens"].append(dict(n=k, title=inline(h[0]) if h else les["title"], minutes=max(1, round(len(chunk.split()) / 150)),
                                           html=fill(chunk)))
            steps.append(dict(slug=les["slug"], title=les["title"], kind="lesson", n=i))
        steps += [dict(slug="practice", title=d["practice"]["title"], kind="practice"),
                  dict(slug="wrap-up", title="Reflect and wrap up", kind="wrap")]
        for i, s in enumerate(steps):
            s.update(prev=steps[i - 1] if i else None, next=steps[i + 1] if i + 1 < len(steps) else None)
        for g in d["practice"].get("groups", []):
            labels = g.get("options") or d["practice"].get("options") or ["Sounds like me", "Sometimes", "Not me", "Not sure"]
            # the first two choices go on My notes; with combine, everything except "Not sure" does
            g["opts"] = [dict(v=v, label=l, head=(g["combine"] if g.get("combine") and i < 3 else l if not g.get("combine") and i < 2 else ""))
                         for i, (v, l) in enumerate(zip(("yes", "some", "no", "unsure"), labels))]
        up = d["updated"]
        ctx = dict(m=m, data=d, steps=steps, page_id="modules", mkey=m["slug"])
        render("module_index.html", base + "index.html", step=steps[0], updated=up, updated_text=f"{up:%B} {up.day}, {up.year}", **ctx)
        for les, s in zip(d["lessons"], steps[1:]):
            render("lesson.html", base + f"{les['slug']}.html", step=s, les=les, **ctx)
        render("practice.html", base + "practice.html", step=steps[-2], **ctx)
        render("wrapup.html", base + "wrap-up.html", step=steps[-1], closing_html=md(d["closing"]), **ctx)
        m["qs"] = [[f"pause{les['n']}", les["pause"]] for les in d["lessons"]] + [[str(i), q] for i, q in enumerate(d["reflection"]["questions"], 1)]
        m["steps"] = [f"{m['slug']}/{s['slug']}" for s in steps[1:]]
        m["order"] = d.get("order", {})
        slugs = sorted(les["slug"] for les in d["lessons"])
        for p, o in m["order"].items():
            assert len(set(o)) == len(o) and set(o) <= set(slugs), f"Module {m['number']}: order for path {p} lists a lesson twice or one that doesn't exist"   # a lesson left out is hidden on that path
        m["titles"] = {f"{m['slug']}/{s['slug']}": (f"Lesson {m['number']}.{s['n']}: " if s["kind"] == "lesson" else "") + s["title"] for s in steps[1:]}
    live = [m for m in modules if m.get("live")]
    ready = [m["number"] for m in live]
    render("home.html", "index.html", page_id="home", door=None, ready=ready)
    for door in yaml.safe_load((CONTENT / "pages/doors.yml").read_text(encoding="utf-8")):
        render("home.html", door["slug"] + ".html", page_id="home", door=door, ready=ready, description=door["description"])
    render("progress.html", "progress.html", page_id="progress", live_modules=live)
    render("search.html", "search.html", page_id="search")
    render("404.html", "404.html", page_id="404", root="/")

    def write(rel, t):
        (OUT / rel).write_text(t, encoding="utf-8")
    write("assets/js/curriculum.js", "window.BA_STEPS=" + json.dumps({m["slug"]: m["steps"] for m in live}) + ";\nwindow.BA_TITLES="
          + json.dumps({k: v for m in live for k, v in m["titles"].items()}, ensure_ascii=False) + ";\nwindow.BA_MODS="
          + json.dumps({m["slug"]: m["title"] for m in live}, ensure_ascii=False)
          + ";\nwindow.BA_ORDER=" + json.dumps({m["slug"]: m["order"] for m in live})
          + ";\nwindow.BA_QS=" + json.dumps({m["slug"]: m["qs"] for m in live}, ensure_ascii=False) + ";")
    audio = ROOT / "assets/audio"
    have = sorted(p.stem for p in audio.glob("*.mp3")) if audio.exists() else []
    write("assets/js/audio-index.js", "window.BA_AUDIO=" + json.dumps(have) + ";")
    (OUT / "narration-needed.json").write_text(json.dumps(NARRATION, ensure_ascii=False), encoding="utf-8")
    write("robots.txt", "User-agent: *\nAllow: /\n")
    n = search_index.build(OUT, {m["number"]: m["title"] for m in modules})
    print(f"Built {sum(1 for _ in OUT.rglob('*.html'))} pages; {n} search entries")


if __name__ == "__main__":
    build()
    if "--serve" in sys.argv:
        import functools, http.server
        print("Serving at http://localhost:8000")
        http.server.ThreadingHTTPServer(("", 8000), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))).serve_forever()
