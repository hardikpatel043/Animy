"""SVG -> RGBA via rsvg-convert, with a disk cache."""
import hashlib
import io
import os
import subprocess

from PIL import Image

CACHE = os.environ.get("ANIMY_CACHE", os.path.join(os.path.dirname(__file__), "..", "build", "cache"))
os.makedirs(CACHE, exist_ok=True)


def rasterize(svg, zoom=1.0, cache=True):
    key = hashlib.sha1((svg + f"|{zoom}").encode()).hexdigest()
    path = os.path.join(CACHE, key + ".png")
    if cache and os.path.exists(path):
        try:
            return Image.open(path).convert("RGBA")
        except Exception:
            pass
    p = subprocess.run(["rsvg-convert", "-z", str(zoom), "-f", "png"], input=svg.encode(),
                       capture_output=True, check=True)
    im = Image.open(io.BytesIO(p.stdout)).convert("RGBA")
    if cache:
        tmp = f"{path}.{os.getpid()}.tmp.png"
        im.save(tmp)
        os.replace(tmp, path)
    return im
