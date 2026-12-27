"""
Topic pool and run state, kept in state.json.

  pool          topic indexes still to publish, in order
  attempting    topic being produced now; if a run is killed it stays set, and
                the next run moves that topic to the end instead of hanging on
                it again
  recent        last published topics, kept away from the front on a reshuffle
  used          clips already published, with the date, so none comes back soon
  music         last date each track was used, for rotation
  last_success  UTC time of the last published main video
"""
import json
import os
import random
from datetime import datetime, timedelta, timezone

STATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json")
RECENT_KEEP = 15


def load(path=None):
    try:
        with open(path or STATE_PATH, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, ValueError):
        return {}


def save(state, path=None):
    path = path or STATE_PATH
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, path)


def _to_end(state, idx):
    pool = state.get("pool", [])
    if idx in pool:
        pool.remove(idx)
        pool.append(idx)


def pick(n_topics, path=None):
    """Return the next topic index and mark it as being attempted."""
    state = load(path)
    if state.get("attempting") is not None:      # previous run was killed
        _to_end(state, state["attempting"])

    pool = []
    for i in state.get("pool", []):
        if isinstance(i, int) and 0 <= i < n_topics and i not in pool:
            pool.append(i)
    if not pool:
        recent = [i for i in state.get("recent", []) if i < n_topics]
        fresh = [i for i in range(n_topics) if i not in recent]
        random.shuffle(fresh)
        pool = fresh + recent                    # oldest of the recent ones first
    want = os.environ.get("TOPIC", "")           # manual run of one topic
    if want.isdigit() and int(want) < n_topics:
        pool = [int(want)] + [i for i in pool if i != int(want)]
    os.environ.pop("TOPIC", None)
    state["pool"] = pool
    state["attempting"] = pool[0]
    save(state, path)
    return pool[0]


def mark_done(idx, clips=(), music=None, path=None):
    """Main video is public: never publish this topic again in this cycle."""
    state = load(path)
    state["pool"] = [i for i in state.get("pool", []) if i != idx]
    state["recent"] = ([i for i in state.get("recent", []) if i != idx] + [idx])[-RECENT_KEEP:]
    today = datetime.now(timezone.utc).date()
    used = state.setdefault("used", {})
    used.update({c: today.isoformat() for c in clips})
    oldest = (today - timedelta(days=365)).isoformat()
    state["used"] = {k: d for k, d in used.items() if d >= oldest}
    if music:
        state.setdefault("music", {})[music] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    state["attempting"] = None
    state["last_success"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    save(state, path)


def mark_failed(idx, path=None):
    """Production failed: try this topic again at the end of the cycle."""
    state = load(path)
    _to_end(state, idx)
    state["attempting"] = None
    save(state, path)


def drop(idx, path=None):
    """No on-topic footage left: leave the topic out until the next cycle."""
    state = load(path)
    state["pool"] = [i for i in state.get("pool", []) if i != idx]
    state["attempting"] = None
    save(state, path)


def release(path=None):
    """Upload failed (account or network, not the topic): keep it at the front."""
    state = load(path)
    state["attempting"] = None
    save(state, path)


def published_recently(hours=12, path=None):
    try:
        last = datetime.fromisoformat(load(path)["last_success"])
    except (KeyError, TypeError, ValueError):
        return False
    return datetime.now(timezone.utc) - last < timedelta(hours=hours)
