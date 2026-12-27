"""
Video producer for RoarRhythm.
Produces landscape main video + 2 portrait shorts.
No Google Drive dependency — works standalone in GitHub Actions.
"""

import os
import re
import shutil
import signal
import subprocess
import textwrap
import time
import requests
import glob
from pathlib import Path

import relevance
from subjects import MUST, REJECT

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
PIXABAY_KEY = os.environ.get('PIXABAY_KEY', '')
PEXELS_KEY = os.environ.get('PEXELS_KEY', '')
FONT_PATH = '/tmp/Montserrat-Bold.ttf'
MIN_MAIN_CLIPS = 5
CLIP_TIMEOUT = 180   # seconds to encode one 12s clip (normally 5-15)
FALLBACK_FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
WORK_DIR = Path('/tmp/roarrhythm')

def fetch(url, dest, headers=None, attempts=3, max_seconds=300):
    """Download url to dest. Waits and retries when the CDN rate-limits (429) or fails."""
    for attempt in range(1, attempts + 1):
        wait = 15 * attempt
        try:
            deadline = time.monotonic() + max_seconds
            with requests.get(url, headers=headers or HEADERS, stream=True, timeout=60) as r:
                if r.status_code == 429 or r.status_code >= 500:
                    after = r.headers.get("Retry-After", "")
                    if after.isdigit():
                        wait = min(int(after), 90)
                r.raise_for_status()
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(1024 * 1024):
                        f.write(chunk)
                        if time.monotonic() > deadline:
                            raise TimeoutError(f"download exceeded {max_seconds}s")
            return
        except requests.HTTPError as e:
            code = e.response.status_code
            if attempt == attempts or (code != 429 and code < 500):
                raise
        except (requests.RequestException, TimeoutError):
            if attempt == attempts:
                raise
        time.sleep(wait)

def setup():
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    # Install font
    if not Path(FONT_PATH).exists():
        try:
            fetch('https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-Bold.ttf',
                  FONT_PATH)
        except Exception as e:
            print(f"Font download failed ({e}); using {FALLBACK_FONT}")
            shutil.copy(FALLBACK_FONT, FONT_PATH)
    print("Setup complete")

def run_ffmpeg(cmd, timeout=900):
    """Run FFmpeg with a hard time limit. The whole process group is killed:
    killing only the shell would leave FFmpeg running and block forever."""
    p = subprocess.Popen(cmd, shell=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                         text=True, errors='replace', start_new_session=True)
    try:
        _, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        raise RuntimeError(f"FFmpeg exceeded {timeout}s")
    if p.returncode != 0:
        print(f"FFmpeg error: {err[-400:]}")
        raise RuntimeError("FFmpeg failed")

def check_video(path, min_seconds, max_seconds):
    """Refuse to upload a broken file."""
    out = subprocess.run(
        ['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type',
         '-of', 'csv=p=0', str(path)],
        capture_output=True, text=True, timeout=120).stdout
    dur = get_duration(path)
    if 'video' not in out or 'audio' not in out or not min_seconds <= dur <= max_seconds:
        raise RuntimeError(f"Bad output {Path(path).name}: {dur:.0f}s, streams {out.split()}")

def get_duration(path):
    r = subprocess.run(
        ['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
         '-of', 'csv=p=0', str(path)],
        capture_output=True, text=True, timeout=120
    )
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0

def make_music(dest):
    """Last resort when no track can be downloaded: a soft pad made by FFmpeg."""
    tone = "+".join(f"0.09*sin(2*PI*{f}*t)*(0.6+0.4*sin(2*PI*t/{p}))"
                    for f, p in ((110, 17), (164.81, 23), (220, 13), (277.18, 19), (329.63, 29)))
    subprocess.run(
        ["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
         f"aevalsrc='{tone}|{tone}':s=44100:d=180", "-af",
         "lowpass=f=900,aecho=0.8:0.7:900|1400:0.35|0.25,afade=t=in:d=4,afade=t=out:st=176:d=4,volume=1.6",
         "-b:a", "192k", str(dest)], check=True, timeout=180)


