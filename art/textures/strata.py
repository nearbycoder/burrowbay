"""Burrowbay strata textures: seamless 1024^2 albedo / normal (OpenGL) / mask (R AO, G smoothness, B emission) per stratum,
plus the beach surface sand and the undiggable bedrock. One tile = 2 m. Run:
    uv run --with numpy --with pillow python art/textures/strata.py [s1 s5 bedrock ...]
Writes game/Assets/Art/Textures/Strata/<name>_{albedo,normal,mask}.png and art/previews/Deep/tile_<name>.png (3x3 lit)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from texlib import *

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'game', 'Assets', 'Art', 'Textures', 'Strata'); PREV = os.path.join(ROOT, 'art', 'previews', 'Deep')

# ------------------------------------------------------------------ stamp shapes (fn(dx, dy) in pixels -> layers)
def blobmask(dx, dy, R, rng, wob=.18, lobes=(2, 3, 5), soft=1.5, aspect=1.0, rot=0.0):
    ca, sa = math.cos(rot), math.sin(rot); x = (dx*ca + dy*sa)/aspect; y = -dx*sa + dy*ca
    th = np.arctan2(y, x); d = np.sqrt(x*x + y*y); rr = R*np.ones_like(th)
    for k in lobes: rr = rr*(1 + wob/len(lobes)*2*math.sin(1)*np.sin(k*th + rng.uniform(0, 6.3)))
    return np.clip((rr - d)/soft + .5, 0, 1), d/rr

def pebble(rng, R, cols, hgt=None, spk=.08, sm=.35, aspect=1.0, rot=None):
    c0 = hexc(rng.choice(cols)) * rng.uniform(.88, 1.08); hgt = hgt if hgt is not None else R*PX*.5; rot = rng.uniform(0, 6.3) if rot is None else rot
    def fn(dx, dy):
        a, d = blobmask(dx, dy, R, rng, aspect=aspect, rot=rot); dome = np.sqrt(np.clip(1 - d**2, 0, 1)); d1 = np.minimum(d, 1)
        sh = (.80 + .24*dome - .14*np.clip(dy/R, -1, 1))[..., None]   # a little baked top light
        sp = (1 + spk*np.random.default_rng(int(rng.integers(1e9))).standard_normal(dx.shape)).astype(np.float32)[..., None]
        ring = 1 - .5*np.clip(1 - np.abs(d - 1.05)/.3, 0, 1)*(d > .95)
        return dict(a=a, h=dome*hgt, c=np.clip(c0*sh*sp, 0, 1), sm=sm, occ=ring)
    return fn

def flake(rng, R, cols, sm=.6, hgt=.08):
    """Thin shell fragment: angular, with a pale edge."""
    c0 = hexc(rng.choice(cols)); rot = rng.uniform(0, 6.3); asp = rng.uniform(1.2, 2.2)
    def fn(dx, dy):
        a, d = blobmask(dx, dy, R, rng, wob=.5, lobes=(3, 4), soft=.8, aspect=asp, rot=rot)
        stripe = .9 + .1*np.sin((dx*math.cos(rot) + dy*math.sin(rot))*1.3)
        d = np.minimum(d, 1); return dict(a=a, h=hgt*np.ones_like(a), c=c0*(stripe*(1 - .25*d))[..., None] + .12*d[..., None]**4, sm=sm)
    return fn

def scatter(t, rng, count, rmin, rmax, maker, mode='blend', where=None):
    for _ in range(count):
        x, y = rng.uniform(0, N), rng.uniform(0, N)
        if where is not None and where[int(y) % N, int(x) % N] < rng.uniform(0, 1): continue
        R = rng.uniform(rmin, rmax); t.stamp(x, y, R*1.4 + 3, maker(rng, R), mode)

def path(rng, x, y, steps, step, ang, turn=.25, r0=6, r1=1.5, branch=0.0):
    """Wandering polyline (for roots, veins): list of (x, y, r)."""
    P = []; out = []
    for i in range(steps):
        r = r0 + (r1 - r0)*i/max(1, steps-1); P.append((x, y, r)); ang += rng.normal(0, turn); x += math.cos(ang)*step; y += math.sin(ang)*step
        if branch and rng.uniform() < branch and i > 2: out += path(rng, x, y, max(3, (steps - i)//2), step*.9, ang + rng.choice((-1, 1))*rng.uniform(.5, 1.1), turn, r*.8, r1, 0)
    return [P] + out

def draw_path(t, P, colf, hgt, sm=.3, occ=.55):
    """Stamp a tube along a polyline: rounded cross-section, darker underside, contact shadow."""
    for (x0, y0, r0), (x1, y1, r1) in zip(P, P[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L/max(1, r0*.5)))
        for k in range(n):
            s = k/n; x = x0 + (x1 - x0)*s; y = y0 + (y1 - y0)*s; r = r0 + (r1 - r0)*s
            def fn(dx, dy, r=r):
                d = np.sqrt(dx*dx + dy*dy)/r; a = np.clip((1 - d)*r/1.2 + .5, 0, 1); dome = np.sqrt(np.clip(1 - d*d, 0, 1))
                sh = .75 + .35*np.clip(-dy/r, -1, 1)*.5 + .2*dome
                return dict(a=a, h=dome*hgt*r, c=colf(dome)*sh[..., None], sm=sm)
            t.stamp(x, y, r*1.7 + 2, fn, 'max', mark=True)

# ------------------------------------------------------------------ strata
def s1():   # Sugar Sand: pale gold grains, tiny shell flecks, faint ripples
    rng = np.random.default_rng(11); t = Tex('#E9C98A', smooth=.12)
    w = fbm(U, V, 3, 3, 1)*.08 + fbm(U, V, 2, 2, 5)*.05
    ph = (V*7 + w + .03*np.sin(U*2*np.pi*2))
    fr = ph % 1; rip = np.where(fr < .72, fr/.72, (1 - fr)/.28); rip = sstep(0, 1, rip)       # gentle stoss, steep lee
    big = fbm(U, V, 2, 3, 9)
    grain = np.random.default_rng(2).standard_normal((N, N)).astype(np.float32)
    g2 = blur(grain, .8)
    t.h = rip*1.1*(.55 + .45*sstep(-.4, .4, fbm(U, V, 4, 2, 13))) + big*.8 + g2*.10 + blur(grain, 2.5)*.35
    tone = .5 + .5*big + .2*rip
    t.alb = ramp(tone, [(0, '#C9A464'), (.35, '#E2BD7A'), (.62, '#EFD199'), (1, '#F8E3B4')])
    t.alb *= (1 + .10*g2)[..., None]
    # coloured sand grains: dark mineral specks, white quartz, coral pink
    sp = np.random.default_rng(3).uniform(0, 1, (N, N))
    for thr, c, k in ((.982, '#8E6A45', .7), (.990, '#FFFFFF', .55), (.9955, '#E98A72', .7), (.998, '#3D3346', .6)):
        m = blur((sp > thr).astype(np.float32), .6)*3; m = np.clip(m, 0, 1)*k; t.alb = mix(t.alb, hexc(c), m); sp = np.roll(sp, 37, 1)
    t.alb = mix(t.alb, hexc('#C79A5C'), (1 - rip)*.22)                       # finer, darker sand gathers in the troughs
    scatter(t, rng, 170, 3, 8, lambda r, R: flake(r, R, ['#FFF4E6', '#F6C3B5', '#F4A88F', '#FFFFFF', '#E9D3F0']))
    scatter(t, rng, 18, 4, 8, lambda r, R: pebble(r, R, ['#D9CBB4', '#E8DCC8', '#C9B9A2', '#F2C9B0'], sm=.4, hgt=.3))
    t.sm += (1 - rip)*.05
    return t, dict(nstrength=.9, cav=(4, .5), ao_alb=.4)

def s2():   # Driftclay: terracotta, wavy horizontal bands, pebbles
    rng = np.random.default_rng(21); t = Tex('#B5653F', smooth=.28)
    warp = fbm(U, V, 2, 3, 3)*.06 + perlin(U, V, 1, 4)*.05 + .012*np.sin(U*2*np.pi*2 + 1.0)
    g = V + .03*np.sin(V*2*np.pi*2 + .7) + .014*np.sin(V*2*np.pi*3 + 2.1)
    b = g*5 + warp*3                                     # band coordinate (5 bands per tile, wavy)
    layer = (b % 1); idx = np.floor(b).astype(np.int64) % 5
    pal = [['#B5653F', '#C9764A'], ['#D98F55', '#E8A86A'], ['#9C4A31', '#B05A3A'], ['#E7C79A', '#D9AE7E'], ['#A85A3E', '#C06A45']]
    fine = fbm(U, V*2, 12, 3, 7)
    tone = np.clip(.5 + fine*.8 + (layer - .5)*.3, 0, 1)
    alb = np.zeros((N, N, 3), np.float32)
    for k in range(5):
        m = (idx == k).astype(np.float32); alb += ramp(tone, [(0, pal[k][0]), (1, pal[k][1])])*m[..., None]
    # soften band boundaries a touch, keep thin dark seams
    t.alb = blur(alb, 1.2)
    seam = np.clip(1 - np.minimum(layer, 1 - layer)/.025, 0, 1)
    thin = np.clip(1 - np.abs(((b*3) % 1) - .5)/.04, 0, 1)*.35
    t.alb *= (1 - .2*seam - .1*thin)[..., None]
    # surface: smooth clay with rounded band ledges + knife-scraped streaks + shrinkage cracks
    ledge = sstep(0, .2, layer)*.6 + sstep(.6, 1, layer)*-.2
    scrape = fbm(U*1, V*1, 32, 2, 17, g=4)*.25
    F1, F2, _ = voronoi(U + warp*.2, V, 5, 31, .9)
    crack = np.clip(1 - (F2 - F1)/.03, 0, 1)*sstep(.1, .5, fbm(U, V, 3, 2, 41))
    t.h = ledge + scrape + fbm(U, V, 6, 4, 12)*.6 - crack*.8
    t.alb *= (1 - .35*crack)[..., None]
    t.sm = .30 + .10*fine - .1*crack
    scatter(t, rng, 45, 4, 14, lambda r, R: pebble(r, R, ['#8F8C93', '#C8BBA6', '#6E6872', '#E0D2BC', '#7A5A4A'], sm=.5,
                                                     aspect=r.uniform(1, 1.6)))
    scatter(t, rng, 40, 3, 6, lambda r, R: flake(r, R, ['#F4E8D8', '#EBD0C0'], sm=.5))
    return t, dict(nstrength=.8, cav=(5, .45))

def s3():   # Smuggler's Loam: dark rich loam clods, roots, small stones
    rng = np.random.default_rng(31); t = Tex('#4A3324', smooth=.12)
    F1, F2, ID = voronoi(U + fbm(U, V, 4, 2, 2)*.03, V + fbm(U, V, 4, 2, 3)*.03, 14, 5, 1)
    clod = np.clip(1 - F1*1.1, 0, 1)**.6
    crumbs = voronoi(U, V, 40, 9, 1)[0]
    t.h = clod*1.1 + (1 - crumbs)*.35 + fbm(U, V, 8, 4, 4)*.5
    rid = (ID*2654435761 % 1000)/1000.0
    tone = np.clip(.45 + .35*(rid - .5) + .35*fbm(U, V, 3, 3, 8) + .25*clod, 0, 1)
    t.alb = ramp(tone, [(0, '#24180F'), (.35, '#3E2A1C'), (.6, '#5A3E2A'), (.85, '#7A5638'), (1, '#8E6A45')])
    # pale organic bits and charcoal flecks
    sp = np.random.default_rng(4).uniform(0, 1, (N, N))
    for thr, c, k in ((.985, '#9A7A52', .6), (.993, '#14100E', .8), (.997, '#C8B48A', .5)):
        m = np.clip(blur((sp > thr).astype(np.float32), .9)*4, 0, 1)*k; t.alb = mix(t.alb, hexc(c), m); sp = np.roll(sp, 91, 0)
    t.sm = .10 + .12*(1 - clod)
    scatter(t, rng, 55, 5, 14, lambda r, R: pebble(r, R, ['#7D7A80', '#9A9086', '#5E5A60', '#B3A48C', '#6B5B4F'], sm=.35))
    # roots: a few thick, many hair roots
    root = lambda d: mix(hexc('#6B4A2E'), hexc('#C79A63'), d*.8)
    for _ in range(7):
        for P in path(rng, rng.uniform(0, N), rng.uniform(0, N), int(rng.integers(30, 60)), 9, rng.uniform(0, 6.3), .22, rng.uniform(4, 8), 1.2, .06):
            draw_path(t, P, root, .05)
    hair = lambda d: mix(hexc('#5A3E2A'), hexc('#B08A5E'), d)
    for _ in range(26):
        for P in path(rng, rng.uniform(0, N), rng.uniform(0, N), int(rng.integers(10, 26)), 7, rng.uniform(0, 6.3), .4, 2.2, .8, .05):
            draw_path(t, P, hair, .04, occ=.35)
    t.shadow(.5, 3)
    # a couple of buried plank splinters
    for _ in range(3):
        x, y = rng.uniform(0, N), rng.uniform(0, N); ang = rng.uniform(-.4, .4); L = rng.uniform(70, 130); W = rng.uniform(12, 20)
        def fn(dx, dy, ang=ang, L=L, W=W):
            ca, sa = math.cos(ang), math.sin(ang); u = dx*ca + dy*sa; v = -dx*sa + dy*ca
            end = L*(.85 + .15*np.sin(v*.6)); a = np.clip((np.minimum(end - np.abs(u), W - np.abs(v)))/1.2 + .5, 0, 1)
            grain = .85 + .12*np.sin(v*1.7 + np.sin(u*.05)*3) + .05*np.sin(u*.3)
            return dict(a=a, h=np.full_like(a, .6) - .15*(np.abs(v)/W)**4, c=hexc('#7A5232')[None, None]*grain[..., None], sm=.2)
        t.stamp(x, y, L + 6, fn, mark=True)
    t.shadow(.6, 4)
    return t, dict(nstrength=1.0, cav=(5, .55), ao_alb=.55)

def s4():   # Fossil Reef: cream limestone with coral and shell fossils
    rng = np.random.default_rng(41); t = Tex('#E6D6B4', smooth=.3)
    F1, F2, ID = voronoi(U + fbm(U, V, 3, 2, 1)*.05, V + fbm(U, V, 3, 2, 2)*.05, 4, 7, .8)
    joint = np.clip(1 - (F2 - F1)/(.025 + .03*sstep(-.3, .5, fbm(U, V, 4, 2, 44))), 0, 1)
    bed = np.clip(1 - np.abs(((V*3 + fbm(U, V, 2, 2, 3)*.25) % 1) - .5)/.025, 0, 1)*.6
    pit = np.clip(1 - voronoi(U, V, 90, 3, 1)[0]/.16, 0, 1)*sstep(.2, .6, fbm(U, V, 5, 2, 9))*(np.random.default_rng(9).uniform(0, 1, (90*90,))[voronoi(U, V, 90, 3, 1)[2]] > .55)
    tone = np.clip(.55 + .35*fbm(U, V, 4, 4, 5) + .1*((ID*2654435761 % 997)/997 - .5), 0, 1)
    t.alb = ramp(tone, [(0, '#BFA77E'), (.4, '#DCC69C'), (.7, '#EADBB8'), (1, '#F7EEDA')])
    t.alb *= (1 - .22*joint - .15*bed - .18*pit)[..., None]
    t.h = fbm(U, V, 4, 5, 6)*1.0 - joint*1.2 - bed*.4 - pit*.6 + np.clip(1 - F1, 0, 1)*.4
    t.sm = .28 - .1*pit
    # fossils
    def ammonite(r, R):
        a0, b = 2.2, .14; rot = r.uniform(0, 6.3); sh = hexc(r.choice(['#D9A766', '#C98F5A', '#E8C089']))
        def fn(dx, dy):
            d = np.sqrt(dx*dx + dy*dy)/R*3.2 + 1e-3; th = np.arctan2(dy, dx) + rot
            tt = (np.log(np.maximum(d, .2)/ (3.2*a0/3.2)) / b - th)/(2*np.pi)          # whorl coordinate
            fr = tt - np.floor(tt); whorl = np.sin(np.pi*fr)**.5
            un = th + 2*np.pi*np.floor(tt); ribs = .5 + .5*np.sin(un*7)
            a = np.clip((3.2 - d)*R/3.2/1.2 + .5, 0, 1)
            h = (whorl*.5 + ribs*.18*whorl)*np.sqrt(np.clip(1 - (d/3.2)**2, 0, 1))*R*PX*.25
            c = sh[None, None]*(.72 + .28*whorl + .12*ribs)[..., None]
            return dict(a=a, h=h, c=c, sm=.45, occ=1 - .35*(1 - whorl)*a)
        return fn
    def scallop(r, R):
        rot = r.uniform(0, 6.3); sh = hexc(r.choice(['#F2E6D2', '#E7B9A4', '#D9C2A8']))
        def fn(dx, dy):
            ca, sa = math.cos(rot), math.sin(rot); x = dx*ca + dy*sa; y = -dx*sa + dy*ca + R*.6
            rr = np.sqrt(x*x + y*y)/R; ph = np.arctan2(x, y)
            out = (np.abs(ph) < 1.0) & (rr < 1)
            edge = np.minimum((1 - rr)*R, (1.0 - np.abs(ph))*rr*R)
            a = np.clip(edge/1.2 + .5, 0, 1)*(y > -2)
            rib = .5 + .5*np.cos(ph*16)
            h = (rib*.35 + .65)*np.sqrt(np.clip(1 - rr, 0, 1))*R*PX*.2
            return dict(a=a, h=h, c=sh[None, None]*(.78 + .22*rib + .1*rr)[..., None], sm=.5, occ=1 - .3*(1 - rib)*a)
        return fn
    def braincoral(r, R):
        sh = hexc(r.choice(['#E8C9A0', '#D7B08A'])); sd = int(r.integers(1e6))
        def fn(dx, dy):
            a, d = blobmask(dx, dy, R, r, wob=.12)
            uu = (dx + 5000)/N; vv = (dy + 5000)/N
            rd = ridged(uu*3, vv*3, 16, 2, sd); m = sstep(.7, .9, rd)
            h = (np.sqrt(np.clip(1 - d**2, 0, 1))*.6 + m*.12)*R*PX*.2
            return dict(a=a, h=h, c=sh[None, None]*(.85 + .25*m)[..., None], sm=.35, occ=1 - .15*(1 - m)*a)
        return fn
    def crinoid(r, R):
        ang = r.uniform(0, 6.3); n = int(r.integers(5, 10)); sh = hexc('#D4B48A')
        def fn(dx, dy):
            ca, sa = math.cos(ang), math.sin(ang); u = dx*ca + dy*sa; v = -dx*sa + dy*ca; W = R*.18
            a = np.clip((np.minimum(R - np.abs(u), W - np.abs(v)))/1. + .5, 0, 1)
            seg = .5 + .5*np.cos(u/R*n*np.pi); prof = np.sqrt(np.clip(1 - (v/W)**2, 0, 1))
            return dict(a=a, h=prof*(.7 + .3*seg)*W*PX*.6, c=sh[None, None]*(.75 + .3*seg*prof)[..., None], sm=.4)
        return fn
    def branchcoral(t, x, y, R):
        cf = lambda d: mix(hexc('#E9A97E'), hexc('#F6D7B6'), d)
        for P in path(rng, x, y, int(R/5), 5, rng.uniform(0, 6.3), .35, 4.5, 2.2, .25): draw_path(t, P, cf, .035, sm=.4, occ=.35)
        t.shadow(.35, 2.5)
    for _ in range(6): x, y, R = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(40, 75); t.stamp(x, y, R + 4, ammonite(rng, R))
    for _ in range(14): x, y, R = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(18, 34); t.stamp(x, y, R*1.8 + 4, scallop(rng, R))
    for _ in range(5): x, y, R = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(30, 55); t.stamp(x, y, R*1.4 + 4, braincoral(rng, R))
    for _ in range(10): x, y, R = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(25, 50); t.stamp(x, y, R + 6, crinoid(rng, R))
    for _ in range(8): branchcoral(t, rng.uniform(0, N), rng.uniform(0, N), rng.uniform(60, 120))
    scatter(t, rng, 160, 2, 5, lambda r, R: flake(r, R, ['#FFFFFF', '#F4E3CF', '#E9C3AE'], sm=.5))
    return t, dict(nstrength=.9, cav=(5, .5))

def s5():   # Basalt Vents: black hexagonal basalt with glowing orange cracks
    rng = np.random.default_rng(51); t = Tex('#2E2B33', smooth=.35); t.emcol = hexc('#FF7A26')
    wu = U + fbm(U, V, 4, 2, 2)*.012; wv = V + fbm(U, V, 4, 2, 3)*.012
    F1, F2, ID = voronoi(wu, wv, 7, 9, .28, g=8, hexgrid=True)
    e = F2 - F1
    rid = ((ID*2654435761) % 1000)/1000.0
    face = sstep(0, .10, e)                                      # bevelled column tops
    tops = rid*1.2
    cm = fbm(U, V, 3, 2, 17); crackmask = sstep(-.2, .2, cm)            # not every seam glows
    seam = np.clip(1 - e/(.02 + .05*sstep(.1, .5, cm)), 0, 1)
    # secondary cracks crossing the columns
    G1, G2, _ = voronoi(U + fbm(U, V, 6, 2, 8)*.03, V, 18, 23, 1)
    hair = np.clip(1 - (G2 - G1)/.04, 0, 1)*sstep(.2, .5, fbm(U, V, 4, 2, 29))*face
    ves = np.clip(1 - voronoi(U, V, 70, 4, 1)[0]/.22, 0, 1)*sstep(.1, .4, fbm(U, V, 6, 2, 30))
    t.h = face*2.0 + tops*face + fbm(U, V, 16, 3, 4)*.25 - hair*.5 - ves*.4
    tone = np.clip(.45 + .3*(rid - .5) + .25*fbm(U, V, 8, 3, 5) + .2*(1 - face), 0, 1)
    t.alb = ramp(tone, [(0, '#0E0D12'), (.4, '#1A181F'), (.7, '#2A2730'), (1, '#3C3742')])
    t.alb = mix(t.alb, hexc('#3A3036'), (1 - face)*.4)                   # bevels catch ash
    # glow: hot seams, heat-tinted rims, ember hair cracks
    glow = np.clip(seam*crackmask*1.2, 0, 1); heat = blur(glow, 7)*1.6
    t.alb = mix(t.alb, hexc('#8A2A12'), np.clip(heat, 0, .7))
    t.alb = mix(t.alb, hexc('#FFB347'), np.clip(glow*1.3 - .3, 0, 1)); t.alb = mix(t.alb, hexc('#FF6A1F'), np.clip(hair*crackmask*.9, 0, 1))
    t.em = np.clip(glow + hair*crackmask*.8 + heat*.25, 0, 1)
    t.h -= glow*.4
    t.sm = .35 + .25*face*(1 - tone) - .2*ves
    return t, dict(nstrength=.9, cav=(4, .5), ao_alb=.5)

def s6():   # Glowmoss Caverns: blue-green rock with glowing moss patches
    rng = np.random.default_rng(61); t = Tex('#2F6A6E', smooth=.35); t.emcol = hexc('#5CFFB0')
    F1, F2, ID = voronoi(U + fbm(U, V, 3, 3, 1)*.06, V + fbm(U, V, 3, 3, 2)*.06, 5, 3, .9)
    plate = sstep(0, .12, F2 - F1); rid = ((ID*2654435761) % 1000)/1000.0
    t.h = plate*1.4 + rid*.6*plate + fbm(U, V, 6, 5, 4)*.9 + ridged(U, V, 4, 3, 9)*.5
    tone = np.clip(.5 + .3*fbm(U, V, 4, 4, 5) + .2*(rid - .5), 0, 1)
    t.alb = ramp(tone, [(0, '#16323C'), (.35, '#1F4B55'), (.65, '#2F6A6E'), (1, '#4F8C86')])
    t.alb *= (.75 + .25*plate)[..., None]
    # moss: blobby patches gathered in the cracks and low spots
    low = blur(t.h, 10)
    mz = fbm(U, V, 3, 4, 21) + .12*(1 - plate) - .15*(low - low.mean())
    moss = sstep(.16, .26, mz)
    fur = np.random.default_rng(5).uniform(0, 1, (N, N)).astype(np.float32); furb = blur(fur, .7)
    t.h += moss*(.8 + furb*1.2 + fbm(U, V, 32, 2, 7)*.4)
    mt = np.clip(.5 + fbm(U, V, 16, 3, 22)*.6 + (furb - .5)*1.5, 0, 1)
    mcol = ramp(mt, [(0, '#1C6B4A'), (.5, '#2FA36A'), (.8, '#57D88E'), (1, '#A8FFD0')])
    t.alb = mix(t.alb, mcol, moss)
    # glowing spore dots in the moss + soft glow on the thickest moss
    sp = np.random.default_rng(6).uniform(0, 1, (N, N))
    dots = np.clip(blur((sp > .9965).astype(np.float32), 1.3)*9, 0, 1)*moss
    core = sstep(.3, .5, mz)
    t.alb = mix(t.alb, hexc('#D8FFEC'), dots)
    t.em = np.clip(dots + core*(.15 + .3*mt)*moss, 0, 1)
    t.sm = .35*(1 - moss) + .15*moss + .1*plate
    # a few glowing threads (mycelium) running over bare rock
    for _ in range(12):
        for P in path(rng, rng.uniform(0, N), rng.uniform(0, N), int(rng.integers(12, 30)), 6, rng.uniform(0, 6.3), .45, 1.6, .7, .1):
            for (x, y, r) in P:
                def fn(dx, dy, r=r):
                    d = np.sqrt(dx*dx + dy*dy)/r; a = np.clip((1 - d)*r + .5, 0, 1)
                    return dict(a=a, c=hexc('#9DFFD0')[None, None]*np.ones_like(a)[..., None], em=np.ones_like(a)*.9, h=np.full_like(a, .1))
                t.stamp(x, y, r + 3, fn, 'max')
    return t, dict(nstrength=.85, cav=(5, .5), ao_alb=.5)

def s7():   # Sunken Fleet: wet dark slate with barnacles
    rng = np.random.default_rng(71); t = Tex('#2C3340', smooth=.7)
    wv = V + fbm(U, V, 2, 3, 1)*.05 + .02*np.sin(U*2*np.pi*2)
    lay = wv*9; fr = lay % 1; idl = np.floor(lay).astype(np.int64) % 9
    step = sstep(.0, .08, fr)*.5 + fr*.4                                # stepped, flaky cleavage
    chips = voronoi(U*1, V, 10, 4, 1, g=18)
    chipl = np.clip(1 - (chips[1] - chips[0])/.04, 0, 1)*sstep(-.1, .3, fbm(U, V, 4, 2, 19))
    t.h = step*1.6 + idl*.05 + fbm(U, V, 8, 4, 3)*.6 - chipl*.5
    tone = np.clip(.5 + .3*fbm(U, V, 4, 3, 4) + .15*np.sin(idl*2.1) + .2*(fr - .5), 0, 1)
    t.alb = ramp(tone, [(0, '#151A23'), (.35, '#232A36'), (.7, '#34404D'), (1, '#4A5866')])
    t.alb *= (1 - .35*np.clip(1 - fr/.06, 0, 1))[..., None]
    # rust and algae streaks running down
    streak = fbm(U*1, V, 24, 3, 9, g=2); rust = sstep(.25, .6, streak)*sstep(-.1, .3, fbm(U, V, 3, 2, 11))
    alg = sstep(.2, .45, fbm(U, V, 3, 3, 12))*sstep(.3, .9, fbm(U, V*.5, 12, 2, 13, g=6))
    t.alb = mix(t.alb, hexc('#7A4A2E'), rust*.55); t.alb = mix(t.alb, hexc('#2F5A46'), alg*.6)
    wet = sstep(-.2, .3, fbm(U, V, 3, 3, 15))
    t.sm = .55 + .35*wet - .2*alg
    # barnacle clusters
    def barnacle(r, R):
        rot = r.uniform(0, 6.3); sh = hexc(r.choice(['#D9D4C6', '#C9C2B2', '#E8E2D4', '#B8B0A0']))
        def fn(dx, dy):
            a, d = blobmask(dx, dy, R, r, wob=.1, soft=1)
            th = np.arctan2(dy, dx) + rot; plates = .5 + .5*np.cos(th*6)
            cone = np.clip(1 - d, 0, 1)**.7; crater = sstep(.42, .30, d)
            h = (cone*.9 - crater*.7 + plates*.08)*R*PX*.6
            c = sh[None, None]*(.7 + .3*cone + .12*plates)[..., None]; c = mix(c, hexc('#2A2630'), crater*.9)
            return dict(a=a, h=h, c=c, sm=.35, occ=1 - .5*np.clip(1 - (d - 1)/.4, 0, 1)*(d > .95))
        return fn
    cl = sstep(.15, .4, fbm(U, V, 4, 2, 31))
    scatter(t, rng, 700, 6, 17, barnacle, where=cl*1.3)
    scatter(t, rng, 90, 4, 9, barnacle)
    def mussel(r, R):
        rot = r.uniform(0, 6.3)
        def fn(dx, dy):
            a, d = blobmask(dx, dy, R, r, wob=.05, lobes=(2,), aspect=2.0, rot=rot); dome = np.sqrt(np.clip(1 - d*d, 0, 1))
            c = mix(hexc('#141C33')[None, None]*np.ones_like(a)[..., None], hexc('#3F5A8A'), (dome*.6)**2)
            return dict(a=a, h=dome*R*PX*.4, c=c, sm=.85)
        return fn
    scatter(t, rng, 160, 4, 8, mussel, where=cl)
    return t, dict(nstrength=.9, cav=(5, .5), ao_alb=.5)

def s8():   # Crystal Hollow: violet stone with blue/violet crystal veins
    rng = np.random.default_rng(81); t = Tex('#5A3F7A', smooth=.4); t.emcol = hexc('#9FD8FF')
    F1, F2, ID = voronoi(U + fbm(U, V, 3, 2, 1)*.04, V + fbm(U, V, 3, 2, 2)*.04, 7, 13, .9)
    rid = ((ID*2654435761) % 1000)/1000.0
    edge = sstep(0, .06, F2 - F1)
    t.h = (1 - F1)*1.2*edge + fbm(U, V, 5, 4, 3)*.6 + rid*.4
    tone = np.clip(.5 + .25*fbm(U, V, 4, 3, 5) + .3*(rid - .5) + .2*(1 - F1), 0, 1)
    t.alb = ramp(tone, [(0, '#24183A'), (.35, '#3A2858'), (.65, '#563C78'), (1, '#7A5CA0')])
    t.alb *= (.8 + .2*edge)[..., None]
    # crystal veins: a sparse, continuous network of thin glowing seams
    wu = U + fbm(U, V, 3, 3, 7)*.07; wv = V + fbm(U, V, 3, 3, 8)*.07
    G1, G2, _ = voronoi(wu, wv, 3, 21, 1); gate = sstep(-.3, .05, fbm(U, V, 2, 2, 22))
    width = .025 + .045*sstep(0, .5, fbm(U, V, 4, 2, 23))
    vein = np.clip(1 - (G2 - G1)/width, 0, 1)*gate; vein = sstep(.0, .6, vein)
    H1, H2, _ = voronoi(wu*1, wv, 7, 25, 1); vein2 = np.clip(1 - (H2 - H1)/.012, 0, 1)*sstep(.15, .45, fbm(U, V, 3, 2, 24))*(1 - edge*.0)
    halo = np.clip(blur(vein, 7)*2.2, 0, 1)
    vc = ramp(np.clip(fbm(U, V, 2, 2, 9)*.9 + .5, 0, 1), [(0, '#5FC8FF'), (.5, '#9F86FF'), (1, '#D9A8FF')])
    t.alb = mix(t.alb, hexc('#7A4AD0'), halo*.45); t.alb = mix(t.alb, vc*.85, np.maximum(vein, vein2*.7))
    t.alb = mix(t.alb, hexc('#D8F0FF'), sstep(.85, 1, vein)*.35)
    t.h += vein*.5 + vein2*.2 - halo*.2
    t.em = np.clip(vein*1.0 + vein2*.6 + halo*.18, 0, 1)
    t.sm = .38 + .5*np.maximum(vein, vein2)
    # crystal shards growing out of the veins
    def shard(r, R):
        rot = r.uniform(0, 6.3); asp = r.uniform(2.4, 3.8); cc = hexc(r.choice(['#8FD8FF', '#B58BFF', '#CBA8FF', '#6FC3FF']))
        def fn(dx, dy):
            ca, sa = math.cos(rot), math.sin(rot); u = (dx*ca + dy*sa)/asp; v = -dx*sa + dy*ca
            side = np.abs(v)/R; tip = np.abs(u)/R*.6 + np.abs(v)/R*.5
            dd = np.maximum(side, tip); a = np.clip((1 - dd)*R/1.0 + .5, 0, 1)
            facet = np.where(v > 0, 1.0, .6)*np.where(tip > side, .82, 1.0)
            ridge = np.clip(1 - np.abs(v)/(R*.1), 0, 1)*(tip < side + .05)
            c = cc[None, None]*facet[..., None] + ridge[..., None]*.4 + .15*(1 - dd)[..., None]
            return dict(a=a, h=(1 - dd)*R*PX*.7, c=np.clip(c, 0, 1), sm=.92, em=(.35 + .45*ridge)*np.ones_like(a))
        return fn
    near = blur(vein, 10)
    for _ in range(400):
        x, y = rng.uniform(0, N), rng.uniform(0, N)
        if near[int(y), int(x)] < .2 or rng.uniform() > .7: continue
        for k in range(int(rng.integers(3, 7))):
            R = rng.uniform(8, 18); t.stamp(x + rng.normal(0, 10), y + rng.normal(0, 10), R*4 + 4, shard(rng, R), mark=True)
    t.shadow(.5, 4)
    return t, dict(nstrength=.85, cav=(5, .5), ao_alb=.5)

def s9():   # Old Machine: verdigris rock with embedded riveted metal plate fragments
    rng = np.random.default_rng(91); t = Tex('#3F7A6A', smooth=.3); t.emcol = hexc('#FFC864')
    rough = fbm(U, V, 5, 5, 4); crust = sstep(.12, .17, fbm(U, V, 4, 4, 8) + .06*fbm(U, V, 32, 2, 18))
    C1, C2, _ = voronoi(U + fbm(U, V, 4, 2, 1)*.05, V + fbm(U, V, 4, 2, 2)*.05, 5, 3, 1)
    crack = np.clip(1 - (C2 - C1)/.03, 0, 1)*sstep(0, .35, fbm(U, V, 3, 2, 5))
    t.h = rough*1.4 + crust*.5 + ridged(U, V, 6, 3, 9)*.4 - crack*.8
    tone = np.clip(.5 + .45*rough, 0, 1)
    t.alb = ramp(tone, [(0, '#173430'), (.35, '#24524A'), (.6, '#3A7A68'), (.85, '#5C9E86'), (1, '#7FB89E')])
    t.alb = mix(t.alb, ramp(np.clip(.5 + fbm(U, V, 12, 2, 6), 0, 1), [(0, '#7FC8A8'), (1, '#B8E8D0')]), crust*.55)
    rust = sstep(.25, .55, fbm(U, V, 6, 3, 6)); t.alb = mix(t.alb, hexc('#7A4A2E'), rust*.35)
    t.alb *= (1 - .45*crack)[..., None]
    t.sm = .25 + .1*crust
    def plate(r, W, H):
        rot = r.uniform(-.6, .6) + r.choice((0, math.pi/2)); base = hexc(r.choice(['#B8823E', '#A8743A', '#C98A4A', '#8A6A4A', '#7E9A92']))
        seed = int(r.integers(1e6)); broken = r.uniform(0, 1, 4) < .5
        def fn(dx, dy):
            ca, sa = math.cos(rot), math.sin(rot); u = dx*ca + dy*sa; v = -dx*sa + dy*ca; pu = (u + 4096)/N; pv = (v + 4096)/N
            jag = np.abs(perlin(pu, pv, 24, seed))*26 + perlin(pu, pv, 64, seed+1)*5
            ex = [e - (jag + 6 if b else 0) for e, b in zip([W - u, W + u, H - v, H + v], broken)]
            inside = np.minimum.reduce(ex); a = np.clip(inside/1.0 + .5, 0, 1)
            bev = sstep(0, 5, inside)
            rv = np.zeros_like(u)
            for e, along, b in ((W - u, v, broken[0]), (W + u, v, broken[1]), (H - v, u, broken[2]), (H + v, u, broken[3])):
                k = along/20; fk = (k - np.round(k))*20; d = np.sqrt(fk**2 + (e - 11)**2); rv = np.maximum(rv, np.clip(1 - d/4.5, 0, 1))
            rv *= (inside > 3)
            seam = np.clip(1 - np.abs(u)/1.2, 0, 1)*(W > 70)
            ver = sstep(-.05, .45, perlin(pu, pv, 10, seed + 2)*.8 + .4*sstep(0, 14, 14 - inside))
            c = base[None, None]*(.72 + .28*bev)[..., None]*(1 + .06*np.sin(v*.35))[..., None]
            c = mix(c, hexc('#5FB39A'), np.clip(ver*.8, 0, 1)); c = mix(c, hexc('#F0CC88'), rv*.7*(1 - ver*.6))
            c *= (1 - .5*seam)[..., None]
            h = bev*1.2 + rv*.9 - seam*.4
            return dict(a=a, h=h, c=np.clip(c, 0, 1), sm=.6 + .2*rv - .35*ver)
        return fn
    for _ in range(13):
        W, H = rng.uniform(50, 130), rng.uniform(32, 70); t.stamp(rng.uniform(0, N), rng.uniform(0, N), max(W, H)*1.05 + 20, plate(rng, W, H), mark=True)
    def gear(r, R):
        rot = r.uniform(0, 6.3); a0 = r.uniform(0, 6.3); span = r.uniform(1.6, 3.6)
        def fn(dx, dy):
            d = np.sqrt(dx*dx + dy*dy); th = np.arctan2(dy, dx)
            teeth = sstep(-.25, .25, np.cos(th*18 + rot))*R*.12
            ring = np.minimum(R*.86 + teeth - d, d - R*.55); keep = np.cos(th - a0) > math.cos(span/2)
            a = np.clip(ring + .5, 0, 1)*keep
            c = hexc('#B8823E')[None, None]*(.72 + .28*sstep(0, 4, ring))[..., None]
            c = mix(c, hexc('#5FB39A'), sstep(-.1, .5, perlin((dx + 4096)/N, (dy + 4096)/N, 12, 3))*.7)
            return dict(a=a, h=sstep(0, 4, ring)*1.2, c=c, sm=.55)
        return fn
    for _ in range(3):
        R = rng.uniform(70, 110); t.stamp(rng.uniform(0, N), rng.uniform(0, N), R + 6, gear(rng, R), mark=True)
    t.shadow(.55, 5)
    scatter(t, rng, 40, 3, 5, lambda r, R: pebble(r, R, ['#C98A4A', '#8A6A4A', '#5FB39A'], sm=.6))
    sp = np.random.default_rng(7).uniform(0, 1, (N, N)); gl = np.clip(blur((sp > .99975).astype(np.float32), 1.6)*16, 0, 1)*crack
    t.alb = mix(t.alb, hexc('#FFD27A'), gl); t.em = gl*.8
    return t, dict(nstrength=.9, cav=(5, .5), ao_alb=.5)

def s10():  # The Heartstone: pearly pink living rock, glowing veins
    rng = np.random.default_rng(101); t = Tex('#F0B8C8', smooth=.7); t.emcol = hexc('#FF6FA8')
    wu = U + fbm(U, V, 2, 3, 1)*.07; wv = V + fbm(U, V, 2, 3, 2)*.07
    F1, F2, ID = voronoi(wu, wv, 4, 5, .9)
    lump = sstep(0, 1, np.clip(1 - F1*1.05, 0, 1))
    small = 1 - np.clip(voronoi(wu, wv, 12, 9, .9)[0], 0, 1)
    t.h = lump*2.4 + small*.35 + fbm(U, V, 6, 3, 3)*.4
    irid = np.sin((lump*2.5 + fbm(U, V, 3, 3, 4)*1.5)*np.pi*2)*.5 + .5
    tone = np.clip(.3 + .55*lump + .15*fbm(U, V, 8, 2, 5), 0, 1)
    base = ramp(tone, [(0, '#8A3A62'), (.3, '#C06A90'), (.6, '#EBA8BE'), (.85, '#FAD2DE'), (1, '#FFEDF2')])
    tint = ramp(irid, [(0, '#FFD0DC'), (.33, '#E2CCFF'), (.66, '#FFE2CC'), (1, '#D2F0EE')])
    t.alb = base*mix(np.ones_like(base), tint, .4*lump)
    e = F2 - F1; width = .02 + .04*sstep(-.2, .4, fbm(U, V, 3, 2, 31))
    vein = np.clip(1 - e/width, 0, 1)*sstep(-.35, 0, fbm(U, V, 2, 2, 32)); vein = sstep(0, .7, vein)
    G1, G2, _ = voronoi(U + fbm(U, V, 4, 3, 7)*.05, V + fbm(U, V, 4, 3, 8)*.05, 9, 11, 1)
    fine = np.clip(1 - (G2 - G1)/.03, 0, 1)*sstep(.05, .35, fbm(U, V, 3, 2, 12))*(1 - lump*.7)
    halo = np.clip(blur(vein, 8)*1.6, 0, 1)
    t.alb = mix(t.alb, hexc('#B02A6A'), halo*.5)
    t.alb = mix(t.alb, hexc('#FF3F8E'), vein); t.alb = mix(t.alb, hexc('#FFB0D2'), sstep(.6, 1, vein)*.7)
    t.alb = mix(t.alb, hexc('#E8508E'), fine*.7)
    t.h += vein*.5 - halo*.6 + fine*.2
    t.em = np.clip(vein + fine*.55 + halo*.2, 0, 1)
    t.sm = .55 + .35*lump
    def seed(r, R):
        def fn(dx, dy):
            a, d = blobmask(dx, dy, R, r, wob=.04); dome = np.sqrt(np.clip(1 - d*d, 0, 1))
            c = mix(hexc('#E8D0E0')[None, None]*np.ones_like(a)[..., None], hexc('#FFFFFF'), dome**3)
            return dict(a=a, h=dome*R*PX*.6, c=c, sm=.95)
        return fn
    for _ in range(120):
        x, y = rng.uniform(0, N), rng.uniform(0, N)
        if lump[int(y), int(x)] > .35: continue
        R = rng.uniform(2.5, 6); t.stamp(x, y, R*1.4 + 3, seed(rng, R), mark=True)
    t.shadow(.45, 2.5)
    return t, dict(nstrength=.75, cav=(6, .45), ao_alb=.4)

def surface_sand():   # beach outside the claim: warmer, bigger ripples, fewer bits
    rng = np.random.default_rng(111); t = Tex('#E9C98A', smooth=.12)
    w = fbm(U, V, 2, 3, 2)*.12 + perlin(U, V, 1, 3)*.05
    ph = U*5 + w*2 + .04*np.sin(V*2*np.pi*2)
    fr = ph % 1; rip = np.where(fr < .7, fr/.7, (1 - fr)/.3); rip = sstep(0, 1, rip)
    big = fbm(U, V, 2, 3, 9)
    grain = np.random.default_rng(12).standard_normal((N, N)).astype(np.float32); g2 = blur(grain, .8)
    t.h = rip*.9 + big*.5 + g2*.1 + blur(grain, 2.5)*.3
    tone = .5 + .5*big + .18*rip
    t.alb = ramp(tone, [(0, '#C99A58'), (.35, '#DDB06E'), (.62, '#EBC88A'), (1, '#F7DFAA')])
    t.alb *= (1 + .09*g2)[..., None]
    t.alb = mix(t.alb, hexc('#B98A50'), (1 - rip)*.18)                      # darker sand settles in the troughs
    sp = np.random.default_rng(13).uniform(0, 1, (N, N))
    for thr, c, k in ((.985, '#8E6A45', .6), (.992, '#FFFFFF', .5), (.997, '#D97A5A', .6)):
        m = np.clip(blur((sp > thr).astype(np.float32), .6)*3, 0, 1)*k; t.alb = mix(t.alb, hexc(c), m); sp = np.roll(sp, 53, 1)
    scatter(t, rng, 60, 3, 7, lambda r, R: flake(r, R, ['#FFF4E6', '#F6C3B5', '#FFFFFF']))
    return t, dict(nstrength=.9, cav=(4, .5), ao_alb=.4)

def bedrock():   # undiggable boundary: dark blue-grey, packed angular chips
    rng = np.random.default_rng(121); t = Tex('#3A4252', smooth=.25)
    F1, F2, ID = voronoi(U, V, 9, 5, .95); rid = ((ID*2654435761) % 1000)/1000.0
    G1, G2, ID2 = voronoi(U, V, 22, 6, .95); rid2 = ((ID2*2654435761) % 1000)/1000.0
    e1 = sstep(0, .07, F2 - F1); e2 = sstep(0, .08, G2 - G1)
    t.h = e1*1.2 + e2*.5 + rid*.4 + fbm(U, V, 8, 4, 3)*.35
    tone = np.clip(.5 + .25*(rid - .5) + .15*(rid2 - .5) + .15*fbm(U, V, 4, 3, 4), 0, 1)
    t.alb = ramp(tone, [(0, '#1A1E28'), (.4, '#2A3040'), (.7, '#3A4252'), (1, '#525C6E')])
    t.alb *= (.72 + .2*e1 + .08*e2)[..., None]
    # faint compression banding
    t.alb *= (1 - .06*np.sin(V*2*np.pi*6 + fbm(U, V, 2, 2, 9)*3))[..., None]
    t.sm = .22 + .1*e1
    return t, dict(nstrength=.8, cav=(5, .5), ao_alb=.5)

ALL = dict(s1=s1, s2=s2, s3=s3, s4=s4, s5=s5, s6=s6, s7=s7, s8=s8, s9=s9, s10=s10, surface_sand=surface_sand, bedrock=bedrock)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)
    for name in (sys.argv[1:] or list(ALL)):
        t, kw = ALL[name](); t.finish(name, outdir=OUT, prevdir=PREV, **kw); print('wrote', name)
