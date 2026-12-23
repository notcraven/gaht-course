# Settling In

A self-paced course for trans and nonbinary adults on testosterone or estrogen. Companion to Beyond Acceptance. All seven modules are built.

**Scope rule:** if a sentence would help someone choose, start, stop, or adjust a treatment, it doesn’t belong here. Treatment questions go to `content/pages/ask.md`.

## Build

    pip install -r requirements.txt
    python build.py --serve      # http://localhost:8000

Lives at https://gaht.creativemodecounseling.com/. `HIDE_FROM_SEARCH` keeps it out of search engines until launch.

## Edit

| File | What it controls |
| --- | --- |
| `content/curriculum.yml` | Parts and module titles |
| `content/modules/NN/lesson-N.md` | Lesson text |
| `content/modules/NN/module.yml` | Goals, pause questions, check-in, takeaways, reflection |
| `content/pages/` | Before you begin, support, ask your prescriber, sources, accessibility |

- `<div class="path path-t" markdown="1">` shows only for testosterone (or everything). `path-e` is estrogen.
- `[[ref:1]]` links to entry 1 in `references.yml`.
- Never rename the `sn-` storage keys: people's saved answers depend on them.

- `{t: ...}` and `{e: ...}` inside a sentence or bullet show only on that path. `<div class="only-t" markdown="1">` does the same for a whole block without the box.
- `order:` in `module.yml` lists the lessons for a path, in order. Leave a lesson out to hide it on that path. `content/pages/doors.yml` holds the two shareable pages, `testosterone.html` and `estrogen.html`.
- A check-in item can be `{path: t, text: ...}`. Add new items at the end of a group, so saved answers stay with the right question.

## Checks

`tools/checks/check.py` tests links, script errors, sideways scrolling, and accessibility. The bar is zero problems.
Recheck the phone numbers and hours on the support page before launch.

© 2026 Cort Craven. All rights reserved.

## Narration

`.github/workflows/narration.yml` records any paragraph that has no audio yet (Kokoro, Heart voice) after each content change, commits the files to `assets/audio`, and the site republishes itself. Only new or edited text is recorded. Text inside `{t: }` or `{e: }` gets its own clip, so a recording never reads a sentence the reader's path hides. Until a clip exists, the reader's device voice reads that paragraph.
