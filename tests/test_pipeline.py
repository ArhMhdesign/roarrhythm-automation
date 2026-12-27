import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main
import producer
import relevance
import state
import subjects
import topics


def make_clip(path, size="640x360", seconds=8):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    f"testsrc2=size={size}:rate=30:duration={seconds}", "-pix_fmt", "yuv420p",
                    str(path)], check=True)


def make_music(path, seconds=40):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    f"sine=frequency=220:duration={seconds}", "-f", "mp3", str(path)], check=True)


class StateTests(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "state.json")
        p = mock.patch.object(state, "STATE_PATH", self.path)
        p.start()
        self.addCleanup(p.stop)

    def test_full_cycle_has_no_repeat(self):
        seen = []
        for _ in range(100):
            i = state.pick(100)
            state.mark_done(i)
            seen.append(i)
        self.assertEqual(sorted(seen), list(range(100)))
        self.assertNotIn(state.pick(100), seen[-15:])

    def test_killed_run_does_not_block_the_next_one(self):
        state.save({"pool": [7, 1, 2]})
        self.assertEqual(state.pick(10), 7)      # killed here, nothing recorded
        self.assertEqual(state.pick(10), 1)
        self.assertEqual(state.load()["pool"], [1, 2, 7])

    def test_failed_topic_goes_last_and_upload_error_keeps_it_first(self):
        state.save({"pool": [7, 1, 2]})
        state.mark_failed(state.pick(10))
        self.assertEqual(state.load()["pool"], [1, 2, 7])
        state.pick(10)
        state.release()
        self.assertEqual(state.pick(10), 1)

    def test_published_recently(self):
        self.assertFalse(state.published_recently())
        state.save({"pool": [1]})
        state.mark_done(state.pick(10))
        self.assertTrue(state.published_recently())

    def test_committed_state_is_valid(self):
        real = json.loads((Path(state.__file__).parent / "state.json").read_text())
        pool = real["pool"]
        self.assertEqual(len(pool), len(set(pool)))
        self.assertTrue(all(0 <= i < len(topics.TOPICS) for i in pool))


class Response:
    def __init__(self, code, body=b"data", headers=None):
        self.status_code, self.body, self.headers = code, body, headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def raise_for_status(self):
        if self.status_code >= 400:
            raise producer.requests.HTTPError(str(self.status_code), response=self)

    def iter_content(self, n):
        yield self.body


class FetchTests(unittest.TestCase):
    def test_429_is_retried(self):
        dest = os.path.join(tempfile.mkdtemp(), "f")
        with mock.patch.object(producer.requests, "get",
                               side_effect=[Response(429, headers={"Retry-After": "7"}), Response(200)]), \
                mock.patch.object(producer.time, "sleep") as sleep:
            producer.fetch("https://x/y", dest)
        sleep.assert_called_once_with(7)
        self.assertEqual(Path(dest).read_bytes(), b"data")

    def test_404_is_not_retried(self):
        with mock.patch.object(producer.requests, "get", return_value=Response(404)) as get:
            with self.assertRaises(producer.requests.HTTPError):
                producer.fetch("https://x/y", os.devnull)
        self.assertEqual(get.call_count, 1)


