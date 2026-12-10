# /// script
# requires-python = ">=3.10"
# dependencies = ["dmgbuild==1.6.7", "Pillow>=11,<13"]
# ///
"""Builds the installer window. You install the game by dragging it down a hole in the beach, where the Applications folder is.

  uv run macos/installer.py "Builds/Burrowbay.app" out.dmg      or a .png, to see only the picture"""
import argparse, math, plistlib, tempfile
from pathlib import Path

import dmgbuild
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WINDOW = (820, 520)
GAME, HOLE = (170, 312), (600, 312)
CREAM, INK, SEA = '#fff6e2', '#17324a', (88, 183, 232)


def font(size): return ImageFont.truetype(str(ROOT / 'game/Assets/Resources/Fonts/LilitaOne.ttf'), size * 2)


def gradient(size, stops):
    """A vertical gradient through (position, colour) stops."""
    w, h = size
    col = Image.new('RGB', (1, h))
    for y in range(h):
        t = y / (h - 1)
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t0 <= t <= t1:
                k = (t - t0) / max(1e-6, t1 - t0)
                col.putpixel((0, y), tuple(round(a + (b - a) * k) for a, b in zip(c0, c1)))
                break
    return col.resize(size)


def plate(canvas, x, y, w, h=26, colour=CREAM):
    """A label holder, so the name under an icon can be read in light and dark mode."""
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([2 * (x - w / 2) - 5, 2 * (y - h / 2) - 5, 2 * (x + w / 2) + 5, 2 * (y + h / 2) + 5], 30, fill='#8d5f34')
    d.rounded_rectangle([2 * (x - w / 2), 2 * (y - h / 2), 2 * (x + w / 2), 2 * (y + h / 2)], 26, fill=colour)


def picture():
    W, H = WINDOW[0] * 2, WINDOW[1] * 2
    shore = 0.36
    im = gradient((W, H), [(0, (127, 205, 240)), (shore - .06, SEA), (shore, (64, 150, 205)), (shore, (232, 200, 138)), (1, (214, 168, 98))]).convert('RGBA')
    # the sand, from the game's own texture
    sand = Image.open(ROOT / 'art/previews/Deep/tile_s1.png').convert('RGBA')
    tile = sand.crop((0, 0, sand.width // 3, sand.height // 3)).resize((420, 420), Image.LANCZOS)
    layer = Image.new('RGBA', (W, H))
    for x in range(0, W, 420):
        for y in range(round(H * shore), H, 420): layer.paste(tile, (x, y))
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).rectangle([0, H * shore, W, H], fill=110)
    im.paste(layer, (0, 0), m)
    # a line of surf where the sea meets the sand
    d = ImageDraw.Draw(im)
    y0 = H * shore
    d.line([(x, y0 + 6 + 5 * math.sin(x / 38)) for x in range(0, W + 4, 4)], fill=(255, 255, 255), width=10)
    # the hole
    hx, hy, rw, rh = HOLE[0] * 2, HOLE[1] * 2 + 10, 230, 140
    hole = Image.new('L', (W, H), 0)
    ImageDraw.Draw(hole).ellipse([hx - rw, hy - rh, hx + rw, hy + rh], fill=255)
    deep = gradient((W, H), [(0, (90, 60, 40)), ((hy - rh) / H, (90, 60, 40)), (hy / H, (36, 24, 30)), ((hy + rh) / H, (14, 10, 22)), (1, (14, 10, 22))])
    im.paste(deep, (0, 0), hole)
    glow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(glow).ellipse([hx - 120, hy + 30, hx + 120, hy + 120], fill=150)
    im.paste((255, 140, 200), (0, 0), glow.filter(ImageFilter.GaussianBlur(40)))
    d.ellipse([hx - rw, hy - rh, hx + rw, hy + rh], outline=(141, 95, 52), width=14)
    # the logo, and a dotted path from the game to the hole
    logo = Image.open(ROOT / 'site/img/logo.png').convert('RGBA')
    logo.thumbnail((760, 260), Image.LANCZOS)
    im.alpha_composite(logo, (W // 2 - logo.width // 2, 40))
    ax, bx = GAME[0] * 2 + 120, hx - rw - 30
    for i in range(9):
        t = (i + .5) / 9
        x, y = ax + (bx - ax) * t, GAME[1] * 2 - 30 - 150 * math.sin(math.pi * t)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=INK)
    d.polygon([(bx + 8, GAME[1] * 2 - 22), (bx - 28, GAME[1] * 2 - 44), (bx - 18, GAME[1] * 2 - 4)], fill=INK)
    d.text((W // 2, H - 90), 'Drag it down the hole', font=font(22), anchor='mm', fill=CREAM, stroke_width=6, stroke_fill=INK)
    plate(im, GAME[0], GAME[1] + 65, 130)
    plate(im, HOLE[0], HOLE[1] + 65, 112)
    return im.convert('RGB')


def build(app, output):
    with (app / 'Contents/Info.plist').open('rb') as file: icon = plistlib.load(file)['CFBundleIconFile']
    with tempfile.TemporaryDirectory() as tmp:
        im = picture()
        im.resize(WINDOW, Image.LANCZOS).save(f'{tmp}/beach.png', dpi=(72, 72))
        im.save(f'{tmp}/beach@2x.png', dpi=(144, 144))
        dmgbuild.build_dmg(str(output), 'Burrowbay', settings={
            'format': 'UDZO', 'filesystem': 'HFS+', 'files': [str(app)], 'symlinks': {'Applications': '/Applications'},
            'icon': str(app / 'Contents/Resources' / icon), 'icon_locations': {app.name: GAME, 'Applications': HOLE},
            'window_rect': ((180, 120), WINDOW), 'background': f'{tmp}/beach.png', 'default_view': 'icon-view', 'icon_size': 92,
            'text_size': 13, 'show_toolbar': False, 'show_sidebar': False})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('app', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.suffix == '.png': picture().save(args.output)
    else: build(args.app.resolve(), args.output.resolve())