def download_music(music_url):
    music_path = WORK_DIR / 'music.mp3'
    if music_path.exists() and get_duration(music_path) > 30:
        return str(music_path)
    print("Downloading music...")
    try:
        subprocess.run(
            ['yt-dlp', '-x', '--audio-format', 'mp3', '--audio-quality', '0',
             '-o', str(WORK_DIR / 'music.%(ext)s'), '--no-playlist', music_url],
            capture_output=True, text=True, timeout=120
        )
        if music_path.exists():
            print(f"Music downloaded: {get_duration(music_path):.1f}s")
            return str(music_path)
    except Exception as e:
        print(f"yt-dlp failed: {e}")
    # CDN fallback
    from topics import MUSIC_FALLBACK_URLS
    for url in MUSIC_FALLBACK_URLS:
        try:
            fetch(url, music_path, max_seconds=120)
            if get_duration(music_path) > 30:
                print(f"Music from CDN: {get_duration(music_path):.1f}s")
                return str(music_path)
        except Exception:
            continue
    print("No track could be downloaded; using a generated pad")
    make_music(music_path)
    return str(music_path)

# ─── SEARCH ─────────────────────────────────────────────────────────────────

SEARCH_ERRORS = []     # filled when a stock site does not answer


def api_get(url, **kw):
    """Search request; waits when the site asks for a pause (429)."""
    for wait in (20, 45, 0):
        r = requests.get(url, timeout=30, **kw)
        if r.status_code != 429 or not wait:
            break
        time.sleep(wait)
    r.raise_for_status()
    return r


class NoFootage(RuntimeError):
    """Too few clips that really show the topic and were not used recently."""


def _best_file(files, side, target):
    """Smallest file that covers the output size, else the largest one."""
    files = sorted(files, key=lambda f: f.get(side) or 0)
    return next((f for f in files if (f.get(side) or 0) >= target), files[-1])


def search_pixabay(queries, min_duration):
    """Landscape clips with their tags as 'text'. Relevance is judged later."""
    clips = []
    for q in queries:
        try:
            r = api_get("https://pixabay.com/api/videos/", params={
                "key": PIXABAY_KEY, "q": q, "per_page": 100, "safesearch": "true",
                "video_type": "film", "min_width": 1280})
            for hit in r.json().get("hits", []):
                files = [f for f in hit.get("videos", {}).values()
                         if f.get("url") and (f.get("width") or 0) >= 1280
                         and f["width"] >= 1.5 * (f.get("height") or 1)]
                if files and hit.get("duration", 0) >= min_duration and not hit.get("isAiGenerated"):
                    clips.append({"id": hit["id"], "url": _best_file(files, "width", 1920)["url"],
                                  "duration": hit["duration"], "source": "pixabay",
                                  "text": hit.get("tags", ""), "author": hit.get("user_id")})
        except Exception as e:
            SEARCH_ERRORS.append("Pixabay")
            print(f"Pixabay search '{q}': {type(e).__name__}")
    return clips


def search_pexels(queries, min_duration, orientation="landscape"):
    """Clips with the words of their page address as 'text'."""
    clips = []
    side, least = ("width", 1280) if orientation == "landscape" else ("height", 1280)
    for q in queries if PEXELS_KEY else []:
        try:
            r = requests.get("https://api.pexels.com/videos/search", timeout=30,
                             headers={"Authorization": PEXELS_KEY},
                             params={"query": q, "per_page": 80, "orientation": orientation})
            r.raise_for_status()
            for v in r.json().get("videos", []):
                files = [f for f in v.get("video_files", [])
                         if f.get("link") and f.get("file_type") == "video/mp4"
                         and (f.get(side) or 0) >= least]
                if files and v.get("duration", 0) >= min_duration:
                    clips.append({"id": v["id"], "url": _best_file(files, side, 1920)["link"],
                                  "duration": v["duration"], "source": "pexels",
                                  "text": relevance.pexels_text(v.get("url", "")),
                                  "author": (v.get("user") or {}).get("id")})
        except Exception as e:
            SEARCH_ERRORS.append("Pexels")
            print(f"Pexels search '{q}': {type(e).__name__}")
    return clips


