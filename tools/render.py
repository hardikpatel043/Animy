"""Render the film: per-shot MP4s (libx264 CRF 17, transition frames included),
concat demuxer with stream copy, then mux the voiceover with video copied.

usage: python3 tools/render.py [--shots 4 5] [--audio audio/voiceover.wav] [--out deliverables/film.mp4]
"""
import argparse
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(__file__), "..")
BUILD = os.path.join(ROOT, "build", "shots")
FONT = os.path.join(ROOT, "assets", "fonts", "Fredoka.ttf")
FPS = 30
CAP = (255, 226, 26)
CAP_EDGE = (23, 11, 8)

_font = None


def font():
    global _font
    if _font is None:
        _font = ImageFont.truetype(FONT, 84)
        try:
            _font.set_variation_by_axes([700, 110])   # wght, wdth -> bold, slightly wide
        except Exception:
            try:
                _font.set_variation_by_name("Bold")
            except Exception:
                pass
    return _font


def caption(img, caps, t):
    """Burn the active caption chunk: lower middle, dim for its first 3 frames."""
    for t0, t1, text in caps:
        if t0 <= t < t1:
            f = int(round((t - t0) * FPS))
            k = 0.5 if f < 3 else 1.0
            col = tuple(int(c * k + (1 - k) * 60) for c in CAP)
            d = ImageDraw.Draw(img)
            text = text.upper()
            # wrap into at most two lines
            words = text.split()
            lines = [text]
            if d.textlength(text, font=font()) > 900 and len(words) > 1:
                lines = [" ".join(words[:len(words) // 2 + 1]), " ".join(words[len(words) // 2 + 1:])]
            y = 1470
            for ln in lines:
                w = d.textlength(ln, font=font())
                d.text(((1080 - w) / 2, y), ln, font=font(), fill=col, stroke_width=9, stroke_fill=CAP_EDGE)
                y += 100
            break
    return img


def render_shot(args):
    i, out_dir, with_caps = args
    from film import shots as SH, script as SC
    from animy.compositor import render
    from animy.post import finish
    S = SH.layout()
    caps = SC.captions() if with_caps else []
    s = S[i]
    path = os.path.join(out_dir, f"shot_{s.n:02d}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                           "-r", str(FPS), path], stdin=subprocess.PIPE)
    for f in range(s.f0, s.f1):
        tg = f / FPS
        tl = tg - s.t0
        im = render(SH.scene_at(s, tl))
        im = Image.fromarray(finish(np.array(im), tg))
        im = caption(im, caps, tg)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    ff.wait()
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", nargs="*", type=int)
    ap.add_argument("--audio")
    ap.add_argument("--out", default=os.path.join(ROOT, "deliverables", "film.mp4"))
    ap.add_argument("--nocaps", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    from film import shots as SH
    S = SH.layout()
    idx = [n - 1 for n in a.shots] if a.shots else list(range(len(S)))
    os.makedirs(BUILD, exist_ok=True)
    # longest shots first for better packing
    order = sorted(idx, key=lambda i: -(S[i].f1 - S[i].f0))
    with ProcessPoolExecutor(a.workers) as ex:
        paths = dict(zip(order, ex.map(render_shot, [(i, BUILD, not a.nocaps) for i in order])))
    lst = os.path.join(BUILD, "concat.txt")
    with open(lst, "w") as f:
        for i in range(len(S)):
            pth = paths.get(i, os.path.join(BUILD, f"shot_{S[i].n:02d}.mp4"))
            f.write(f"file '{os.path.abspath(pth)}'\n")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    silent = a.out.replace(".mp4", "_video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    if a.audio:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", a.audio, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-af", "apad", "-c:a", "aac", "-b:a", "192k", "-shortest", a.out], check=True)
    else:
        os.replace(silent, a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
