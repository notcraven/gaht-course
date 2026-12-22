"""Narration: tag every readable block on listenable pages, and name its audio file.

build.py calls annotate() on lesson pages and module overviews. Each readable block
(heading, paragraph, list item, table cell, callout title, lesson card text) gets
data-tts="<id>", where <id> is a hash of the voice and the exact text to speak.
The audio for that block lives at assets/audio/<id>.mp3. Editing a paragraph changes
its id, so only edited paragraphs need new audio.

tools/make_audio.py reads the list of needed ids and generates any that are missing.
"""
import hashlib
import re

from bs4 import BeautifulSoup

VOICE = "af_heart"          # Kokoro v1.0 voice Cort chose, December 3, 2026
SPEED = 1.0
BLOCKS = ["h1", "h2", "h3", "h4", "p", "li", "th", "td"]
BLOCK_CLASSES = {"admonition-title", "lc-t", "lc-s"}
SKIP_CLASSES = {"lesson-end", "meta", "lc-min", "lc-n", "refs-list"}  # refs-list: reference lists are never read aloud

# How certain strings should sound. Changing this list regenerates the affected audio.
SAY = [
    (r"_{3,}", "blank"),                                      # fill-in blanks
    (r"\s*\[\d+\]", ""),                                   # citation numbers are for the eye only
    (r"LGBTQIA2S\+", "L-G-B-T-Q-I-eigh 2 S plus"),
    (r"LGBTQIA\+", "L-G-B-T-Q-I-eigh plus"),
    (r"LGBTQ\+", "L-G-B-T-Q plus"),
    (r"\bN/A\b", "N A"),
    (r"\be\.g\.,?", "for example,"),
    (r"\bi\.e\.,?", "that is,"),
    (r"(?<=[A-Za-z])/(?=[A-Za-z])", ", "),
    (r"\s*·\s*", ", "),
    (r"\bDSM-5-TR\b", "D S M 5 T R"),
    (r"\bDSM-5\b", "D S M 5"),
    (r"\bDSM-IV-TR\b", "D S M 4 T R"),
    (r"\bDSM-IV\b", "D S M 4"),
    (r"\bDSM-III-R\b", "D S M 3 revised"),
    (r"\bDSM-III\b", "D S M 3"),
    (r"\bDSM-II\b", "D S M 2"),
    (r"\bICD-(\d+)\b", r"I C D \1"),
    (r"\bD&D\b", "D and D"),
    (r"\bGnRH\b", "G-N-R-H"),
    (r"\bfMRI\b", "F-M-R-I"),
    # words the voice gets wrong, respelled so it says them correctly
    (r"(?i)\b(a)lexithym", r"\1lexithighm"),          # a-lex-i-THIGH-mee-uh
    (r"(?i)\b(i)nteroception", r"\1ntero-ception"),
    (r"(?i)\b(n)euro(?=diver|typical)", r"\1euro-"),
]

# Abbreviations people say as words. Every other all-caps abbreviation is read letter by letter.
SAY_AS_WORD = {
    "HOME": "home",
    "ACT": "act", "BIPOC": "bye-pock", "AIDS": "aids", "AND": "and", "SUDS": "suds",
    "DEAR": "dear", "MAN": "man", "MAP": "Map", "GIVE": "give", "FAST": "fast", "TIPP": "tip", "JAMA": "Jama", "SAGE": "Sage", "SAIGE": "Sage", "GLAAD": "Glad", "XIV": "fourteen", "II": "two", "ZIP": "zip",
    "PFLAG": "P-flag", "SAMHSA": "Samsa", "WPATH": "W-path", "START": "start",
}


def _letters(m):
    """APA -> A-P-eigh, EMDR -> E-M-D-R, LPCs -> L-P-C’s, PCL-5 -> P-C-L-5.
    Kokoro reads hyphen-joined capitals as letter names; a non-initial A needs "eigh"
    or it comes out as the article "uh", and a plural s needs an apostrophe or it drops."""
    word, plural = m.group(1), m.group(2)
    if word in SAY_AS_WORD:
        return SAY_AS_WORD[word] + ("’s" if plural else "")
    spelled = "-".join("eigh" if (c == "A" and i) else c for i, c in enumerate(word))
    return spelled + ("’s" if plural else "")


def _abbreviations(text):
    return re.sub(r"\b([A-Z]{2,})(s?)\b", _letters, text)


