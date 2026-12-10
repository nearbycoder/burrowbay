"""Compose the raw Blender renders (art/logo/raw/) into the shipped logo, icons and key art, and copy them where the
game and the website load them.  Run after make_logo.py:  python3 art/logo/post.py  [logo icon android key copy]
Needs Pillow (python3 -m pip install pillow, or: uv run --with pillow python art/logo/post.py)."""
import os, sys, shutil, math
from PIL import Image, ImageFilter, ImageChops, ImageDraw, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
RAW = os.path.join(HERE, 'raw')
def raw(n): return Image.open(os.path.join(RAW, n)).convert('RGBA')
def out(*p): return os.path.join(HERE, *p)

def hexc(h, a=255): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4)) + (a,)

def grow(alpha, px):
    """Round dilation of an alpha mask by px pixels (blur + threshold keeps it smooth)."""
    if px <= 0: return alpha
    a = alpha.filter(ImageFilter.GaussianBlur(px*.55))
    return a.point(lambda v: 255 if v > 6 else int(v*255/6))

def stroke_and_shadow(im, stroke=0, stroke_col='#FFF4DA', shadow=(0, 14, 18, 110), shadow_col='#0B1E2C'):
    """Adds a soft drop shadow (dx, dy, blur, alpha) and an optional light outer stroke, on a padded canvas."""
    pad = stroke + abs(shadow[1]) + shadow[2]*2 + 8
    W, H = im.size[0] + pad*2, im.size[1] + pad*2
    base = Image.new('RGBA', (W, H), (0, 0, 0, 0)); body = Image.new('RGBA', (W, H), (0, 0, 0, 0)); body.paste(im, (pad, pad))
    a = body.getchannel('A')
    sil = grow(a, stroke) if stroke else a
    if shadow and shadow[3]:
        sh = Image.new('RGBA', (W, H), hexc(shadow_col, 0))
        sa = sil.filter(ImageFilter.GaussianBlur(shadow[2])).point(lambda v: v*shadow[3]//255)
        sh.putalpha(ImageChops.offset(sa, shadow[0], shadow[1])); base.alpha_composite(sh)
    if stroke:
        st = Image.new('RGBA', (W, H), hexc(stroke_col)); st.putalpha(sil); base.alpha_composite(st)
    base.alpha_composite(body)
    return base.crop(base.getbbox())

def fit_w(im, w): return im.resize((w, round(im.size[1]*w/im.size[0])), Image.LANCZOS)

def save(im, *path, quality=None):
    p = os.path.join(ROOT, *path) if not os.path.isabs(path[0]) else os.path.join(*path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if p.endswith('.jpg'): im.convert('RGB').save(p, quality=quality or 90, optimize=True, progressive=True)
    else: im.save(p, optimize=True)
    print('wrote', os.path.relpath(p, ROOT), im.size)

# ---------------------------------------------------------------- wordmark
def logo():
    im = raw('logo.png'); im = im.crop(im.getbbox())
    full = stroke_and_shadow(im, stroke=10, shadow=(0, 16, 16, 120))
    full = fit_w(full, 2000)
    save(full, out('logo.png'))
    return full

def logo_small(full, w):
    return fit_w(full, w).filter(ImageFilter.UnsharpMask(1.2, 40, 2)) if w < 1000 else fit_w(full, w)

# ---------------------------------------------------------------- icons
def round_mask(size, r):
    m = Image.new('L', (size*4, size*4), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, size*4 - 1, size*4 - 1), r*4, fill=255)
    return m.resize((size, size), Image.LANCZOS)

def icon():
    im = raw('icon.png').convert('RGB').resize((1024, 1024), Image.LANCZOS)
    save(im, out('icon.png'))
    return im

def android():
    back = raw('back.png').convert('RGB').resize((1024, 1024), Image.LANCZOS)
    front = raw('front.png').resize((1024, 1024), Image.LANCZOS)
    save(back, 'game', 'Assets', 'Art', 'AppIconAndroidBack.png')
    save(front, 'game', 'Assets', 'Art', 'AppIconAndroidFront.png')
    # preview: what a launcher shows (circle mask of the middle 72/108)
    prev = back.convert('RGBA'); prev.alpha_composite(front)
    s = round(1024*72/108); o = (1024 - s)//2; prev = prev.crop((o, o, o + s, o + s)).resize((512, 512), Image.LANCZOS)
    m = Image.new('L', (2048, 2048), 0); ImageDraw.Draw(m).ellipse((0, 0, 2047, 2047), fill=255); prev.putalpha(m.resize((512, 512), Image.LANCZOS))
    save(prev, out('raw', 'android_preview.png'))

# ---------------------------------------------------------------- key art
FONTS = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Fonts')
def vgrad(size, stops):
    """Vertical gradient from [(pos, hex), ...]."""
    w, h = size; col = Image.new('RGB', (1, h))
    px = col.load()
    for y in range(h):
        t = y/(h - 1)
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                k = (t - p0)/(p1 - p0); k = k*k*(3 - 2*k)
                a, b = hexc(c0), hexc(c1); px[0, y] = tuple(round(a[i] + (b[i] - a[i])*k) for i in range(3)); break
    return col.resize((w, h)).convert('RGBA')

def radial(size, centre, radius, hx, alpha):
    w, h = size; m = Image.new('L', (w//4, h//4), 0); d = ImageDraw.Draw(m)
    cx, cy, r = centre[0]/4, centre[1]/4, radius/4
    for i in range(40, 0, -1):
        rr = r*i/40; d.ellipse((cx - rr, cy - rr*.8, cx + rr, cy + rr*.8), fill=int(alpha*(1 - i/40)**1.6))
    m = m.filter(ImageFilter.GaussianBlur(r/10)).resize((w, h), Image.BILINEAR)
    g = Image.new('RGBA', (w, h), hexc(hx)); g.putalpha(m); return g

def bloom(im, thresh=215, radii=(6, 22, 60), gain=(.55, .45, .35)):
    """Glow for the emissive bits (lamps, lava, moss, crystals, the heart)."""
    rgb = im.convert('RGB'); lum = rgb.convert('L').point(lambda v: 255 if v > thresh else int(255*max(0, (v - thresh + 40)/40)**2) if v > thresh - 40 else 0)
    bright = Image.composite(rgb, Image.new('RGB', rgb.size), lum)
    # keep it to saturated light: emissive props are saturated, sand and clouds are not
    hsv = rgb.convert('HSV'); sat = hsv.getchannel('S').point(lambda v: min(255, v*2))
    bright = Image.composite(bright, Image.new('RGB', rgb.size), sat)
    out = rgb
    for r, g in zip(radii, gain):
        b = bright.filter(ImageFilter.GaussianBlur(r)); b = ImageEnhance.Brightness(b).enhance(g)
        out = ImageChops.add(out, b)
    res = out.convert('RGBA'); res.putalpha(im.getchannel('A')); return res

def sky(size):
    w, h = size
    bg = vgrad(size, [(0, '#3D9FDD'), (.45, '#7FCCF0'), (.78, '#BFE8F4'), (1, '#E8F3EC')])
    # soft warm sun haze top-right, a pink heart glow under the island
    bg.alpha_composite(radial(size, (w*.86, h*.05), w*.5, '#FFF3D0', 120))
    return bg

def poster(raw_name, size, logo_full, logo_w, logo_xy, tag_size, heart_xy):
    art = raw(raw_name).resize(size, Image.LANCZOS)
    bg = sky(size)
    bg.alpha_composite(radial(size, heart_xy, size[0]*.22, '#FF7FC0', 150))
    # contact shadow-ish haze under the island so it sits in the air
    sh = Image.new('RGBA', size, hexc('#1C4A6E', 0)); a = art.getchannel('A').filter(ImageFilter.GaussianBlur(size[0]/60)).point(lambda v: v*70//255)
    sh.putalpha(ImageChops.offset(a, 0, size[1]//60)); bg.alpha_composite(sh)
    bg.alpha_composite(art)
    lg = fit_w(logo_full, logo_w); bg.alpha_composite(lg, logo_xy)
    if tag_size:
        from PIL import ImageFont
        f = ImageFont.truetype(os.path.join(FONTS, 'Nunito-Black.ttf'), tag_size)
        t = 'Dig down. Get rich. Wake the island.'
        d = ImageDraw.Draw(bg); tw = d.textlength(t, font=f)
        x = logo_xy[0] + (lg.size[0] - tw)/2; y = logo_xy[1] + lg.size[1] + tag_size*.15
        shadow = Image.new('RGBA', size, (0, 0, 0, 0)); ImageDraw.Draw(shadow).text((x, y + tag_size*.1), t, font=f, fill=hexc('#17324A', 150))
        bg.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(tag_size*.12)))
        d.text((x, y), t, font=f, fill=hexc('#FFF6E2'), stroke_width=max(2, tag_size//9), stroke_fill=hexc('#17324A'))
    # gentle vignette
    v = Image.new('L', size, 0); ImageDraw.Draw(v).ellipse((-size[0]*.25, -size[1]*.3, size[0]*1.25, size[1]*1.3), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(size[0]/12)).point(lambda p: 255 - int((255 - p)*.35))
    dark = Image.new('RGBA', size, hexc('#0E2638')); bg = Image.composite(bg, dark, v)
    return bg.convert('RGB')

def key(full_logo):
    k = poster('key.png', (1920, 1080), full_logo, 780, (60, 40), 34, (1300, 900))
    save(k, out('key-art.png'))
    c = poster('card.png', (1200, 630), full_logo, 520, (34, 26), 22, (800, 520))
    save(c, out('card.jpg'), quality=90)

def copy():
    L = Image.open(out('logo.png')).convert('RGBA'); I = Image.open(out('icon.png')).convert('RGB')
    save(L, 'site', 'img', 'logo.png')
    save(I, 'site', 'img', 'icon.png')
    shutil.copy(out('key-art.png'), os.path.join(ROOT, 'site', 'img', 'key-art.png')); print('copied key-art.png -> site/img')
    shutil.copy(out('card.jpg'), os.path.join(ROOT, 'site', 'img', 'card.jpg')); print('copied card.jpg -> site/img')
    save(I, 'game', 'Assets', 'Art', 'AppIconSquare.png')
    save(I, 'game', 'Assets', 'Art', 'AppIcon.png')
    save(logo_small(L, 1200), 'game', 'Assets', 'Resources', 'UI', 'logo.png')
    T = os.path.join('game', 'Assets', 'WebGLTemplates', 'Burrowbay', 'TemplateData')
    save(I.resize((256, 256), Image.LANCZOS), T, 'icon.png')
    save(logo_small(L, 800), T, 'logo.png')

if __name__ == '__main__':
    want = sys.argv[1:] or ['logo', 'icon', 'android', 'key', 'copy']
    full = logo() if 'logo' in want or 'key' in want else None
    if 'icon' in want: icon()
    if 'android' in want: android()
    if 'key' in want: key(full)
    if 'copy' in want: copy()
