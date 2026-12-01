"""Deliverable 3: numbered contact sheet (one representative still per shot) + shot list."""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(__file__), "..", "deliverables", "shots")
os.makedirs(os.path.join(OUT, "stills"), exist_ok=True)
PAPER = (246, 231, 198)
INKC = (23, 11, 8)
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"


def still(i):
    from film import shots as SH
    from animy.compositor import render
    from animy.post import finish
    S = SH.layout()
    s = S[i]
    d = s.t1 - s.t0
    t = d * s.rep
    im = render(SH.scene_at(s, t))
    im = Image.fromarray(finish(np.array(im), s.t0 + t))
    path = os.path.join(OUT, "stills", f"shot_{s.n:02d}.png")
    im.save(path)
    return i, path


def main(only=None):
    from film import shots as SH
    S = SH.layout()
    idx = only if only is not None else list(range(len(S)))
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(still, idx))
    # sheet: 6 columns
    cols, tw, th = 6, 360, 640
    rows = (len(S) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + 30) + 50, 200 + rows * (th + 120)), PAPER)
    d = ImageDraw.Draw(sheet)
    d.text((40, 40), "CONTACT SHEET - He Lost All Ten Heads for One Stolen Queen", font=ImageFont.truetype(SERIF, 46), fill=INKC)
    d.text((40, 110), "One representative still per shot, in order.  Timing is estimated until the voiceover is uploaded.",
           font=ImageFont.truetype(SANS, 26), fill=(90, 50, 40))
    f1 = ImageFont.truetype(SERIF, 30)
    f2 = ImageFont.truetype(SANS, 19)
    for k, s in enumerate(S):
        x = 40 + (k % cols) * (tw + 30)
        y = 180 + (k // cols) * (th + 120)
        im = Image.open(os.path.join(OUT, "stills", f"shot_{s.n:02d}.png")).resize((tw, th), Image.LANCZOS)
        sheet.paste(im, (x, y))
        d.rectangle([x - 2, y - 2, x + tw + 1, y + th + 1], outline=INKC, width=3)
        d.rectangle([x, y, x + 62, y + 44], fill=INKC)
        d.text((x + 8, y + 4), f"{s.n:02d}", font=f1, fill=(255, 226, 26))
        d.text((x, y + th + 8), f"{s.t0:05.2f}-{s.t1:05.2f}s  {s.framing}", font=f2, fill=INKC)
        cl = s.clause if len(s.clause) < 40 else s.clause[:38] + "..."
        d.text((x, y + th + 34), cl, font=f2, fill=(90, 50, 40))
    sheet.save(os.path.join(OUT, "contact_sheet.png"))
    # shot list markdown
    lines = ["# Shot list - He Lost All Ten Heads for One Stolen Queen", "",
             "Timing is estimated from the script at ~3.5 words/s; it will be re-locked to the recorded voiceover.", "",
             "| # | Time | Clause | Set | Framing | Subject | Expression | Body action | Camera | 2nd-character reaction |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for s in S:
        lines.append(f"| {s.n} | {s.t0:.2f}-{s.t1:.2f} ({s.t1 - s.t0:.1f}s) | {s.clause} | {s.set} | {s.framing} | {s.subject} | "
                     f"{s.expression} | {s.action} | {s.camera} | {s.reaction or '-'} |")
    with open(os.path.join(OUT, "shot_list.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("ok", len(S))


if __name__ == "__main__":
    only = [int(a) - 1 for a in sys.argv[1:]] or None
    main(only)