ONES = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
        "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
TENS_PLURAL = {"twenty": "twenties", "thirty": "thirties", "forty": "forties", "fifty": "fifties", "sixty": "sixties",
               "seventy": "seventies", "eighty": "eighties", "ninety": "nineties"}


def _two(n):
    if n < 20:
        return ONES[n]
    return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")


def say_year(y, plural=False):
    """1994 -> nineteen ninety-four; 1905 -> nineteen oh five; 1900 -> nineteen hundred;
    2005 -> two thousand five; 2016 -> twenty sixteen; 1990s -> nineteen nineties."""
    hi, lo = divmod(y, 100)
    if 2000 <= y <= 2009:
        words = "two thousand" + (" " + ONES[lo] if lo else "")
        return words + ("s" if plural and not lo else "")
    if lo == 0:
        return _two(hi) + (" hundreds" if plural else " hundred")
    if lo < 10:
        return f"{_two(hi)} oh {ONES[lo]}" + ("s" if plural else "")
    tail = _two(lo)
    if plural:
        tail = TENS_PLURAL.get(tail, tail + "s")
    return f"{_two(hi)} {tail}"


def _years(text):
    # four-digit years 1100-2099, with an optional "s" (1990s); leaves 1,500 and 2.5 alone
    def rep(m):
        return say_year(int(m.group(1)), plural=bool(m.group(2)))
    text = re.sub(r"\b(1[1-9]\d\d|20\d\d)\s*[–-]\s*(1[1-9]\d\d|20\d\d)\b", r"\1 to \2", text)
    return re.sub(r"(?<![\d,.$])\b(1[1-9]\d\d|20\d\d)(s?)\b(?![,.]?\d)", rep, text)


def speakable(text):
    text = re.sub(r"\s+", " ", text).strip()
    for pat, rep in SAY:
        text = re.sub(pat, rep, text)
    text = _abbreviations(text)
    text = _years(text)
    return re.sub(r"\s+", " ", text).strip()


def audio_id(spoken):
    return hashlib.sha1(f"{VOICE}|{SPEED}|{spoken}".encode("utf-8")).hexdigest()[:16]


def _is_block(el):
    if el.name in BLOCKS:
        if el.name == "li" and el.parent is not None and "lesson-cards" in (el.parent.get("class") or []):
            return False
        return True
    return bool(BLOCK_CLASSES & set(el.get("class") or []))


def _skipped(el):
    for a in [el, *el.parents]:
        if a.name in ("nav", "script", "style") or a.has_attr("hidden"):
            return True
        if SKIP_CLASSES & set(a.get("class") or []):
            return True
    return False


PATH_ONLY = {"only-t", "only-e"}


def _path_only(node):
    return getattr(node, "get", None) is not None and bool(PATH_ONLY & set(node.get("class") or []))


def _units(soup, el):
    """The pieces of a block that get their own audio. Usually the whole block. A block that mixes
    in text for one path only ({t: } or {e: }) is split around it, so the recording never reads
    aloud a sentence the reader's path hides."""
    if not el.select(".only-t, .only-e"):
        return [el]
    units, run = [], []

    def close():
        if any(re.search(r"\w", str(n.get_text() if hasattr(n, "get_text") else n)) for n in run):
            wrap = soup.new_tag("span")
            run[0].insert_before(wrap)
            for n in run:
                wrap.append(n.extract())
            units.append(wrap)
        run.clear()

    for child in list(el.children):
        if _path_only(child):
            close()
            units.append(child)
        elif hasattr(child, "select") and child.select(".only-t, .only-e"):
            close()
            units.extend(_units(soup, child))
        else:
            run.append(child)
    close()
    return units


def annotate(html, region_selector):
    """Tag blocks inside every region matching region_selector. Returns (html, {id: spoken_text})."""
    soup = BeautifulSoup(html, "html.parser")
    needed = {}
    for region in soup.select(region_selector):
        for el in region.find_all(True):
            if not _is_block(el) or _skipped(el):
                continue
            if any(_is_block(a) for a in el.parents if a is not region and region in a.parents):
                continue                       # an outer block already reads this text
            for unit in _units(soup, el):
                spoken = speakable(unit.get_text(" "))
                if not spoken:
                    continue
                aid = audio_id(spoken)
                unit["data-tts"] = aid
                needed[aid] = spoken
    return str(soup), needed
