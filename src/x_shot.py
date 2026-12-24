"""A post on X exactly as X itself draws it: a picture of its official embed (what a web page shows when it
embeds the post), taken with a headless Edge or Chrome. Nothing about the post's look is ours.

Run:  python3 src/x_shot.py POST_ID OUT.jpg
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

EMBED = "https://platform.twitter.com/embed/Tweet.html?id={id}&lang=ar&theme=light&dnt=true"
WIDTH, HEIGHT, SCALE = 550, 1500, 1.6   # the embed's full width; tall enough for a portrait picture
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "google-chrome", "chromium", "microsoft-edge",
]


def browser():
    for b in BROWSERS:
        if os.path.isfile(b) or shutil.which(b):
            return b
    return None


def shot(post_id, out):
    """True when the post was pictured whole into `out`; False (and nothing written) otherwise."""
    exe = browser()
    if not exe:
        return False
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        png = Path(tmp) / "post.png"
        try:
            subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/profile",
                            f"--window-size={WIDTH},{HEIGHT}", f"--force-device-scale-factor={SCALE}",
                            "--virtual-time-budget=20000", f"--screenshot={png}", EMBED.format(id=post_id)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=50)
        except subprocess.TimeoutExpired:
            return False
        if not png.is_file():
            return False
        im = Image.open(png).convert("RGB")
    # the card ends where the blank page begins
    box = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((im.width // 2, im.height - 2)))).getbbox()
    if not box or box[3] < 300 * SCALE:   # an error page or an empty card
        return False
    im = im.crop((0, 0, im.width, min(im.height, box[3])))
    if grey_blocks(im):
        return False
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "JPEG", quality=88, optimize=True, progressive=True)
    return True


def grey_blocks(im):
    """X paints a picture's place in this grey until the picture arrives."""
    small = im.resize((55, max(1, round(im.height * 55 / im.width))), Image.NEAREST)
    px = list(small.getdata())
    grey = sum(1 for p in px if all(abs(a - b) <= 3 for a, b in zip(p, (207, 217, 222))))
    return grey > len(px) * .03


if __name__ == "__main__":
    sys.exit(0 if shot(sys.argv[1], sys.argv[2]) else 1)
