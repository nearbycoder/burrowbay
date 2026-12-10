"""Periodic (seamless) procedural texture toolkit for Burrowbay's strata. Everything is evaluated on a 1024^2 torus:
noise lattices wrap, Voronoi neighbours wrap, blurs are FFT (periodic by construction) and stamps wrap their indices.
Coordinates: U = columns (right), V = rows (down, image space), both in tile units [0, 1). One tile = 2 m of world."""
import numpy as np, os
from PIL import Image

N = 1024
PX = 200.0 / N                     # centimetres per pixel (2 m tile)
V, U = (np.mgrid[0:N, 0:N].astype(np.float32) + .5) / N

def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2], 16)/255 for i in (0, 2, 4)], np.float32)

def fade(t): return t*t*t*(t*(t*6-15)+10)

class Lattice:
    """Random unit gradients on an f x g lattice, cached per (f, g, seed)."""
    cache = {}
    @classmethod
    def get(cls, f, g, seed):
        k = (f, g, seed)
        if k not in cls.cache:
            a = np.random.default_rng(seed).uniform(0, 2*np.pi, (g, f)).astype(np.float32); cls.cache[k] = (np.cos(a), np.sin(a))
        return cls.cache[k]

def perlin(u, v, f, seed=0, g=None):
    """Periodic gradient noise, period 1 in u and v, f cells across (g down). Range about [-1, 1]."""
    g = g or f; gx, gy = Lattice.get(f, g, seed)
    x = u*f; y = v*g; x0 = np.floor(x); y0 = np.floor(y); fx = (x-x0).astype(np.float32); fy = (y-y0).astype(np.float32)
    x0 = x0.astype(np.int64) % f; y0 = y0.astype(np.int64) % g; x1 = (x0+1) % f; y1 = (y0+1) % g
    d = lambda ix, iy, dx, dy: gx[iy, ix]*dx + gy[iy, ix]*dy
    sx, sy = fade(fx), fade(fy)
    a = d(x0, y0, fx, fy)*(1-sx) + d(x1, y0, fx-1, fy)*sx
    b = d(x0, y1, fx, fy-1)*(1-sx) + d(x1, y1, fx-1, fy-1)*sx
    return (a*(1-sy) + b*sy)*1.42

def fbm(u, v, f, oct=4, seed=0, gain=.5, g=None):
    s, amp, tot = 0, 1., 0
    for i in range(oct):
        s = s + amp*perlin(u, v, f*2**i, seed+i*101, (g*2**i if g else None)); tot += amp; amp *= gain
    return s/tot

def ridged(u, v, f, oct=3, seed=0, gain=.5):
    s, amp, tot = 0, 1., 0
    for i in range(oct):
        s = s + amp*(1-np.abs(perlin(u, v, f*2**i, seed+i*77))); tot += amp; amp *= gain
    return s/tot

def voronoi(u, v, f, seed=0, jit=.85, g=None, hexgrid=False):
    """Periodic Worley noise. Returns F1, F2 (in cell units) and the nearest cell id."""
    g = g or f; rng = np.random.default_rng(seed)
    jx = rng.uniform(-.5, .5, (g, f)).astype(np.float32)*jit; jy = rng.uniform(-.5, .5, (g, f)).astype(np.float32)*jit
    if hexgrid: jx = jx + (np.arange(g)[:, None] % 2)*.5
    x = u*f; y = v*g; cx = np.floor(x).astype(np.int64); cy = np.floor(y).astype(np.int64)
    F1 = np.full(u.shape, 9., np.float32); F2 = np.full(u.shape, 9., np.float32); ID = np.zeros(u.shape, np.int64)
    asp = f/g
    for dy in (-1, 0, 1):
        for dx in (-2, -1, 0, 1, 2) if hexgrid else (-1, 0, 1):
            nx = cx+dx; ny = cy+dy; ix = nx % f; iy = ny % g
            px = nx + .5 + jx[iy, ix]; py = ny + .5 + jy[iy, ix]
            d = np.sqrt((x-px)**2 + ((y-py)/asp)**2)
            m2 = d < F2; F2 = np.where(m2, d, F2)
            m1 = d < F1; F2 = np.where(m1, F1, F2); F1 = np.where(m1, d, F1); ID = np.where(m1, iy*f+ix, ID)
    return F1, F2, ID

def blur(a, s):
    """Periodic gaussian blur, sigma s pixels."""
    k = np.fft.fftfreq(N).astype(np.float32); G = np.exp(-2*(np.pi*s)**2*(k[:, None]**2 + k[None, :]**2))
    if a.ndim == 3: return np.stack([np.real(np.fft.ifft2(np.fft.fft2(a[..., c])*G)) for c in range(a.shape[2])], -1).astype(np.float32)
    return np.real(np.fft.ifft2(np.fft.fft2(a)*G)).astype(np.float32)

def sstep(e0, e1, x): t = np.clip((x-e0)/(e1-e0), 0, 1); return t*t*(3-2*t)
def lerp(a, b, t): return a + (b-a)*t
def ramp(t, stops):
    """stops: [(pos, '#hex'), ...] -> (N, N, 3)"""
    xs = [p for p, _ in stops]; cs = np.array([hexc(c) for _, c in stops])
    return np.stack([np.interp(t, xs, cs[:, i]) for i in range(3)], -1).astype(np.float32)
