"""Preview mode: build the videos, publish nothing, keep contact sheets."""
import base64
import os
import subprocess

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preview")


def make(videos, clips):
    os.makedirs(OUT, exist_ok=True)
    print("PREVIEW clips:", ", ".join(clips))
    for path in videos:
        name = os.path.splitext(os.path.basename(path))[0]
        # one frame every few seconds of the first minutes
        step = 7 if "main" in name.lower() else 4
        if os.path.getsize(path) > 300e6:
            step = 30
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-frames:v", "1", "-q:v", "6",
             "-vf", f"fps=1/{step},scale=320:-2,tile=5x3", os.path.join(OUT, name + ".jpg")],
            check=True, timeout=1200)
        small = subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-i", os.path.join(OUT, name + ".jpg"),
             "-vf", "scale=1100:-2", "-q:v", "9", "-f", "mjpeg", "-"], capture_output=True).stdout
        text = base64.b64encode(small).decode()
        for i in range(0, len(text), 4000):          # readable from the run log too
            print(f"SHEET {name} {text[i:i + 4000]}")
        info = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,width,height",
             "-of", "compact", path], capture_output=True, text=True).stdout
        print("PREVIEW", name, info.replace("\n", " "))