# ─── NORMALIZATION ───────────────────────────────────────────────────────────

def check_clip(path):
    """Refuse clips with black bars built into the picture, and HDR ones (they look grey)."""
    trc = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=color_transfer", "-of", "default=nw=1", str(path)],
        capture_output=True, text=True, timeout=60).stdout
    info = dict(x.split("=", 1) for x in trc.split() if "=" in x)
    if info.get("color_transfer") in ("smpte2084", "arib-std-b67"):
        raise RuntimeError("HDR clip")
    # Squeezed to 640x360 so that rotated clips need no special care
    out = subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-t", "6", "-i", str(path),
         "-vf", "fps=2,scale=640:360,cropdetect=limit=22:round=2:reset=0", "-an", "-f", "null", "-"],
        capture_output=True, text=True, errors="replace", timeout=120).stderr
    found = re.findall(r"x1:(-?\d+) x2:(-?\d+) y1:(-?\d+) y2:(-?\d+)", out)
    if not found:
        return
    x1, x2, y1, y2 = map(int, found[-1])
    left, right, top, bottom = x1, 639 - x2, y1, 359 - y2
    # Real bars are equal on both sides while the other axis is complete;
    # a dark sky, ground or night scene is not
    if (min(left, right) > 20 and abs(left - right) <= 8 and top + bottom < 8) or \
            (min(top, bottom) > 12 and abs(top - bottom) <= 6 and left + right < 8):
        raise RuntimeError("black bars")


def check_brightness(path):
    """Refuse scenes that are practically black for a third of the time or more."""
    out = subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(path), "-vf",
         "fps=1,scale=160:90,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
         "-an", "-f", "null", "-"], capture_output=True, text=True, timeout=180).stdout
    luma = [float(x) for x in re.findall(r"YAVG=([\d.]+)", out)]
    if luma and sum(y < 21 for y in luma) >= len(luma) / 3:      # 16 is pure black
        raise RuntimeError("too dark")


def normalize(clips, max_clips, portrait=False, trim=12):
    """Download and reframe clips (no sound) until there are max_clips good ones.
    Returns [(path, duration, clip)]; bad clips are skipped."""
    w, h, tag = (1080, 1920, 'P') if portrait else (1920, 1080, 'L')
    done = []
    for clip in clips[:max_clips * 2]:
        if len(done) >= max_clips:
            break
        i = len(done)
        norm = WORK_DIR / f'norm_{tag}_{i:02d}.mp4'
        raw = WORK_DIR / 'raw.mp4'
        print(f"  [{tag}{i+1:02d}] {relevance.key(clip)} [{clip['text'][:70]}]", end=' ', flush=True)
        try:
            fetch(clip['url'], raw, attempts=2)
            check_clip(raw)
            run_ffmpeg(
                f'ffmpeg -y -i "{raw}" '
                f'-vf "scale={w}:{h}:force_original_aspect_ratio=increase:out_range=tv:out_color_matrix=bt709,'
                f'crop={w}:{h},setsar=1,format=yuv420p,'
                f'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709" '
                f'-t {trim} -r 30 -c:v libx264 -preset fast -crf 22 -an '
                f'"{norm}" -loglevel error',
                timeout=CLIP_TIMEOUT
            )
            d = get_duration(norm)
            if d < 1:
                raise RuntimeError("empty clip")
            check_brightness(norm)
            done.append((str(norm), d, clip))
            print(f"ok ({d:.1f}s)")
        except Exception as e:
            print(f"SKIP: {e}")
            norm.unlink(missing_ok=True)
        raw.unlink(missing_ok=True)
    return done