def col(c, shape=None): return hexc(c) if isinstance(c, str) else np.asarray(c, np.float32)
def mix(a, b, t):
    t = np.asarray(t, np.float32); return a + (b-a)*(t[..., None] if t.ndim == 2 else t)

class Tex:
    """Layer stack: albedo (sRGB 0..1), height (cm), smoothness, emission mask, extra occlusion, emissive colour."""
    def __init__(self, base='#808080', h=None, smooth=.2):
        self.alb = np.ones((N, N, 3), np.float32)*hexc(base); self.h = np.zeros((N, N), np.float32) if h is None else h.astype(np.float32)
        self.sm = np.full((N, N), smooth, np.float32); self.em = np.zeros((N, N), np.float32); self.occ = np.ones((N, N), np.float32)
        self.emcol = hexc('#FFFFFF'); self.mark = np.zeros((N, N), np.float32)

    def shadow(self, k=.5, s=3):
        """Contact shadow around everything stamped with mark=True."""
        self.occ *= 1 - k*np.clip((blur(self.mark, s) - self.mark)*2.5, 0, 1); self.mark[:] = 0

    def stamp(self, cx, cy, R, fn, mode='blend', mark=False):
        """fn(dx, dy) on a (2R+1)^2 local grid (pixels, y down) -> dict(a, h, c, sm, em, occ). Wraps around the tile."""
        R = int(R); r = np.arange(-R, R+1); dy, dx = np.meshgrid(r - (cy % 1), r - (cx % 1), indexing='ij')
        ys = (int(cy) + r) % N; xs = (int(cx) + r) % N; ix = np.ix_(ys, xs)
        o = fn(dx.astype(np.float32), dy.astype(np.float32)); a = o['a']
        if 'occ' in o: self.occ[ix] = self.occ[ix]*o['occ']
        if not np.any(a > 0): return
        if mark: self.mark[ix] = np.maximum(self.mark[ix], a)
        if 'h' in o:
            hp = self.h[ix]
            if mode == 'max': self.h[ix] = np.maximum(hp, o['h']*np.minimum(a*4, 1) + hp.min())
            else: self.h[ix] = lerp(hp, np.average(hp, weights=a+1e-6) + o['h'], a)
        if 'c' in o: self.alb[ix] = mix(self.alb[ix], o['c'], a)
        if 'sm' in o: self.sm[ix] = lerp(self.sm[ix], o['sm'], a)
        if 'em' in o: self.em[ix] = np.maximum(self.em[ix], o['em']*a)

    def finish(self, name, nstrength=1.0, cav=(6, .35), ao_alb=.45, ao_floor=.25, outdir=None, prevdir=None, light_em=None):
        h = self.h
        # cavity / ambient occlusion from the height field (periodic blur)
        c = np.zeros_like(h)
        for s, k in ((cav[0], cav[1]), (cav[0]*4, cav[1]*.5)):
            c += np.clip((blur(h, s) - h)*k, 0, None)
        ao = np.clip(1 - c, ao_floor, 1) * self.occ
        # tangent-space normal, OpenGL (+Y = up = towards image row 0)
        dhx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2*PX); dhy_rows = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2*PX)
        n = np.stack([-dhx*nstrength, dhy_rows*nstrength, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        alb = np.clip(self.alb * lerp(1, ao, ao_alb)[..., None], 0, 1)
        em = np.clip(self.em, 0, 1)
        save(alb, os.path.join(outdir, f'{name}_albedo.png'))
        save(n*.5 + .5, os.path.join(outdir, f'{name}_normal.png'))
        save(np.stack([ao, np.clip(self.sm, 0, 1), em], -1), os.path.join(outdir, f'{name}_mask.png'))
        if prevdir: preview(alb, n, ao, em, self.sm, self.emcol, os.path.join(prevdir, f'tile_{name}.png'))
        return alb, n, ao, em

def save(a, path):
    Image.fromarray((np.clip(a, 0, 1)*255 + .5).astype(np.uint8)).save(path, optimize=False)

def preview(alb, n, ao, em, sm, emcol, path):
    """3x3 tiled, half-resolution, lit by a warm key from the upper left plus cool fill, with emission and a spec hint."""
    L = np.array([-.45, .55, .70], np.float32); L /= np.linalg.norm(L); F = np.array([.6, -.3, .75], np.float32); F /= np.linalg.norm(F)
    nd = np.clip((n*L).sum(-1), 0, 1); fd = np.clip((n*F).sum(-1), 0, 1)
    H = L + np.array([0, 0, 1], np.float32); H /= np.linalg.norm(H); spec = np.clip((n*H).sum(-1), 0, 1)**(8 + 120*sm**2)*sm**2*.8
    lit = alb*(nd[..., None]*np.array([1, .96, .9]) + fd[..., None]*.25*np.array([.8, .9, 1]) + .22) * ao[..., None] + spec[..., None] + em[..., None]*emcol*.75
    img = np.tile(np.clip(lit, 0, 1), (3, 3, 1))[::2, ::2]
    save(img, path)
