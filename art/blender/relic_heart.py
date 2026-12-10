"""Relics, set 10 — The Heartstone (850-1000 m): gifts grown by Grandmother Burrow herself. Pearly pinks, nacre,
soft sea-glass glows. tide_rune and lullaby_stone glow."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

@relic('tide_rune', view=(22, 12))
def tide_rune():
    """A smooth pink rune-stone carved with a glowing curling-wave sigil and a ring of tide-dots."""
    out = [(x*1.0, z) for x, z in rrect(.15, .2, .06, 6)]
    st = slab(out, .05, 'Relic_HeartStoneDeep', c=.018, poke=2)
    for v in st.data.vertices: v.co.y *= 1 + .5*max(0, 1-(v.co.x/.075)**2-(v.co.z/.1)**2)
    st.data.update(); P = [st]
    # wave sigil: a curl and two swells, plus moon dots
    wave = [(-.05, -.01), (-.03, .0), (-.012, .0), (.0, .018), (.0, .038), (-.014, .046), (-.026, .036), (-.018, .024)]
    P.append(pipe([(x, -.037, z) for x, z in wave], .0045, 'Relic_TideGlow', 6, sm=3))
    for k in range(2):
        pts = [(-.05+.025*i, -.033, -.035-.022*k + .008*math.sin(i*math.pi/2)) for i in range(5)]
        P.append(pipe(pts, .0035, 'Relic_TideGlow', 6, sm=3))
    for i in range(7):
        a = math.radians(30 + 20*i); P.append(ball(.0045, 'Relic_TideGlow', (.052*math.cos(a)+.005, -.032, .045*math.sin(a)+.03), (1, .5, 1), u=6, v=4))
    P += crust(st, 'Relic_Nacre', 6, .008, 2, where=lambda c, n: n.y > .2, flat=.5)
    return P

@relic('barnacle_crown', view=(26, 22))
def barnacle_crown():
    """A crown the sea grew: a nacre band, barnacle turrets for points, pearls on top and a scallop at the front."""
    P = [lat([(.068, 0), (.074, .0), (.078, .03), (.074, .04), (.068, .04)], 'Relic_Nacre', n=32, angle=60), lat([(.068, .04), (.062, .036), (.062, .004), (.068, 0)], 'Relic_HeartStoneDeep', n=32)]
    for z in (.006, .034): P.append(ring_(.077, .0035, 'Relic_GoldTrim', (0, 0, z), n=32, k=4))
    for i in range(8):
        a = 2*math.pi*i/8 - math.pi/2; big = i % 2 == 0; h = .06 if big else .042
        pt = slab([(-.022, 0), (.022, 0), (.006, h*.8), (0, h), (-.006, h*.8)], .008, 'Relic_Nacre', c=.003)
        wrap_z(pt, .074); xform(pt, (0, 0, .036), (0, 0, math.degrees(a)+90)); P.append(pt)
        x, y = .075*math.cos(a), .075*math.sin(a); P.append(ball(.009 if big else .007, 'Heart_Pearl', (x, y, .036+h+.004), u=10, v=6))
    rnd = random.Random(4)
    for i in range(14):   # barnacle clusters crusting the band
        a = 2*math.pi*rnd.random(); z = rnd.uniform(.008, .03); r = rnd.uniform(.006, .01)
        b = lat([(0, 0), (r, 0), (r*.8, r*.7), (r*.5, r*.95), (r*.35, r*.85), (0, r*.7)], 'Relic_Barnacle', n=7, angle=1)
        paint(b, 'Relic_HeartStoneDeep', lambda c, n: c.z > r*.8)
        P.append(xform(b, (.078*math.cos(a), .078*math.sin(a), z), (0, 90, math.degrees(a))))
    sc = slab([(.026*math.cos(math.radians(a)), .026*math.sin(math.radians(a))+.004) for a in range(-20, 201, 20)] + [(-.006, -.018), (.006, -.018)], .006, 'Relic_ScalePink', c=.002)
    for k in range(5): P.append(pipe([(0, -.004, -.012), ((-.02+.01*k)*1.0, -.004, .02)], .0018, 'Relic_HeartStoneDeep', 4, sm=0))
    P[-5:] = turn(P[-5:], (0, -.082, .022), (0, 0, 0))
    P += [xform(sc, (0, -.08, .022), (0, 0, 0))]
    return P

@relic('pearl_comb', view=(18, 16))
def pearl_comb():
    """A mother-of-pearl hair comb: fine teeth, an arched spine set with pearls and a little spiral-shell crest."""
    W = .2
    spine = [(-W/2 + W*i/20, .03 + .03*math.sin(math.pi*i/20)) for i in range(21)] + [(W/2 - W*i/20, .0) for i in range(21)]
    P = [slab(spine, .012, 'Relic_Nacre', c=.004, poke=1)]
    for i in range(15):
        x = -W/2 + .012 + (W-.024)*i/14
        P.append(cb((.0055, .008, .08), 'Relic_Nacre', (x, 0, -.038), c=.0022))
        P[-1].data.transform(Matrix.Translation((0, 0, 0)))
    for i in range(9):
        x = -.08+.02*i; z = .03 + .03*math.sin(math.pi*(x+W/2)/W)*.95 - .004
        P.append(ball(.0085 if i % 2 == 0 else .0065, 'Heart_Pearl', (x, -.004, z), u=8, v=5))
    P += [pipe([(-W/2+.006, -.007, .006), (W/2-.006, -.007, .006)], .0022, 'Relic_GoldTrim', 4, sm=0)]
    # spiral shell crest
    pts = [(.012*math.cos(t)*(1-t/14), -.008, .072 + .012*math.sin(t)*(1-t/14)) for t in [k*.45 for k in range(24)]]
    P += [pipe(pts, .005, 'Relic_ScalePink', 6, radii=[.007*(1-k/30) for k in range(24)], sm=0), ball(.011, 'Relic_ScalePink', (0, -.004, .07), (1, .6, 1), u=10, v=6)]
    return P

@relic('lullaby_stone', view=(24, 22))
def lullaby_stone():
    """A smooth heart-pink river stone carved with a glowing sleeping moon, little stars and a curl of song."""
    st = ball(.1, 'Relic_LullabyStone', (0, 0, 0), (1, .55, .78), u=24, v=14)
    paint(st, 'Relic_LullabyStoneTop', lambda c, n: c.z > .045)
    P = [st]
    moon = [(.032*math.cos(math.radians(a))-.02, -.054, .032*math.sin(math.radians(a))+.008) for a in range(60, 301, 20)]
    moon2 = [(.024*math.cos(math.radians(a))-.008, -.054, .024*math.sin(math.radians(a))+.008) for a in range(290, 69, -20)]
    P.append(pipe(onto([Vector(p) for p in moon + moon2], st, .0, (0, 0)) if False else moon + moon2, .004, 'Relic_LullabyGlow', 5, sm=0, closed=True))
    for v in P[-1].data.vertices: v.co.y = -.055*math.sqrt(max(0, 1-(v.co.x/.1)**2-(v.co.z/.078)**2)) - .001 + (v.co.y+.054)
    P[-1].data.update()
    for x, z, r in ((.03, .035, .008), (.052, .0, .006), (.024, -.03, .007)):
        y = -.055*math.sqrt(max(0, 1-(x/.1)**2-(z/.078)**2))
        P.append(xform(slab(star(r*.45, r, 4), .004, 'Relic_LullabyGlow', c=.001), (x, y, z), (0, 0, math.degrees(math.atan2(x, .055)))))
    curl = [(-.06+.012*i, 0, -.04+.01*math.sin(i)) for i in range(7)]
    curl = [(x, -.055*math.sqrt(max(0, 1-(x/.1)**2-(z/.078)**2)) - .001, z) for x, _, z in curl]
    P.append(pipe(curl, .0028, 'Relic_LullabyGlow', 5, sm=3))
    P += [ball(.006, 'Relic_LullabyGlow', (curl[-1][0], curl[-1][1], curl[-1][2]), (1, .6, 1), u=8, v=5)]
    return P

@relic('shell_scale', view=(20, 22))
def shell_scale():
    """A fan of Grandmother Burrow's shell: a ribbed, iridescent scallop-plate in pink and teal with a pearly hinge."""
    NT, NR, R0 = 44, 7, .11
    V, F = [], []
    def rad(th): return R0*(1 + .025*math.cos(th*22))
    for side in (0, 1):
        for j in range(NR+1):
            r = j/NR
            for i in range(NT+1):
                th = math.radians(8 + 164*i/NT); R = rad(th)*max(r, .02)
                y = (-.03*r*(1.25-r)*3.0 - .005*math.cos(th*11)**2*r) if side == 0 else .004
                V.append((R*math.cos(th), y, R*math.sin(th)*.92))
    W = NT+1; off = (NR+1)*W
    for j in range(NR):
        for i in range(NT):
            a_, b_, c_, d_ = j*W+i, j*W+i+1, (j+1)*W+i+1, (j+1)*W+i
            F.append((a_, d_, c_, b_)); F.append((off+a_, off+b_, off+c_, off+d_))
    for i in range(NT): F.append((NR*W+i, NR*W+i+1, off+NR*W+i+1, off+NR*W+i))   # rim
    for j in range(NR): F.append((j*W, off+j*W, off+(j+1)*W, (j+1)*W)); F.append((j*W+NT, (j+1)*W+NT, off+(j+1)*W+NT, off+j*W+NT))
    sh = raw(V, F, 'Relic_ScalePink', 60); bmx = bmesh.new(); bmx.from_mesh(sh.data); bmesh.ops.remove_doubles(bmx, verts=bmx.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces); bmx.to_mesh(sh.data); bmx.free()
    paint(sh, 'Relic_ScaleTeal', lambda c, n: c.y < -.002 and int((math.degrees(math.atan2(c.z, c.x))-8)/164*11) % 2 == 1 and math.hypot(c.x, c.z) > .02)
    P = [sh]
    for s_ in (-1, 1): P.append(slab([(0, 0), (s_*.042, 0), (s_*.038, .02), (0, .026)], .01, 'Relic_ScaleTeal', (0, -.002, -.012), c=.003))
    P += [ball(.013, 'Heart_Pearl', (0, -.01, -.004), u=12, v=7)]
    return P

if main_for(__file__): run('heart')