# ─── CONCAT ─────────────────────────────────────────────────────────────────

def concat_clips(norm_paths, output_path):
    list_file = WORK_DIR / 'concat.txt'
    with open(list_file, 'w') as f:
        for path, *_ in norm_paths:
            f.write(f"file '{path}'\n")
    run_ffmpeg(f'ffmpeg -y -f concat -safe 0 -i "{list_file}" -c copy "{output_path}" -loglevel error')
    return get_duration(output_path)

# ─── CAPTION HELPERS ─────────────────────────────────────────────────────────

def build_drawtext(captions, norm_paths, final_dur, font_size=50, y_pos='h-170', width=1920, font_path=None):
    font_path = font_path or FONT_PATH
    cum_starts = []
    t = 0.0
    for _, d, *_ in norm_paths:
        cum_starts.append(t)
        t += d

    parts = []
    for i, (start, (_, dur, *_)) in enumerate(zip(cum_starts, norm_paths)):
        if i >= len(captions) or start >= final_dur:
            break
        ts = start + 1.5
        te = min(start + dur - 1.0, final_dur - 0.5)
        if te <= ts:
            te = start + dur
        # Wrap so that no line is wider than the frame; one box per line, centred
        lines = textwrap.wrap(captions[i], width=int(0.86 * width / (font_size * 0.62)))
        for n, line in enumerate(lines):
            txt = WORK_DIR / f'cap_{i:02d}_{n}.txt'     # a file needs no escaping
            txt.write_text(line, encoding='utf-8')
            up = (len(lines) - 1 - n) * int(font_size * 1.55)
            parts.append(
                f"drawtext=fontfile={font_path}:textfile={txt}:expansion=none:"
                f"fontsize={font_size}:fontcolor=white@0.95:"
                f"x=(w-text_w)/2:y={y_pos}-{up}:"
                f"box=1:boxcolor=black@0.5:boxborderw=14:"
                f"shadowx=2:shadowy=2:shadowcolor=black@0.7:"
                f"enable='between(t,{ts:.2f},{te:.2f})'"
            )
    return ','.join(parts)

# ─── PRODUCE ─────────────────────────────────────────────────────────────────

