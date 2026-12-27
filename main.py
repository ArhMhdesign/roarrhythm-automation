"""
RoarRhythm Daily Automation - Main Entry Point
Runs in GitHub Actions. No browser, no Drive mount needed.
"""

import os
import sys
import time
import traceback

import state
from topics import TOPICS
import preview
from producer import NoFootage, setup, produce, cleanup
from uploader import get_youtube, upload_video, get_channel_stats
from reporter import report_success, report_error

MAX_FAILURES = 3        # broken downloads, FFmpeg errors ...
MAX_MINUTES = 50        # start no new topic after this, so the step limit is not hit
MAX_NO_FOOTAGE = 20     # topics skipped because stock sites have too little of them


def produce_next(notes):
    """Produce the next topic; if it cannot be produced, move on to another."""
    data = state.load()
    used = data.get("used", {})
    failures, skipped, start = 0, [], time.monotonic()
    while failures < MAX_FAILURES and len(skipped) < MAX_NO_FOOTAGE \
            and time.monotonic() - start < MAX_MINUTES * 60:
        idx = state.pick(len(TOPICS))
        topic = TOPICS[idx]
        print(f"Today's topic: {topic['name']}", flush=True)
        try:
            cleanup()   # clips of a failed topic must never leak into this one
            return (idx, topic) + tuple(produce(topic, idx, used))
        except NoFootage as exc:
            print(f"  skipped, {exc}", flush=True)
            state.drop(idx)
            skipped.append(topic["name"])
        except Exception as exc:
            print(f"Topic '{topic['name']}' failed: {exc}\n{traceback.format_exc()}", flush=True)
            state.mark_failed(idx)
            notes.append(f"Topic {topic['name']} failed: {exc}")
            failures += 1
        finally:
            if skipped:
                notes[:] = [n for n in notes if not n.startswith("No footage")]
                notes.append("No footage that fits: " + ", ".join(skipped))
    raise RuntimeError(f"No topic could be produced ({failures} failed, {len(skipped)} without footage)")


def main():
    # The second daily slot is only a safety net for a failed first one.
    if os.environ.get('GITHUB_EVENT_NAME') == 'schedule' and state.published_recently():
        print("Already published in the last 12 hours - nothing to do.")
        return 0

    notes = []
    try:
        # Check the YouTube login first: no point rendering if it is revoked.
        youtube = get_youtube()
        setup()
        idx, topic, main_path, shorts, clips = produce_next(notes)
        if os.environ.get("MODE") == "preview":
            preview.make([main_path, *shorts], clips)
            return 0

        print("\n=== UPLOADING TO YOUTUBE ===", flush=True)
        try:
            _, main_url = upload_video(
                youtube, main_path,
                title=topic['title_main'],
                description=topic['description_main'],
                tags=topic['tags'],
                category_id=topic['category_id'],
                is_short=False
            )
        except Exception as exc:
            # 400 = YouTube refuses this very video; anything else is not the topic's fault
            refused = getattr(getattr(exc, "resp", None), "status", None)
            if str(refused) == "400" and "uploadLimit" not in str(exc):
                state.mark_failed(idx)
            else:
                state.release()
            raise
        state.mark_done(idx, clips)

        # The main video is public; a Short problem must not cause a re-upload.
        short_urls = []
        for n, path in enumerate(shorts, 1):
            try:
                _, url = upload_video(
                    youtube, path,
                    title=topic[f'title_short{n}'],
                    description=topic[f'description_short{n}'],
                    tags=topic['tags'],
                    category_id=topic['category_id'],
                    is_short=True
                )
            except Exception as e:
                print(f"Short {n} upload failed: {e}")
                notes.append(f"Short {n} was not uploaded: {e}")
                url = 'not uploaded'
            short_urls.append(url)

        report_success(topic['name'], main_url, short_urls, get_channel_stats(youtube), notes)
        cleanup()
        print(f"\nSUCCESS: {topic['name']}\n  Main: {main_url}\n  Shorts: {short_urls}")
        return 0

    except Exception as e:
        print(f"\nFATAL ERROR: {e}")
        print(traceback.format_exc())
        report_error(str(e), notes)
        cleanup()
        return 1


if __name__ == '__main__':
    sys.exit(main())
