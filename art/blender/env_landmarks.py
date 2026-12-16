"""Burrowbay landmarks: lighthouse, pier, boats, boardwalk kit. Run: blender -b --factory-startup -P art/blender/env_landmarks.py [-- name ...]"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from town_kit import *

# ------------------------------------------------------------------------------------------------ hulls
def hull(L, B, D, rise=.25, n=18, k=7, transom=.6, th=.06, outer='Town_HullWhite', inner='Town_Plank', bottom='Town_HullRed', water=0.0, stripe='Town_HullBlue', bowlift=.35):
    """Open hull, bow towards -Y. Keel at z=-D (amidships), sheer at z=0 rising to the ends. The bottom paint starts at z=water."""
    def bw(t): return max(.015, B/2*((1-abs(t)**1.8) if t < 0 else (1-(1-transom)*t*t)))
    def zk(t): return -D*((1-abs(t)**2.6) if t < 0 else (1-.35*t**2))
    def zs(t): return rise*t*t+(bowlift*t*t if t < 0 else 0)
    def ring(t, off):
        b = bw(t)-off; z0 = zk(t)+off; z1 = zs(t); R_ = []
        for j in range(k+1):
            th_ = j/k*math.pi/2; x = max(.005, b)*math.sin(th_)**.6; z = z1-(z1-z0)*math.cos(th_)**1.2; R_.append((x, z))
        return [(-x, z) for x, z in reversed(R_[1:])]+R_
    ts = [-1+2*i/n for i in range(n+1)]; ys = [t*L/2 for t in ts]; m = 2*k+1
    def surf(off, flip):
        V = []; F = []
        for i, t in enumerate(ts): V += [(x, ys[i], z) for x, z in ring(t, off)]
        for i in range(n):
            for j in range(m-1):
                a = i*m+j; f = (a, a+1, a+m+1, a+m); F.append(f[::-1] if flip else f)
        return V, F
    Vo, Fo = surf(0, False); Vi, Fi = surf(th, True)
    o = raw(Vo, Fo, outer, 50); i_ = raw(Vi, Fi, inner, 50)
    # orient outer normals outward
    me = o.data; me.update()
    if sum(p.normal.x*p.center.x for p in me.polygons) < 0: me.flip_normals()
    me = i_.data
    if sum(p.normal.x*p.center.x for p in me.polygons) > 0: me.flip_normals()
    # gunwale caps and transom/bow closures
    P = [o, i_]
    for side in (0, m-1):
        V = []; F = []
        for ii, t in enumerate(ts):
            xo, zo = ring(t, 0)[side]; xi, zi = ring(t, th)[side]; V += [(xo, ys[ii], zo), (xi, ys[ii], zi)]
        F = [(2*ii, 2*ii+2, 2*ii+3, 2*ii+1) for ii in range(n)]; g = raw(V, F, outer);
        if sum(p.normal.z for p in g.data.polygons) < 0: g.data.flip_normals()
        P.append(g)
    for ii, s in ((n, 1), (0, -1)):
        ro = ring(ts[ii], 0); ri = ring(ts[ii], th); V = [(x, ys[ii], z) for x, z in ro]+[(x, ys[ii], z) for x, z in reversed(ri)]
        bm = bmesh.new(); vv = [bm.verts.new(v) for v in V]; f = bm.faces.new(vv); bm.normal_update()
        if f.normal.y*s < 0: f.normal_flip()
        bmesh.ops.triangulate(bm, faces=[f]); me = bpy.data.meshes.new('tr'); bm.to_mesh(me); bm.free(); P.append(link(me, 'tr', outer))
    # solid transom plate (outer and inner faces)
    for off, sgn in ((0, 1), (th, -1)):
        ro = ring(ts[n], off); yy = ys[n]-(th if off else 0); bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, yy, z)) for x, z in ro]); bm.normal_update()
        if f.normal.y*sgn < 0: f.normal_flip()
        bmesh.ops.triangulate(bm, faces=[f]); me = bpy.data.meshes.new('tp'); bm.to_mesh(me); bm.free(); P.append(link(me, 'tp', outer if off == 0 else inner))
    # paint with clean edges: the bottom is cut along the waterline, the stripe is the second row of planks down from the sheer
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), dist=1e-5, plane_co=(0, 0, water), plane_no=(0, 0, 1)); bm.to_mesh(o.data); bm.free()
    paint_by(o, bottom, lambda c: c.z < water)
    def down(c): t = max(-1, min(1, 2*c.y/L)); return (zs(t)-c.z)/max(1e-6, zs(t)-zk(t))
    lo, hi = (math.cos((k-j)/k*math.pi/2)**1.2 for j in (1, 2))
    if stripe: paint_by(o, stripe, lambda c: lo < down(c) < hi)
    def floor(z, m, t0=-.98, t1=.98, n=40):
        """A deck at height z, cut to the inside of the hull."""
        half = []
        for i in range(n+1):
            t = t0+(t1-t0)*i/n; c = (zs(t)-z)/(zs(t)-zk(t)-th)
            if c < 1: half.append((max(.01, (bw(t)-th)*math.sin(math.acos(c**(1/1.2)))**.6), t*L/2))
        bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, z)) for x, y in half]+[bm.verts.new((-x, y, z)) for x, y in reversed(half)]); bm.normal_update()
        if f.normal.z < 0: f.normal_flip()
        bmesh.ops.triangulate(bm, faces=[f]); me = bpy.data.meshes.new('dk'); bm.to_mesh(me); bm.free(); return link(me, 'dk', m)
    return P, bw, zk, zs, floor

# ------------------------------------------------------------------------------------------------ boats
def boat_dinghy():
    L, B, D = 3.2, 1.35, .5; S = {}
    P, bw, zk, zs, floor = hull(L, B, D, .12, transom=.62, th=.05, water=-.28, stripe='Town_Sky', bowlift=.12)
    # thwarts, ribs, floor boards, oarlocks, oars, a rope painter
    for y in (-.55, .2, .95): t = 2*y/L; P.append(cb((2*bw(t)-.12, .24, .05), 'Town_PlankWarm', (0, y, zs(t)-.2), c=.012))
    for i in range(7):
        y = -1.1+.36*i; t = 2*y/L; b = bw(t)-.06; P.append(tube('rib', [(-b*.97, y, zs(t)-.06), (-b*.7, y, zk(t)*.6), (0, y, zk(t)+.07), (b*.7, y, zk(t)*.6), (b*.97, y, zs(t)-.06)], .02, 'Town_Timber', 5, smooth_pts=3))
    # a floor right across, 8 cm above the line the game floats her at (-0.38), so the sea never shows inside
    fz = -.3; P.append(floor(fz, 'Town_Plank'))
    for x in (-.3, -.1, .1, .3): P.append(cb((.015, 1.7, .006), 'Town_Timber', (x, .15, fz+.003), c=0, cell=0))
    for s in (-1, 1):
        t = 2*.2/L; P += [cyl('ol', .025, .1, 'Brass', (s*(bw(t)-.02), .2, zs(t)+.05), n=8, bv=0)]
        P += [pole((s*.3, -.75, fz+.04), (s*.36, 1.1, fz+.17), .025, 'Town_Timber', 6), place(slab(rr(.14, .5, .05), .03, 'Town_Timber', c=.008), (s*.22, -.8, fz+.035), (90, 0, 12*s))]
    P += [rope([(0, -L/2+.05, zs(-1)-.06), (0, -L/2-.1, zs(-1)-.2), (.1, -L/2-.3, -.3), (.2, -L/2-.6, -.32)], .015, n=5)]
    P += [lathe('bkt', [(0, 0), (.1, 0), (.13, .16), (0, .02)], 'Town_Lemon', (.12, .62, fz), n=10)]
    t = text('PIP', .1, .01, 'Town_Navy', bv=.002); xform(t, rot=(0, 0, 180)); P += [place(t, (0, L/2+.005, zs(1)-.14))]
    S['Hull'] = P
    return S

def boat_fishing():
    L, B, D = 8.0, 2.9, 1.3; S = {}
    P, bw, zk, zs, floor = hull(L, B, D, .35, n=22, k=8, transom=.68, th=.08, outer='Town_HullWhite', inner='Town_HullWhite', bottom='Town_HullRed', water=-.45, stripe='Town_Navy', bowlift=.5)
    # deck at sheer-0.45
    dz = -.42; P.append(floor(dz, 'Town_Plank'))
    for i in range(9): x = -1.0+i*.25; y0 = -2.6+1.7*abs(x)**2; P.append(cb((.02, 3.7-y0, .01), 'Town_PlankWarm', (x, (3.7+y0)/2, dz+.005), c=0, cell=0))
    # rubbing strake and fenders
    for s in (-1, 1):
        P.append(tube('rs', [(s*(bw(t)+.03), t*L/2, zs(t)-.06) for t in [-.96+1.92*i/20 for i in range(21)]], .05, 'Town_Timber', 6))
        for y in (-1.6, -.2, 1.2, 2.4): t = 2*y/L; P += [rope([(s*(bw(t)), y, zs(t)-.04), (s*(bw(t)+.12), y, zs(t)-.25)], .01, n=4, sm=0), lathe('fd', [(0, 0), (.09, .03), (.11, .15), (.09, .27), (0, .3)], ('Town_Red', 'Town_Lemon', 'Town_White', 'Town_Sky')[int(y+2) % 4], (s*(bw(t)+.14), y, zs(t)-.6), n=10)]
    # wheelhouse
    wy, wz = .6, dz; ww, wd, wh = 1.9, 1.8, 1.7
    P += [cb((ww, wd, wh), 'Town_White', (0, wy, wz+wh/2), c=.05)]
    P += [cb((ww+.3, wd+.4, .14), 'Town_Sky', (0, wy+.05, wz+wh+.07), c=.04), cb((ww+.4, wd+.5, .06), 'Town_Navy', (0, wy+.05, wz+wh+.17), c=.02)]
    for x in (-.5, .1, .65): P += [cb((.45, .03, .5), 'Town_GlassDark', (x-.05, wy-wd/2-.01, wz+wh-.5), c=.01)]
    for s in (-1, 1): P += [cb((.03, .5, .45), 'Town_GlassDark', (s*(ww/2+.01), wy-.3, wz+wh-.5), c=.01), cyl('port', .14, .04, 'Brass', (s*(ww/2+.02), wy+.45, wz+wh-.55), (0, 90, 0), .01, 1, 14), cyl('pg', .1, .05, 'Town_GlassDark', (s*(ww/2+.02), wy+.45, wz+wh-.55), (0, 90, 0), 0, 1, 12)]
    P += [cb((.75, .06, 1.3), 'Town_Red', (.4, wy+wd/2+.02, wz+.65), c=.02)] if False else [cb((.7, .06, 1.35), 'Town_Sky', (.35, wy+wd/2+.02, wz+.68), c=.02)]
    P += [cb((ww+.04, wd+.04, .25), 'Town_Sky', (0, wy, wz+.4), c=.03)]
    # stack, mast, boom, rigging, lamp
    P += [cyl('stk', .13, .9, 'Town_Navy', (-.55, wy+.4, wz+wh+.6), n=12, bv=.01), cyl('stb', .15, .1, 'Town_Red', (-.55, wy+.4, wz+wh+1.0), n=12, bv=.01)]
    mz = wz+wh+.2; P += [pole((0, wy-.3, mz), (0, wy-.3, mz+3.6), .07, 'Town_Timber', 10, r1=.05), pole((0, wy-.3, mz+2.6), (-.7, wy-.3, mz+2.6), .03, 'Town_Timber', 6), pole((0, wy-.3, mz+2.6), (.7, wy-.3, mz+2.6), .03, 'Town_Timber', 6)]
    P += [pole((0, wy-.25, mz+.3), (0, 3.0, mz+.9), .05, 'Town_Timber', 8)]
    for a, b in (((0, wy-.3, mz+3.6), (0, -L/2+.12, zs(-1)+.02)), ((0, wy-.3, mz+3.6), (0, 3.0, mz+.9)), ((-.7, wy-.3, mz+2.6), (-bw(0)+.05, wy-.3, zs(0))), ((.7, wy-.3, mz+2.6), (bw(0)-.05, wy-.3, zs(0)))):
        P.append(tube('rg', [a, b], .008, 'Town_Iron', 4))
    P += [cyl('ml', .06, .14, 'Town_Lamp', (0, wy-.42, mz+3.2), n=8, bv=0), place(slab([(0, 0), (.6, .12), (0, .26)], .015, 'Town_Lemon', c=.004), (.02, wy-.3, mz+3.35))]
    # nets piled at the stern, crates of fish, lobster-pot buoys, a life ring
    net = rock(.55, 'Town_FrondDeep', seed=4, sq=.45, sub=2, rough=.3, loc=(-.35, 2.9, dz), scale=(1.1, .9, 1))
    P += [net, rock(.32, 'Town_Rope', seed=7, sq=.5, sub=1, rough=.25, loc=(.6, 3.1, dz))]
    for i, (x, y) in enumerate(((.75, 2.1), (.7, 1.6))): P += crate(.55, .45, .32, 'Town_Sky' if i else 'Town_PlankWarm', loc=(x, y, dz), rz=8*i) + [ball(.06, 'Town_Zinc', (x+R(-.15, .15), y+R(-.1, .1), dz+.32), (2.2, 1, .6), 8, 5) for _ in range(4)]
    for x, y, c in ((-.8, 1.7, 'Town_Lemon'), (-.95, 2.2, 'Town_Red')): P += [ball(.17, c, (x, y, dz+.17), (1, 1, 1.25), 12, 8), pole((x, y, dz+.35), (x, y, dz+.7), .015, 'Town_Iron', 5)]
    P += life_ring(.3, (ww/2+.03, wy-.2, wz+1.0), (90, 0, 90))
    # name boards on both bows + stern
    for s in (-1, 1):
        t = text('THE STUBBORN CLAM', .17, .02, 'Town_White', bv=.004); y0 = -1.9
        for v in t.data.vertices:
            u, d, h = v.co.x, v.co.y, v.co.z; y = y0+s*u; tt = 2*y/L; v.co = Vector((s*(bw(tt)+.012-d), y, zs(tt)-.24+h))
        t.data.update(); P.append(t)
    t = text('THE STUBBORN CLAM', .16, .02, 'Town_Navy', bv=.004); xform(t, rot=(0, 0, 180)); P.append(place(t, (0, L/2+.01, zs(1)-.22)))
    t = text('BURROWBAY', .1, .015, 'Town_Navy', bv=.003); xform(t, rot=(0, 0, 180)); P.append(place(t, (0, L/2+.01, zs(1)-.42)))
    # clam emblem on the wheelhouse front
    P += turn([lathe('cl', [(0, 0), (.25, 0), (.18, .08), (0, .1)], 'Shell_Pink', n=12, scale=(1, 1, 1))], (0, wy-wd/2-.02, wz+wh-.05), (90, 0, 0))
    S['Boat'] = P
    return S

# ------------------------------------------------------------------------------------------------ lighthouse
def lighthouse():
    S = {}; P = []
    # rocks
    for i, (x, y, r, sq) in enumerate(((0, 0, 4.6, .45), (3.6, -2.4, 3.0, .6), (-3.8, -1.6, 2.8, .55), (-2.4, 3.4, 3.2, .5), (3.4, 2.8, 2.6, .6), (.8, -4.4, 2.0, .55), (-5.0, 2.2, 1.8, .6), (5.4, .3, 1.9, .55), (-1.6, -5.2, 1.3, .6), (5.6, -3.8, 1.2, .7), (-5.6, -3.4, 1.4, .6), (1.2, 5.6, 1.6, .55))):
        P.append(rock(r, ('Town_Rock', 'Town_RockDark', 'Town_Rock', 'Town_Stone')[i % 4], seed=10+i, sq=sq, sub=3 if i < 3 else 2, rough=.22, loc=(x, y, -.4 if i else -.6), rot=(0, 0, i*40)))
    for i in range(14):
        a = R(0, 6.28); d = R(5.5, 7.5); P.append(rock(R(.3, .7), random.choice(('Town_Rock', 'Town_RockDark')), seed=40+i, sq=.6, sub=1, loc=(math.cos(a)*d, math.sin(a)*d, -.1)))
    base = 2.4
    # concrete foot + steps
    P += [cyl('ft', 2.7, .6, 'Town_Stone', (0, 0, base-.3), n=24, bv=.06)]
    for i in range(5): P.append(cb((1.3, .5, base-.25*(i+1)+.1), 'Town_Stone', (0, -2.95-.45*i, (base-.25*(i+1)+.1)/2+0), c=.03))
    # striped tapered tower
    H = 15.0; r0, r1 = 2.0, 1.35; prof = [(r0+.1, base), (r0, base+.2)] + [(r0+(r1-r0)*(z/H), base+z) for z in [.5+i*.75 for i in range(int(H/.75))]] + [(r1, base+H)]
    tw = lathe('tw', prof+[(r1, base+H)], 'Town_White', n=32, angle=50)
    band = 2.5; paint_by(tw, 'Town_Red', lambda c: int((c.z-base)/band) % 2 == 1)
    P.append(tw)
    # door, windows
    P += [cb((1.1, .3, 2.0), 'Town_Navy', (0, -r0+.08, base+1.1), c=.04), place(plate(rr(1.4, .35, .1), .15, 'Town_White', c=.03), (0, -r0+.1, base+2.25)), lathe('dl', [(0, 0), (.08, 0), (.06, .1), (0, .12)], 'Brass', (.32, -r0-.05, base+1.1), (90, 0, 0), 8)]
    for i, z in enumerate((4.5, 8.0, 11.5)):
        a = math.radians(-90+(40 if i % 2 else -40)); rr_ = r0+(r1-r0)*(z/H); x, y = math.cos(a)*rr_, math.sin(a)*rr_
        P += turn([cb((.5, .3, .8), 'Town_GlassDark', (0, 0, 0), c=.04), cb((.66, .2, .96), 'Town_White', (0, .06, 0), c=.04), cb((.8, .3, .1), 'Town_White', (0, -.05, -.48), c=.02)], (x, y, base+z), (0, 0, math.degrees(a)+90))
    # gallery: corbels, deck, railing
    gz = base+H
    P += [lathe('cor', [(r1, gz-.8), (r1+.4, gz-.3), (r1+1.0, gz-.05), (r1+1.0, gz+.15), (0, gz+.15)], 'Town_White', n=32, angle=40)]
    for i in range(16): a = 2*math.pi*i/16; P.append(cb((.18, .6, .5), 'Town_White', (math.cos(a)*(r1+.3), math.sin(a)*(r1+.3), gz-.35), (0, 0, math.degrees(a)+90), .03))
    for i in range(24):
        a = 2*math.pi*i/24; P.append(pole((math.cos(a)*(r1+.9), math.sin(a)*(r1+.9), gz+.15), (math.cos(a)*(r1+.9), math.sin(a)*(r1+.9), gz+1.15), .03, 'Town_Navy', 6))
    P += [lathe_ring('rl', r1+.9, .05, 'Town_Navy', (0, 0, gz+1.15), (0, 0, 0), 48, 6, (1, 1, 1)), lathe_ring('rl2', r1+.9, .03, 'Town_Navy', (0, 0, gz+.65), (0, 0, 0), 48, 5, (1, 1, 1))]
    # lamp room: base wall, glazing, mullions, red dome roof, vent, vane
    lr = 1.05; lz = gz+.15
    P += [cyl('lb', lr, .9, 'Town_White', (0, 0, lz+.45), n=24, bv=.03)]
    S['Glass'] = [cyl('lg', lr-.05, 1.6, 'Glass', (0, 0, lz+.9+.8), n=16, bv=0)]
    for i in range(8): a = 2*math.pi*i/8; P.append(cb((.08, .08, 1.6), 'Town_Navy', (math.cos(a)*lr, math.sin(a)*lr, lz+1.7), (0, 0, math.degrees(a)), .015))
    P += [lathe('dome', [(0, lz+2.5+1.35), (.25, lz+2.5+1.2), (.7, lz+2.5+.8), (1.05, lz+2.5+.35), (1.25, lz+2.5+.05), (1.25, lz+2.5), (0, lz+2.5)], 'Town_Red', n=24, angle=50)]
    P += [ball(.22, 'Town_Navy', (0, 0, lz+2.5+1.45), u=12, v=8), pole((0, 0, lz+2.5+1.6), (0, 0, lz+2.5+2.5), .03, 'Town_Navy', 6), ball(.07, 'Gold', (0, 0, lz+2.5+2.55), u=8, v=6)]
    P += [place(slab([(-.5, -.06), (.3, -.06), (.3, -.15), (.55, 0), (.3, .15), (.3, .06), (-.5, .06), (-.6, .18), (-.6, -.18)], .02, 'Gold', c=.005), (0, 0, lz+2.5+2.25))]
    P += [lathe('lrf', [(0, lz+2.45), (lr+.05, lz+2.45), (lr+.05, lz+2.55), (0, lz+2.55)], 'Town_White', n=24)]
    S['Lamp'] = [ball(.42, 'Town_Lamp', (0, 0, lz+1.7), (1, 1, 1.15), 16, 10), cyl('lens', .5, .25, 'Town_EmberHot', (0, 0, lz+1.7), n=16, bv=0)]
    P += [cyl('lp', .2, .9, 'Brass', (0, 0, lz+1.0), n=12, bv=.01)]
    S['Tower'] = P
    return S

# ------------------------------------------------------------------------------------------------ pier
def piling(x, y, top, bottom=-5.0, r=.2):
    P = [cyl('pl', r, top-bottom, 'Town_Timber', (x, y, (top+bottom)/2), n=10, bv=.02)]
    P += [cyl('al', r+.025, 1.4, 'Town_TimberDark', (x, y, -1.1), n=10, bv=.01), cyl('wl', r+.035, .25, 'Leaf_Dark', (x, y, -.4), n=10, bv=.01)]
    P += [ball(.05, 'Town_White', (x+math.cos(a)*(r+.03), y+math.sin(a)*(r+.03), -.7-R(0, .4)), (1, 1, .7), 6, 4) for a in [R(0, 6.28) for _ in range(5)]]
    P += [cyl('cap', r+.02, .06, 'Town_Iron', (x, y, top+.02), n=10, bv=.01)]
    return P

def pier_deck(L, W, end=False):
    P = deck(W, L, 0, PLANKS, board=.26, t=.07, along='x')
    for x in (-W/2+.25, 0, W/2-.25): P.append(cb((.2, L, .28), 'Town_TimberDark', (x, 0, -.21), c=.02))
    ny = 3 if not end else 3
    for j in range(ny):
        y = -L/2+L*j/(ny-1) if not end else -L/2+L*j/(ny-1)
        y = max(-L/2+.3, min(L/2-.3, y)); P.append(cb((W+.4, .24, .3), 'Town_TimberDark', (0, y, -.22), c=.02))
        for x in (-W/2, W/2): P += piling(x, y, -.06)
        P += [beam((-W/2, y, -.5), (W/2, y, -2.4), .1, .14, 'Town_Timber'), beam((W/2, y, -.5), (-W/2, y, -2.4), .1, .14, 'Town_Timber')]
    return P

def pier_rail(L, x, end_post=True):
    P = []; n = int(L/2)
    for i in range(n+(1 if end_post else 0)):
        y = -L/2+2*i; P += [cb((.16, .16, 1.15), 'Town_White', (x, y, .5), c=.025), cb((.22, .22, .08), 'Town_White', (x, y, 1.1), c=.02)]
    P += [cb((.1, L, .1), 'Town_White', (x, 0, 1.0), c=.02), cb((.06, L, .08), 'Town_White', (x, 0, .55), c=.015)]
    return P

def pier_section():
    L, W = 6.0, 4.0; P = pier_deck(L, W)
    for s in (-1, 1): P += pier_rail(L, s*(W/2-.08), end_post=False)
    P += turn(lantern(k=1.3), (W/2-.08, 1.0, 1.14))
    return {'Pier': P}

def pier_end():
    L, W = 6.0, 4.0; P = pier_deck(L, W, True)
    for s in (-1, 1): P += pier_rail(L, s*(W/2-.08))
    # end rail across -Y
    P += [cb((W, .1, .1), 'Town_White', (0, -L/2+.08, 1.0), c=.02), cb((W, .06, .08), 'Town_White', (0, -L/2+.08, .55), c=.015)] + [cb((.16, .16, 1.15), 'Town_White', (x, -L/2+.08, .5), c=.025) for x in (-1, 0, 1)]
    # bollards with rope, lamp post, life ring stand, ladder, bench
    for x, y in ((-1.4, -2.2), (1.4, -2.2), (1.4, 1.5)):
        P += [lathe('bol', [(0, 0), (.2, 0), (.2, .05), (.14, .1), (.12, .4), (.2, .5), (.22, .58), (.1, .64), (0, .65)], 'Town_Iron', (x, y, 0), n=14, angle=40)]
    P += [tube('rp', [(1.4+.13*math.cos(a), -2.2+.13*math.sin(a), .25+.012*a) for a in [i*.4 for i in range(40)]], .03, 'Town_Rope', 6), rope([(1.53, -2.2, .4), (W/2+.1, -2.6, .3), (W/2+.4, -3.2, -.4)], .03)]
    P += [lathe('lp', [(0, 0), (.2, 0), (.17, .15), (.08, .3), (.06, 3.0), (.1, 3.05), (0, 3.06)], 'Town_Navy', (-1.5, 1.2, 0), n=10), cb((.08, .6, .08), 'Town_Navy', (-1.5, .95, 3.0), c=.01)] + turn(lantern(k=1.4), (-1.5, .7, 2.45)) + [cb((.04, .04, .1), 'Town_Iron', (-1.5, .7, 2.96), c=.005)]
    P += [cb((.1, .1, 1.4), 'Town_Red', (W/2-.3, .2, .7), c=.02)] + life_ring(.3, (W/2-.3, .14, 1.05), (90, 0, 0))
    for s in (-1, 1): P.append(cb((.08, .08, 3.6), 'Steel', (-.5+s*.3, -L/2-.1, -1.5), c=.015))
    P += [pole((-.8, -L/2-.12, -3.0+.35*i), (-.2, -L/2-.12, -3.0+.35*i), .025, 'Steel', 5) for i in range(9)]
    P += [tube('lh', [(-.5+s*.3, -L/2-.1, .3), (-.5+s*.3, -L/2-.1, .9), (-.5+s*.3, -L/2+.15, .95)], .03, 'Steel', 6, smooth_pts=2) for s in (-1, 1)]
    P += bench_geo((-W/2+.5, 0, 0), 90)
    return {'Pier': P}

def bench_geo(loc=(0, 0, 0), rz=0, w=1.8, m='Town_PlankWarm', frame='Town_Navy'):
    P = []
    for s in (-1, 1): P += [place(slab([(-.25, 0), (-.18, 0), (-.18, .4), (.22, .4), (.25, 0), (.32, 0), (.28, .48), (-.2, .48), (-.24, .9), (-.3, .9)], .06, frame, c=.012), (s*(w/2-.15), 0, 0), (0, 0, 90))]
    for i in range(3): P.append(cb((w, .12, .04), m, (0, -.2+i*.13, .5), c=.012))
    for i in range(2): P.append(cb((w, .04, .12), m, (0, .24+.03*i, .66+.15*i), (-12, 0, 0), .012))
    return turn(P, loc, (0, 0, rz))

# ------------------------------------------------------------------------------------------------ boardwalk kit
BW_Z = .6
def boardwalk_tile():
    P = deck(4.0, 4.0, BW_Z, PLANKS, board=.25, t=.07, along='x', jitter=.004)
    for x in (-1.85, 0, 1.85): P.append(cb((.14, 4.0, .2), 'Town_TimberDark', (x, 0, BW_Z-.17), c=.015))
    for x in (-1.85, 1.85):
        for y in (-1.75, 1.75): P += [cb((.2, .2, BW_Z-.07), 'Town_Timber', (x, y, (BW_Z-.07)/2), c=.025)]
    for y in (-1.75, 1.75): P.append(cb((4.0, .12, .18), 'Town_TimberDark', (0, y, BW_Z-.36), c=.015))
    P += [cb((.04, 4.0, .015), 'Town_Iron', (x, 0, BW_Z+.001), c=0, cell=0) for x in ()]
    for x in (-1.85, 0, 1.85):
        for y in [-1.75+.5*i for i in range(8)]: P.append(stud(.018, 'Town_Iron', (x, y, BW_Z), (90, 0, 0), n=6))
    return {'Tile': P}

def boardwalk_rail():
    P = []
    for x in (-2, 0):
        P += [cb((.16, .16, 1.0), 'Town_White', (x, 0, .5), c=.025), cb((.22, .22, .06), 'Town_White', (x, 0, 1.02), c=.02), lathe('fn', [(0, 0), (.08, .02), (.06, .1), (0, .16)], 'Town_White', (x, 0, 1.05), n=10)]
    P += [cb((4.0, .1, .1), 'Town_White', (0, 0, .92), c=.025), cb((4.0, .06, .08), 'Town_White', (0, 0, .2), c=.015)]
    for i in range(16):
        x = -1.875+.25*i
        if abs(x+2) < .1 or abs(x) < .1: continue
        P.append(cb((.05, .05, .68), 'Town_White', (x, 0, .54), c=.01))
    return {'Rail': P}

def boardwalk_stairs():
    P = []; n = 4; rise = BW_Z/(n+0.0); run = .38; w = 2.0
    for i in range(n):
        z = BW_Z-rise*(i+1)+rise*0; y = -run*(i+.5)
        if i == n-1: break
        P += deck(w, run, BW_Z-rise*(i+1), PLANKS, board=run, t=.06, along='x', loc=(0, y, 0))
    for s in (-1, 1):
        P += [beam((s*(w/2-.04), .0, BW_Z-.05), (s*(w/2-.04), -run*(n-1)-.1, 0.0), .08, .3, 'Town_TimberDark', up=(0, 0, 1))]
        P += [cb((.14, .14, 1.0+BW_Z), 'Town_White', (s*(w/2+.06), -.05, (1.0+BW_Z)/2), c=.025), cb((.14, .14, 1.0), 'Town_White', (s*(w/2+.06), -run*(n-1)-.05, .5), c=.025)]
        P += [beam((s*(w/2+.06), -.05, BW_Z+.92), (s*(w/2+.06), -run*(n-1)-.05, .92), .1, .1, 'Town_White')]
        P += [lathe('fn', [(0, 0), (.07, .02), (.05, .1), (0, .14)], 'Town_White', (s*(w/2+.06), y_, z_), n=8) for y_, z_ in ((-.05, BW_Z+1.0), (-run*(n-1)-.05, 1.0))]
    return {'Stairs': P}

if __name__ == '__main__':
    make('lighthouse', 'Env', lighthouse, ao=1.5, view=(1.0, -1.6, .45))
    make('pier_section', 'Env', pier_section, gmat='Water_Sea', gz=-1.2, view=(1.3, -1.0, .45))
    make('pier_end', 'Env', pier_end, gmat='Water_Sea', gz=-1.2, view=(1.0, -1.2, .6))
    make('boat_dinghy', 'Env', boat_dinghy, gmat='Water_Sea', gz=-.22, lens=50, view=(1.3, -1.0, .7))
    make('boat_fishing', 'Env', boat_fishing, gmat='Water_Sea', gz=-.55, view=(1.4, -1.1, .5))
    make('boardwalk_tile', 'Env', boardwalk_tile, lens=50)
    make('boardwalk_rail', 'Env', boardwalk_rail, lens=50)
    make('boardwalk_stairs', 'Env', boardwalk_stairs, lens=50, view=(1.2, -1.2, .6))
