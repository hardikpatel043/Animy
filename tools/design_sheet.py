"""Deliverable 2: visual design sheet (cast, sets, locked palette)."""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from animy.ink import Pen, svg_doc
from animy.raster import rasterize
from animy.face import expr
from animy import palette as PAL
from animy.cast import rama, sita, hanuman, ravana, vibhishana, extras as X
from animy import sets as S
from animy.post import finish

OUT = os.path.join(os.path.dirname(__file__), "..", "deliverables", "design")
os.makedirs(OUT, exist_ok=True)
PAPER = (246, 231, 198)
INKC = (23, 11, 8)
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
SANSR = "/usr/share/fonts/opentype/inter/Inter-Regular.otf" if os.path.exists("/usr/share/fonts/opentype/inter/Inter-Regular.otf") else SANS


def F(path, size):
    return ImageFont.truetype(path, size)


def svg_tile(body, w, h):
    return rasterize(svg_doc(body, w, h), 1)


def fit(im, bw, bh, pad=6):
    """Crop to the drawing's alpha bbox and scale to fit (bw, bh) centred, bottom-aligned."""
    bb = im.getchannel("A").getbbox()
    im = im.crop(bb)
    k = min((bw - 2 * pad) / im.width, (bh - 2 * pad) / im.height)
    im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    out.paste(im, ((bw - im.width) // 2, bh - pad - im.height), im)
    return out


CHARS = {
    "rama": (rama, ["calm", "blink", "resolve", "anger", "joy", "shock", "grief"], 1.6, ("open", "grip")),
    "sita": (sita, ["calm", "blink", "joy", "fear", "shock", "grief", "anger"], 1.75, ("open", "relaxed")),
    "hanuman": (hanuman, ["neutral", "blink", "joy", "anger", "smug", "shock", "fear"], 1.3, ("open", "fist")),
    "ravana": (ravana, ["neutral", "blink", "smug", "anger", "shout", "shock", "fear"], 1.08, ("relaxed", "point")),
    "vibhishana": (vibhishana, ["neutral", "blink", "grief", "fear", "whisper", "shock", "joy"], 1.3, ("open", "point")),
}
HEAD_Y = {"rama": 80, "sita": 70, "hanuman": 40, "ravana": 120, "vibhishana": 0}


def head_tile(args):
    key, ex, sc = args
    mod = CHARS[key][0]
    p = Pen(2.0, 700, 760)
    big = svg_tile(mod.HEAD.draw(p, expr(ex)), 1400, 1400)
    return (key, ex), fit(big, 360, 430)


def hands_tile(key):
    mod = CHARS[key][0]
    lit_v, sh_v = CHARS[key][3]
    W, H = 380, 440
    a = mod.hand_draw(-1, True)(Pen(1.9, 105, 120), lit_v)
    b = mod.hand_draw(1, False)(Pen(1.9, 275, 120), sh_v)
    return key, svg_tile(a + b, W, H)


BODY = {"rama": (1.0, 430, 520), "sita": (1.05, 430, 560), "hanuman": (0.98, 410, 560), "ravana": (0.58, 430, 640),
        "vibhishana": (0.92, 430, 560)}


def body_tile(key):
    mod = CHARS[key][0]
    pose = {"var": {"head": "joy"}} if key == "hanuman" else {}
    big = svg_tile(mod.build().assemble_svg(pose, 1100, 1700, 1.0), 2200, 2200)
    return key, fit(big, 840, 900)


def label(d, xy, text, size=34, font=SERIF, fill=INKC, anchor="la"):
    d.text(xy, text, font=F(font, size), fill=fill, anchor=anchor)


def header(img, title, sub):
    d = ImageDraw.Draw(img)
    label(d, (80, 60), title, 64)
    label(d, (80, 140), sub, 30, SANS, (90, 50, 40))
    d.line([(80, 190), (img.width - 80, 190)], fill=INKC, width=4)


NOTES = {
    "rama": ("RAMA", "Tall, lean, blue-skinned (traditional). Matted top-knot, tilak, bark-cloth dhoti, rudraksha beads, "
             "sacred thread, a gold bow taller than he is. Dignified proportions: no age folds."),
    "sita": ("SITA", "Slender. Very long plait to the knees (her read across a room), madder sari with saffron brocade "
             "border, gold jhumkas, nose ring, maang tikka - the jewels she will drop."),
    "hanuman": ("HANUMAN", "Barrel chest, swollen heroic jaw (his name means 'jaw'), saffron fur with directional ticks, "
                "gold mace, tail that never stops moving. Cheerful, never comic-grotesque."),
    "ravana": ("RAVANA", "Huge pear silhouette, ten crowned heads - each with its own opinion. Jowls, double chin, stacked "
               "eye bags, barbed hooked moustache, brocade robe of medallions and scrolls."),
    "vibhishana": ("VIBHISHANA", "Ravana's brother. Reed-thin and very tall, long neck, pointed ears, pale forked beard, "
                   "worried brows, Rama-devotee tilak. Cream robe, cobalt shawl."),
}


def wrap(text, font, width):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if font.getlength(t) > width:
            lines.append(cur)
            cur = w
        else:
            cur = t
    lines.append(cur)
    return lines


def cast_page(keys, heads, hands, bodies, title, fname):
    rowh = 1140
    img = Image.new("RGB", (2400, 240 + rowh * len(keys)), PAPER)
    header(img, title, "He Lost All Ten Heads for One Stolen Queen  -  design sheet  -  every line drawn in code")
    d = ImageDraw.Draw(img)
    for r, key in enumerate(keys):
        y0 = 230 + r * rowh
        name, note = NOTES[key]
        label(d, (80, y0), name, 54)
        f = F(SANS, 24)
        for i, ln in enumerate(wrap(note, f, 780)):
            d.text((80, y0 + 70 + i * 32), ln, font=f, fill=(70, 40, 30))
        b = bodies[key]
        img.paste(b, (30, y0 + 180), b)
        exs = CHARS[key][1]
        for i, ex in enumerate(exs + ["hands"]):
            cx = 900 + (i % 4) * 370
            cy = y0 + 40 + (i // 4) * 540
            tile = hands[key] if ex == "hands" else heads[(key, ex)]
            img.paste(tile, (cx, cy), tile)
            label(d, (cx + 190, cy + 460), "hands: lit / shaded" if ex == "hands" else ex, 28, SANS, (90, 50, 40), anchor="ma")
        d.line([(80, y0 + rowh - 30), (2320, y0 + rowh - 30)], fill=(200, 170, 140), width=2)
    img.save(os.path.join(OUT, fname))
    return img


# ----------------------------------------------------------- extras page
def extras_tiles():
    T = {}
    T["monkeys"] = svg_tile("".join(X.monkey(Pen(1.0, 140 + k * 280, 700), k, ["joy", "neutral", "shock"][k]) for k in range(3)), 860, 760)
    T["demons"] = svg_tile(X.demon(Pen(0.95, 230, 900), 0, "anger") + X.demon(Pen(0.95, 600, 900), 1, "smug"), 860, 960)
    T["jatayu"] = svg_tile(X.jatayu(Pen(0.95, 430, 900), wings=0.85, expr_name="anger"), 860, 960)
    T["deer"] = svg_tile(X.deer(Pen(1.05, 260, 600)), 760, 680)
    T["chariot"] = svg_tile(X.chariot(Pen(0.95, 430, 520)), 860, 660)
    props = (X.jewel_bundle(Pen(1.6, 130, 180)) + X.ring(Pen(1.5, 350, 200)) + X.stone(Pen(1.0, 580, 200), 3) +
             X.torch(Pen(1.3, 800, 130)) + rama.draw_bow(Pen(0.62, 1000, 260), None) +
             hanuman.draw_mace(Pen(0.85, 1180, 260), None) + X.arrow(Pen(1.2, 520, 560), glow=True))
    T["props"] = svg_tile(props, 1300, 680)
    return T


def extras_page(T):
    img = Image.new("RGB", (2400, 2860), PAPER)
    header(img, "SUPPORTING CAST, EXTRAS & PROPS", "Extras: one drawing each, breathing bob only; same pen, fewer marks")
    d = ImageDraw.Draw(img)
    items = [("monkeys", (60, 260), "VANARA ARMY - small/round, fat/old, tall/lanky"),
             ("demons", (1000, 220), "RAKSHASA GUARDS - huge & horned / thin & fanged"),
             ("jatayu", (60, 1060), "JATAYU - the old vulture king"),
             ("chariot", (1000, 1240), "RAVANA'S FLYING CHARIOT"),
             ("props", (60, 2080), "PROPS - Sita's jewels, Rama's ring, bridge stone, torch, bow, mace, the arrow"),
             ("deer", (1560, 2080), "THE GOLDEN DEER (a demon in disguise)")]
    for k, (x, y), t in items:
        im = T[k]
        img.paste(im, (x, y), im)
        bb = im.getchannel("A").getbbox()
        label(d, (x + 30, y + bb[3] + 14), t, 28, SANS, (90, 50, 40))
    img.save(os.path.join(OUT, "03_extras_props.png"))


# ------------------------------------------------------------ sets page
SET_NAMES = [("sky", "THE SKY - abduction, day"), ("hermitage", "PANCHAVATI HUT - day"), ("shore", "THE SHORE - Lanka on the horizon"),
             ("lanka", "LANKA - night, salmon light / cobalt shadow"), ("garden", "ASHOKA GARDEN - night"),
             ("hall", "THRONE HALL - one warm shaft, cool room"), ("bridge", "THE BRIDGE - dusk")]


def set_tile(name):
    L = S.SETS[name]()
    body = L["sky"] + L["back"] + L["mid"] + L["fore"]
    vb = (180, 240, 1080, 1920)
    im = rasterize(svg_doc(body, 1080, 1920, vb), 1)
    return name, im


def sets_page(tiles, sample):
    img = Image.new("RGB", (2400, 3900), PAPER)
    header(img, "SETS & LOCKED PALETTE", "Each set is built in sky / back / mid / fore layers for parallax.  Thumbnails show the 9:16 frame.")
    d = ImageDraw.Draw(img)
    for i, (n, t) in enumerate(SET_NAMES):
        im = tiles[n].convert("RGB").resize((486, 864), Image.LANCZOS)
        x = 80 + (i % 4) * 570
        y = 230 + (i // 4) * 960
        img.paste(im, (x, y))
        d.rectangle([x - 2, y - 2, x + 487, y + 865], outline=INKC, width=3)
        label(d, (x, y + 876), t, 24, SANS, (90, 50, 40))
    # finish preview in the 8th slot
    x, y = 80 + 3 * 570, 230 + 960
    im = sample.resize((486, 864), Image.LANCZOS)
    img.paste(im, (x, y))
    d.rectangle([x - 2, y - 2, x + 487, y + 865], outline=INKC, width=3)
    label(d, (x, y + 876), "FILM FINISH PREVIEW (post pass)", 24, SANS, (90, 50, 40))
    # palette
    py = 2200
    label(d, (80, py), "LOCKED PALETTE - five bases", 44)
    for i, (n, c) in enumerate(PAL.BASES):
        x = 80 + i * 450
        d.rectangle([x, py + 80, x + 400, py + 330], fill=c, outline=INKC, width=4)
        label(d, (x, py + 345), n, 30, SANS)
        label(d, (x, py + 385), c.upper(), 26, SANS, (90, 50, 40))
    label(d, (80, py + 470), "Derived tones (mixes of the bases only)", 36)
    groups = [("Skin dark / base / light", [PAL.SKIN["dark"], PAL.SKIN["base"], PAL.SKIN["light"]]),
              ("Rama's blue skin", [PAL.BLUE_SKIN["dark"], PAL.BLUE_SKIN["base"], PAL.BLUE_SKIN["light"]]),
              ("Gold", [PAL.GOLD["dark"], PAL.GOLD["base"], PAL.GOLD["light"]]),
              ("Madder cloth", [PAL.RED["dark"], PAL.RED["base"], PAL.RED["light"]]),
              ("Eye whites (lilac)", [PAL.LILAC]),
              ("Day: sky / sun / blue-violet shadow", [PAL.DAY["sky"], PAL.DAY["sun"], PAL.DAY["shadow"]]),
              ("Night: sky / moon / salmon light / cobalt shadow", [PAL.NIGHT["sky"], PAL.NIGHT["moon"], PAL.NIGHT["light"], PAL.NIGHT["shadow"]]),
              ("Foliage (cobalt+saffron)", [PAL.LEAF["dark"], PAL.LEAF["base"], PAL.LEAF["light"]]),
              ("Ink / fine red ink / caption", [PAL.INK, PAL.FINE, PAL.CAPTION])]
    for i, (n, cs) in enumerate(groups):
        x = 80 + (i % 3) * 760
        y = py + 550 + (i // 3) * 250
        for j, c in enumerate(cs):
            d.rectangle([x + j * 120, y, x + j * 120 + 110, y + 130], fill=c, outline=INKC, width=3)
        label(d, (x, y + 145), n, 24, SANS)
    img.save(os.path.join(OUT, "04_sets_palette.png"))


def finish_sample():
    L = S.SETS["garden"]()
    body = L["sky"] + L["back"] + L["mid"] + L["fore"]
    body += sita.build().assemble_svg({"var": {"head": "grief", "arm_l": -20, "arm_r": 20}}, 760, 2120, 1.0)
    body += hanuman.build().assemble_svg({"var": {"head": "joy"}, "rot": {"arm_r": -10}}, 240, 2140, 0.8)
    im = rasterize(svg_doc(body, 1080, 1920, (180, 240, 1080, 1920)), 1).convert("RGB")
    out = Image.fromarray(finish(np.array(im), 1.0))
    out.save(os.path.join(OUT, "finish_preview_1080x1920.png"))
    return out


if __name__ == "__main__":
    head_jobs = [(k, ex, CHARS[k][2]) for k in CHARS for ex in CHARS[k][1]]
    with ProcessPoolExecutor(4) as ex:
        heads = dict(ex.map(head_tile, head_jobs))
        hands = dict(ex.map(hands_tile, list(CHARS)))
        bodies = dict(ex.map(body_tile, list(CHARS)))
        set_tiles = dict(ex.map(set_tile, [n for n, _ in SET_NAMES]))
        fut = ex.submit(extras_tiles)
        fs = ex.submit(finish_sample)
        T = fut.result()
        sample = fs.result()
    cast_page(["rama", "sita", "hanuman"], heads, hands, bodies, "THE HEROES", "01_heroes.png")
    cast_page(["ravana", "vibhishana"], heads, hands, bodies, "THE HOUSE OF LANKA", "02_lanka.png")
    extras_page(T)
    sets_page(set_tiles, sample)
    print("ok")