class ClipTests(unittest.TestCase):
    def clip(self, vf):
        p = os.path.join(tempfile.mkdtemp(), "c.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "testsrc2=size=640x360:rate=10:duration=4", "-vf", vf + ",format=yuv420p", p], check=True)
        return p

    def test_dark_scene_is_refused(self):
        producer.check_brightness(self.clip("drawbox=0:0:640:260:black:fill"))
        with self.assertRaises(RuntimeError):
            producer.check_brightness(self.clip("drawbox=0:0:640:360:0x020202:fill"))

    def test_black_bars_are_refused(self):
        producer.check_clip(self.clip("null"))
        for vf in ("scale=360:360,pad=640:360:140:0", "scale=640:260,pad=640:360:0:50"):
            with self.assertRaises(RuntimeError):
                producer.check_clip(self.clip(vf))
        producer.check_clip(self.clip("drawbox=0:0:160:360:black:fill"))   # dark left side
        # dark ground or dark sky is not a bar
        producer.check_clip(self.clip("drawbox=0:200:640:160:black:fill"))


class RelevanceTests(unittest.TestCase):
    def test_every_topic_has_a_rule(self):
        self.assertEqual(set(subjects.MUST), set(range(len(topics.TOPICS))))

    def test_whole_subject_is_required(self):
        self.assertEqual(relevance.score("leopard, tree, africa", "snow leopard"), 0)
        self.assertEqual(relevance.score("snow leopards, mountain", "snow leopard"), 3)
        self.assertEqual(relevance.score("lake, man, sunrise", "lake sunrise"), 0)
        self.assertEqual(relevance.pexels_text("https://www.pexels.com/video/a-tiger-in-snow-123/"),
                         "a tiger in snow")

    def test_phrases(self):
        self.assertEqual(relevance.score("horse, beach, sea", "sea horse"), 0)
        self.assertEqual(relevance.score("shark, white, reef", "white shark"), 0)
        self.assertEqual(relevance.score("great white shark, fish", "white shark"), 3)
        self.assertEqual(relevance.score("sunrise, water, lake", "lake+sunrise"), 3)

    def test_generated_music(self):
        p = os.path.join(tempfile.mkdtemp(), "m.mp3")
        producer.make_music(p)
        self.assertAlmostEqual(producer.get_duration(p), 180, delta=3)

    def test_used_clips_stay_out(self):
        clip = lambda i: {"id": i, "source": "pixabay", "text": "tiger", "author": i}
        today = state.datetime.now(state.timezone.utc).date().isoformat()
        got = relevance.select([clip(1), clip(2), clip(3)], "tiger",
                               {"pixabay:1": today, "pixabay:2": "2020-01-01"})
        self.assertEqual([c["id"] for c in got], [3, 2])

    def test_clips_are_remembered_and_empty_topic_leaves_the_cycle(self):
        with mock.patch.object(state, "STATE_PATH", os.path.join(tempfile.mkdtemp(), "s.json")):
            state.save({"pool": [3, 4, 5]})
            state.drop(state.pick(10))
            state.mark_done(state.pick(10), ["pexels:9"], "track")
            data = state.load()
            self.assertEqual(data["pool"], [5])
            self.assertIn("pexels:9", data["used"])
            self.assertIn("track", data["music"])

    def test_outage_is_not_mistaken_for_missing_footage(self):
        def down(*a, **k):
            producer.SEARCH_ERRORS.append("Pixabay")
            return []
        with mock.patch.object(producer, "search_pixabay", down), \
                mock.patch.object(producer, "search_pexels", down):
            with self.assertRaises(RuntimeError) as e:
                producer.produce(topics.TOPICS[0], 0, {})
        self.assertNotIsInstance(e.exception, producer.NoFootage)


class TopicTests(unittest.TestCase):
    def test_topics_are_valid(self):
        self.assertGreaterEqual(len(topics.TOPICS), 92)
        self.assertTrue(all(isinstance(u, str) for u in topics.MUSIC_FALLBACK_URLS))
        for t in topics.TOPICS:
            self.assertLessEqual(len(t["title_main"]), 100)
            # Double-encoded emoji once reached the public titles
            self.assertFalse(any(0x80 <= ord(c) < 0xA0 for v in t.values() for c in str(v)), t["name"])


class ProduceTests(unittest.TestCase):
    def test_hanging_ffmpeg_is_stopped(self):
        t = time.monotonic()
        with self.assertRaises(RuntimeError):
            producer.run_ffmpeg("sleep 30; true", timeout=1)
        self.assertLess(time.monotonic() - t, 5)

    def test_hanging_clip_is_skipped_and_no_clip_repeats(self):
        """One clip hangs FFmpeg, as on every run from 4 November 2026."""
        work, real, calls = Path(tempfile.mkdtemp()), producer.run_ffmpeg, []

        def run(cmd, timeout=900):
            if "norm_P_02" in cmd and not calls:
                calls.append(1)
                return real("sleep 60; true", timeout=1)
            return real(cmd, timeout)

        def music(url):
            make_music(work / "music.mp3", 90)
            return str(work / "music.mp3")

        clips = lambda s, a, b: [{"url": "u", "id": i, "source": s, "author": i,
                                  "text": "aurora borealis"} for i in range(a, b)]
        with mock.patch.multiple(producer, WORK_DIR=work, run_ffmpeg=run, download_music=music,
                                 fetch=lambda u, d, **k: make_clip(d, seconds=6),
                                 FONT_PATH=producer.FALLBACK_FONT,
                                 search_pixabay=lambda q, d: clips("pixabay", 0, 6),
                                 search_pexels=lambda q, d, o="landscape":
                                     clips("pexels", 10, 20) if o == "portrait" else []):
            main_path, shorts, keys = producer.produce(topics.TOPICS[7], 7, {})
        self.assertEqual(calls, [1])
        self.assertEqual(len(shorts), 2)
        self.assertEqual(len(keys), len(set(keys)))
        for p in [main_path] + shorts:
            self.assertGreater(producer.get_duration(p), 15)

    def test_long_caption_is_wrapped(self):
        with mock.patch.object(producer, "WORK_DIR", Path(tempfile.mkdtemp())) as work:
            producer.build_drawtext(["Pangolins - Most Trafficked Animal on Earth"], [("x", 8.0)], 8.0,
                                    font_size=60, width=1080)
            lines = [p.read_text() for p in sorted(work.glob("cap_*"))]
        self.assertGreater(len(lines), 1)
        self.assertTrue(all(len(x) <= 24 for x in lines))


class MainTests(StateTests):
    def run_main(self, produce, upload):
        with mock.patch.multiple(main, get_youtube=mock.DEFAULT, setup=mock.DEFAULT,
                                 cleanup=mock.DEFAULT, produce=produce,
                                 upload_video=upload, get_channel_stats=mock.Mock(return_value={}),
                                 report_success=mock.DEFAULT, report_error=mock.DEFAULT) as m:
            return main.main(), m

    def test_bad_topic_is_replaced_same_day(self):
        state.save({"pool": [3, 4, 5]})
        code, m = self.run_main(mock.Mock(side_effect=[RuntimeError("x"), ("m", ["a", "b"], ["pexels:1"])]),
                                mock.Mock(return_value=("id", "url")))
        self.assertEqual(code, 0)
        self.assertEqual(m["report_success"].call_args[0][0], topics.TOPICS[4]["name"])
        self.assertEqual(state.load()["pool"], [5, 3])

    def test_short_failure_does_not_repeat_main(self):
        state.save({"pool": [3, 4]})
        code, _ = self.run_main(mock.Mock(return_value=("m", ["a", "b"], ["pexels:1"])),
                                mock.Mock(side_effect=[("i", "u"), RuntimeError("quota"), ("i", "u")]))
        self.assertEqual((code, state.load()["pool"]), (0, [4]))

    def test_main_upload_failure_keeps_topic(self):
        state.save({"pool": [3, 4]})
        code, _ = self.run_main(mock.Mock(return_value=("m", ["a", "b"], ["pexels:1"])), mock.Mock(side_effect=RuntimeError("quota")))
        self.assertEqual((code, state.load()["pool"]), (1, [3, 4]))


if __name__ == "__main__":
    unittest.main()
