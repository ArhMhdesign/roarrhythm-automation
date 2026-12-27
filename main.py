"""
RoarRhythm Daily Automation - Main Entry Point
Runs in GitHub Actions. No browser, no Drive mount needed.
"""

import os
import sys
import traceback

import state
from topics import TOPICS
from producer import setup, produce_main, produce_shorts, cleanup
from uploader import get_youtube, upload_video, get_channel_stats
from reporter import report_success, report_error

MAX_TOPICS_PER_RUN = 3


def produce_next(notes):
    """Produce the next topic; if it cannot be produced, move on to another."""
    last_error = None
    for _ in range(MAX_TOPICS_PER_RUN):
        idx = state.pick(len(TOPICS))
        topic = TOPICS[idx]
        print(f"\n{'='*50}")
        print(f"RoarRhythm Daily - Topic: {topic['name']}")
        print('='*50, flush=True)
        try:
            cleanup()   # clips of a failed topic must never leak into this one
            main_path, norm_paths = produce_main(topic)
            short1_path, short2_path = produce_shorts(topic, norm_paths)
            return idx, topic, main_path, short1_path, short2_path
        except Exception as e:
            print(f"Topic '{topic['name']}' failed: {e}")
            print(traceback.format_exc(), flush=True)
            state.mark_failed(idx)
            notes.append(f"Skipped topic {topic['name']}: {e}")
            last_error = e
    raise RuntimeError(f"{MAX_TOPICS_PER_RUN} topics failed in a row. Last: {last_error}")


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
        idx, topic, main_path, short1_path, short2_path = produce_next(notes)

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
        except Exception:
            state.release()
            raise
        state.mark_done(idx)

        # The main video is public; a Short problem must not cause a re-upload.
        short_urls = []
        for n, path in ((1, short1_path), (2, short2_path)):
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

        report_success(topic['name'], main_url, *short_urls,
                       get_channel_stats(youtube), notes)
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