def render(clips, captions, music, output, max_len, music_start, font_size, y_pos, width):
    combined = str(WORK_DIR / 'combined.mp4')
    # FFmpeg hung on GitHub (November 2026) when the picture ended exactly at the
    # requested length while the music was looped without end. So the picture is
    # always a little longer than needed, and the music is a finite file.
    dur = min(concat_clips(clips, combined) - 0.2, max_len)
    text = build_drawtext(captions, clips, dur, font_size=font_size, y_pos=y_pos, width=width)
    if get_duration(music) < music_start + 20:
        music_start = 0
    track = str(WORK_DIR / 'track.wav')
    loops = int((music_start + dur) // get_duration(music)) + 1
    run_ffmpeg(f'ffmpeg -y -stream_loop {loops} -i "{music}" -vn -ss {music_start} '
               f'-t {dur + 1:.2f} -ac 2 -ar 44100 "{track}" -loglevel error', timeout=120)
    print(f"Rendering {Path(output).name} ({dur:.0f}s, {len(clips)} clips)...")
    run_ffmpeg(
        f'ffmpeg -y -i "{combined}" -i "{track}" -filter_complex '
        f'"[1:a]volume=0.70,'
        f'afade=t=out:st={dur - 2:.2f}:d=2[aout];'
        f'[0:v]fade=t=in:st=0:d=1,fade=t=out:st={dur - 2:.2f}:d=2,{text}[vout]" '
        f'-map "[vout]" -map "[aout]" -t {dur:.2f} '
        f'-c:v libx264 -preset fast -crf 20 -c:a aac -b:a 192k '
        f'-movflags +faststart "{output}" -loglevel error',
        timeout=600
    )
    return output


def find_clips(topic, idx, used):
    """On-topic landscape and portrait clips, new ones first."""
    SEARCH_ERRORS.clear()
    must = MUST[idx]
    reject = list(topic.get('excluded_tags', [])) + REJECT.get(idx, [])
    # A word of the subject itself must never be excluded
    subject = set(relevance.words(must))
    reject = [r for r in reject if not subject & set(relevance.words(r))]
    wide = relevance.select(search_pixabay(topic['queries_landscape'], 5)
                            + search_pexels(topic['queries_landscape'], 5), must, used, reject)
    tall = relevance.select(search_pexels(topic['queries_portrait'], 5, 'portrait'), must, used, reject)
    print(f"On-topic clips: {len(wide)} wide, {len(tall)} tall")
    return wide, tall


def produce(topic, idx, used):
    """Main video plus up to two Shorts; no clip appears twice.
    Returns (main_path, [short_paths], clip_keys)."""
    wide, tall = find_clips(topic, idx, used)
    if len(wide) < MIN_MAIN_CLIPS or len(wide) + len(tall) < MIN_MAIN_CLIPS + 3:
        if SEARCH_ERRORS:
            raise RuntimeError(f"Search is down: {sorted(set(SEARCH_ERRORS))}")
        raise NoFootage(f"only {len(wide)} wide and {len(tall)} tall new on-topic clips")

    print("\n=== MAIN VIDEO (landscape 16:9) ===")
    # With little footage, keep some of it back for the Shorts
    n_main = 12 if len(tall) >= 9 else max(MIN_MAIN_CLIPS, min(12, len(wide) - 6))
    main = normalize(wide, n_main)
    if len(main) < MIN_MAIN_CLIPS:
        raise NoFootage(f"only {len(main)} usable landscape clips")
    music = download_music(topic['music_url'])
    main_path = render(main, topic['captions_main'], music, str(WORK_DIR / 'FINAL_main.mp4'),
                       95, 0, 50, 'h-170', 1920)
    check_video(main_path, 15, 100)

    print("\n=== SHORTS (portrait 9:16) ===")
    taken = {relevance.key(c) for _, _, c in main}
    pool = [c for c in tall + wide if relevance.key(c) not in taken]
    short_clips = normalize(pool, 9, portrait=True)
    shorts = []
    split = 5 if len(short_clips) >= 8 else len(short_clips) if len(short_clips) < 6 else 3
    for n, part in enumerate((short_clips[:split], short_clips[split:]), 1):
        if sum(d for _, d, _ in part) < 10:
            continue          # better one good Short than a second one with repeated clips
        try:              # the main video is ready: never throw it away for a Short
            out = render(part, topic[f'captions_short{n}'], music, str(WORK_DIR / f'SHORT{n}.mp4'),
                         57, 25 * n, 60, 'h-420', 1080)
            check_video(out, 8, 60)
            shorts.append(out)
        except Exception as e:
            print(f"Short {n} could not be built: {e}")
    return main_path, shorts, [relevance.key(c) for _, _, c in main + short_clips]

# ─── CLEANUP ─────────────────────────────────────────────────────────────────

def cleanup():
    patterns = [
        str(WORK_DIR / 'raw_*.mp4'),
        str(WORK_DIR / 'norm_*.mp4'),
        str(WORK_DIR / 'combined_*.mp4'),
        str(WORK_DIR / 'combined.mp4'),
        str(WORK_DIR / 'cap_*.txt'),
        str(WORK_DIR / 'track.wav'),
        str(WORK_DIR / 'concat.txt'),
        str(WORK_DIR / 'music.mp3'),
    ]
    removed = 0
    for pat in patterns:
        for f in glob.glob(pat):
            try:
                os.remove(f)
                removed += 1
            except Exception:
                pass
    print(f"Cleanup: {removed} temp files removed")
