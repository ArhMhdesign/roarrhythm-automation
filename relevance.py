"""
Decides whether a stock clip really shows the topic, and which clips are new.

Stock sites pad a search with loosely related clips, so a search hit proves
nothing. A clip is accepted only if its own description (Pixabay tags, Pexels
page title) names the subject: see "must" rules in subjects.py.
"""
import re
from datetime import datetime, timedelta, timezone

REUSE_DAYS = 60        # a clip may return only after this long, new ones first
MAX_PER_AUTHOR = 3     # clips of one author often come from the same shoot

# Never wanted on this channel, whatever the topic
REJECT = set("""
person people man men woman women girl boy child children kid
tourist hiker model selfie wedding dancer yoga meditation phone laptop office
animation animated cartoon 3d cgi render illustration drawing painting logo intro
greenscreen chroma overlay template toy plush costume statue sculpture
city cityscape traffic car truck highway building skyscraper
""".split())
IRREGULAR = {"wolves": "wolf", "leaves": "leaf", "men": "man", "women": "woman",
             "children": "child", "geese": "goose", "calves": "calf"}


def words(text):
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in IRREGULAR:
            w = IRREGULAR[w]
        elif len(w) > 4 and w.endswith("ies"):
            w = w[:-3] + "y"
        elif len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
            w = w[:-1]
        out.append(w)
    return out


_REJECT = {w for r in REJECT for w in words(r)}


def _find(need, tags):
    """Position of the first tag that holds the words of `need` side by side."""
    pos = 0
    for tag in tags:
        for i in range(len(tag) - len(need) + 1):
            if tag[i:i + len(need)] == need:
                return pos + i
        pos += len(tag)
    return None


def score(text, must, reject=()):
    """0 = off topic, or the subject is only a late side remark; 3 = named first.

    must: "snow leopard | irbis" = the phrase "snow leopard", or "irbis".
          "lake+sunrise" = both words anywhere in the description.
    """
    tags = [words(t) for t in text.split(",")]
    have = {w for t in tags for w in t}
    banned = (_REJECT | {w for r in reject for w in words(r)}) - set(words(must))
    if have & banned:
        return 0
    best = 0
    for option in must.split("|"):
        at = [_find(words(p), tags) for p in option.split("+")]
        if None not in at:
            best = max(best, 3 if max(at) < 6 else 2 if max(at) < 14 else 0)
    return best


def pexels_text(url):
    """https://www.pexels.com/video/a-tiger-in-the-snow-123/ -> a tiger in the snow"""
    slug = url.rstrip("/").rsplit("/", 1)[-1]
    return re.sub(r"-?\d+$", "", slug).replace("-", " ")


def key(clip):
    return f"{clip['source'].split('_')[0]}:{clip['id']}"


def select(clips, must, used, reject=()):
    """On-topic clips only: never-used first, then best match; at most
    MAX_PER_AUTHOR per author; nothing used in the last REUSE_DAYS."""
    limit = (datetime.now(timezone.utc) - timedelta(days=REUSE_DAYS)).date().isoformat()
    good, seen = [], set()
    for c in clips:
        k = key(c)
        s = score(c["text"], must, reject)
        if k in seen or not s or used.get(k, "") > limit:
            continue
        seen.add(k)
        good.append((used.get(k, ""), -s, len(good), c))
    good.sort(key=lambda g: g[:3])
    out, per_author = [], {}
    for *_, c in good:
        a = (c["source"].split("_")[0], c.get("author"))
        per_author[a] = per_author.get(a, 0) + 1
        if c.get("author") is None or per_author[a] <= MAX_PER_AUTHOR:
            out.append(c)
    return out
