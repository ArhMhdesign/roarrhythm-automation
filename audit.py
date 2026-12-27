"""Audit mode: for every topic, count the clips that really show it."""
import sys
import time

import relevance
import state
from producer import search_pexels, search_pixabay
from subjects import MUST, REJECT
from topics import TOPICS

QUERIES = "queries_landscape"


def main():
    used = state.load().get("used", {})
    for i, t in enumerate(TOPICS):
        found = search_pixabay(t[QUERIES], 8)
        found += search_pexels(t[QUERIES][:1], 8)
        reject = REJECT.get(i, [])
        good = relevance.select(found, MUST[i], used, reject)
        keys = {relevance.key(c) for c in good}
        px = sum(c["source"] == "pixabay" for c in good)
        print(f"AUDIT {i} {t['name']}: {len(good)} ok (pixabay {px}, pexels {len(good) - px}) of {len(found)}")
        print("   ok :", " || ".join(c["text"][:60] for c in good[:4] + good[-3:]))
        bad = [c for c in found if relevance.key(c) not in keys and relevance.key(c) not in used]
        print("   no :", " || ".join(c["text"][:60] for c in bad[:4]), flush=True)
        time.sleep(2)     # stay under Pixabay's 100 requests a minute


if __name__ == "__main__":
    sys.exit(main())
