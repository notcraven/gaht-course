/* Settling In: answers, notebooks, and My notes.
   Everything is stored in this browser only (keys start with si-). */
{
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const get = (k, d) => { try { return JSON.parse(siStore.getItem(k)) || d; } catch (e) { return d; } };
  const set = (k, v) => { try { siStore.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } };
  const el = (tag, text, cls) => { const n = document.createElement(tag); if (text) n.textContent = text; if (cls) n.className = cls; return n; };
  const list = (items) => { const u = el("ul"); items.forEach((t) => u.append(el("li", t))); return u; };
  const SAVED = "Saved in this browser.", NOSAVE = "This browser isn’t allowing saved answers. Copy anything you want to keep.";
  const confirmClick = (b, ask, fn) => {
    const label = b.textContent; let armed = false;
    b.addEventListener("click", () => { if (!armed) { armed = true; b.textContent = ask; return; } armed = false; b.textContent = label; fn(); });
    b.addEventListener("blur", () => { armed = false; b.textContent = label; });
  };
  const debounce = (fn) => { let t; return () => { clearTimeout(t); t = setTimeout(fn, 400); }; };

  /* notes that save as you type (Pause and notice) */
  $$("[data-autosave]").forEach((t) => {
    const k = t.dataset.autosave, f = t.dataset.field, st = $("[data-autosave-status]");
    t.value = get(k, {})[f] || "";
    const save = debounce(() => { const n = get(k, {}); n[f] = t.value; st.textContent = set(k, n) ? SAVED : NOSAVE; });
    t.addEventListener("input", save);
  });

  /* print button (safety plan, journal, body map) */
  $$("[data-print]").forEach((b) => { b.hidden = false; b.addEventListener("click", () => window.print()); });

  /* notebooks: body-emotion dictionary and emotion words */
  const LOG = { joys: ["How it felt", "To remember"], people: ["Who or when", "If it goes badly"] };
  const logLine = (x, k) => LOG[k] ? x.a + (x.b ? `. ${LOG[k][0]}: ${x.b}` : "") + (x.c ? `. ${LOG[k][1]}: ${x.c}` : "") : k === "hair" ? x.a + (x.b ? `. What I’ll bring: ${x.b}` : "") + (x.c ? `. What I’ll say: ${x.c}` : "") : x.a + (x.b ? `. When: ${x.b}` : "") + (x.c ? `. What else was going on: ${x.c}` : "");
  $$("[data-log]").forEach((box) => {
    const k = box.dataset.log, key = "sn-log-" + k, form = $("form", box), ul = $("[data-log-list]", box), st = $("[data-log-status]", box);
    const paint = () => {
      ul.innerHTML = "";
      const all = get(key, []); $("[data-log-saved]", box).hidden = !all.length;
      all.forEach((x, i) => {
        const li = el("li"), b = el("button", "Remove", "linkish"); b.type = "button"; b.setAttribute("aria-label", "Remove " + x.a);
        b.addEventListener("click", () => { const l = get(key, []); l.splice(i, 1); set(key, l); paint(); st.textContent = "Removed."; $("input", form).focus(); });
        li.append(el("span", logLine(x, k)), b); ul.append(li);
      });
    };
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const x = {}; $$("input", form).forEach((i) => { x[i.dataset.f] = i.value.trim(); });
      const first = $("input", form);
      if (!x.a) { st.textContent = "Fill in the first box, then add it."; first.focus(); return; }
      const l = get(key, []); l.push(x);
      if (!set(key, l)) { st.textContent = NOSAVE; return; }
      form.reset(); paint(); st.textContent = "Added. It’s also on My notes."; first.focus();
    });
    paint();
  });

  /* What sounds like you? */
  $$("[data-sounds]").forEach((root) => {
    const key = "sn-sounds-" + root.dataset.sounds, out = $("[data-sounds-out]", root), st = $("[data-sounds-status]", root);
    const empty = out.innerHTML;
    let a = get(key, {});
    const paint = () => {
      const by = {};
      $$("input:checked", root).forEach((r) => { if (r.dataset.head) (by[r.dataset.head] = by[r.dataset.head] || []).push(r.dataset.text); });
      out.innerHTML = Object.keys(by).length ? "" : empty;
      Object.keys(by).forEach((h) => out.append(el("h3", h), list(by[h])));
    };
    $$("input", root).forEach((r) => {
      if (a[r.name] && a[r.name].v === r.value) r.checked = true;
      r.addEventListener("change", () => { a[r.name] = { v: r.value, t: r.dataset.text, h: r.dataset.head }; st.textContent = set(key, a) ? "" : NOSAVE; paint(); });
    });
    confirmClick($("[data-sounds-clear]", root), "Click again to clear", () => { a = {}; set(key, a); $$("input", root).forEach((r) => (r.checked = false)); paint(); st.textContent = "Answers cleared."; });
    paint();
  });

  /* My notes: everything marked and written, in one place */
  const mm = $("[data-mymap]");
  if (mm) {
    const out = $("[data-mymap-out]", mm), tools = $("[data-mymap-tools]", mm), st = $("[data-mymap-status]", mm), empty = out.innerHTML;
    const sections = () => {
      const s = [];
      [["patterns", "My patterns", "modules/01/lesson-5.html#s2"], ["hair", "My hair plans", "modules/02/lesson-5.html#s4"],
        ["joys", "My good moments", "modules/03/lesson-4.html#s2"], ["people", "My words", "modules/05/lesson-5.html#s5"]].forEach(([k, h, href]) => {
        const log = get("sn-log-" + k, []); if (log.length) s.push({ h, href, items: log.map((x) => logLine(x, k)) });
      });
      Object.keys(window.BA_MODS || {}).forEach((m) => {
        const by = {}, notes = get("sn-notes-" + m, {}), qs = (window.BA_QS || {})[m] || [];
        Object.values(get("sn-sounds-" + m, {})).forEach((x) => { if (x.h) (by[x.h] = by[x.h] || []).push(x.t); });
        Object.keys(by).forEach((h) => s.push({ h: `Module ${+m}: ${h}`, href: `modules/${m}/practice.html`, items: by[h] }));
        const w = qs.filter(([k]) => (notes[k] || "").trim()).map(([k, q]) => q + " " + notes[k].trim());
        if (w.length) s.push({ h: `Module ${+m}: What I wrote`, href: `modules/${m}/wrap-up.html`, items: w });
      });
      return s;
    };
    const paint = () => {
      const s = sections(); tools.hidden = !s.length; out.innerHTML = s.length ? "" : empty;
      s.forEach((x) => { const c = el("section", "", "card map-card"), h = el("h2"), a = el("a", x.h); a.href = x.href; h.append(a); c.append(h, list(x.items)); out.append(c); });
    };
    $("[data-mymap-copy]", mm).addEventListener("click", async () => {
      const t = "My notes (from Settling In)\n\n" + sections().map((x) => x.h + "\n" + x.items.map((i) => "- " + i).join("\n")).join("\n\n");
      try { await navigator.clipboard.writeText(t); st.textContent = "Copied. Paste it wherever you like."; } catch (e) { st.textContent = "Copying isn’t available here. You can select the text on this page instead."; }
    });
    confirmClick($("[data-mymap-clear]", mm), "Click again to clear", () => {
      try { Object.keys(siStore).filter((k) => /^si-(sounds|log|notes)-/.test(k)).forEach((k) => siStore.removeItem(k)); } catch (e) { /* ignore */ }
      paint(); out.tabIndex = -1; out.focus();
    });
    paint();
  }
}
