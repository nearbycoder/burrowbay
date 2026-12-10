"""Beach dressing for Burrowbay. Run: blender -b --factory-startup -P art/blender/env_beach.py [-- name ...]"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from town_kit import *
from env_landmarks import bench_geo

def two_sided(V, F, m, gap=.012, ang=60):
    """Thin leaf: top surface plus an offset bottom with reversed winding (so it never vanishes from behind)."""
    a = raw(V, F, m, ang); me = a.data; me.update(); off = [Vector((0, 0, 0)) for _ in V]
    for v in me.vertices: off[v.index] = v.normal*gap
    b = raw([Vector(v)-off[i] for i, v in enumerate(V)], [tuple(reversed(f)) for f in F], m, ang)
    return [a, b]

# ------------------------------------------------------------------------------------------------ palms
def frond(base, yaw, el, L, Wd, m, K=12, droop=1.6):
    spine = []; p = Vector(base)
    for k in range(K+1):
        t = k/K; ang = el-droop*t**1.5; d = Vector((math.cos(yaw)*math.cos(ang), math.sin(yaw)*math.cos(ang), math.sin(ang)))
        if k: p = p+d*L/K
        spine.append(p.copy())
    side = Vector((-math.sin(yaw), math.cos(yaw), 0)); V = []; F = []
    for k, sp in enumerate(spine):
        t = k/K; w = Wd*math.sin(math.pi*min(1, .08+t*.95))**.8*(1 if k % 2 == 0 else .62); fw = (spine[min(K, k+1)]-spine[max(0, k-1)]).normalized()
        V += [sp+Vector((0, 0, .035*(1-t))), sp+side*w+fw*w*.35-Vector((0, 0, w*.45)), sp-side*w+fw*w*.35-Vector((0, 0, w*.45))]
    for k in range(K):
        a, b = 3*k, 3*(k+1); F += [(a, b, b+1, a+1), (a, a+2, b+2, b)]
    P = two_sided(V, F, m)
    P.append(tube('sp', spine, .022, 'Town_FrondDeep', 4, radii=[.03*(1-.8*k/K) for k in range(K+1)]))
    return P

def palm(h, lean, seed, n_fronds=9, coconuts=4, bend=1.0):
    random.seed(seed); P = []
    # trunk: curved spine, ringed segments
    pts = []; segs = int(h/.32)
    for i in range(segs+1):
        t = i/segs; pts.append(Vector((lean*h*(t**1.6)*bend, lean*h*.25*t*t, h*t)))
    for i in range(segs):
        a, b = pts[i], pts[i+1]; t = i/segs; r0 = .2*(1-.35*t)+.03; r1 = r0*.86
        P.append(tube('seg', [a, a.lerp(b, .7), b+(b-a).normalized()*.02], r0, 'Town_Trunk' if i % 2 else 'Town_TrunkDark', 8, radii=[r1, r0*1.05, r1*.95]))
    top = pts[-1]
    P += [ball(.3, 'Town_TrunkDark', top+Vector((0, 0, .05)), (1, 1, .8), 12, 8)]
    for i in range(n_fronds):
        yaw = i*2*math.pi/n_fronds+R(-.2, .2); el = R(.25, .75) if i % 2 else R(-.05, .35)
        P += frond(top+Vector((0, 0, .1)), yaw, el, R(3.3, 4.0)*(h/7)**.7, R(.62, .75)*(h/7)**.7, random.choice(('Town_Frond', 'Town_FrondDeep', 'Town_FrondLight', 'Town_Frond')), droop=R(1.4, 2.0))
    for i in range(3):   # young upright fronds in the middle
        P += frond(top+Vector((0, 0, .15)), R(0, 6.28), R(1.0, 1.3), R(1.5, 1.9)*(h/7)**.7, .38*(h/7)**.7, 'Town_FrondLight', K=8, droop=.7)
    for i in range(coconuts):
        a = i*2*math.pi/coconuts+R(0, .5); P.append(ball(.16, 'Town_Coconut', top+Vector((math.cos(a)*.24, math.sin(a)*.24, -.2-R(0, .1))), (1, 1, 1.1), 8, 6))
    P.append(rock(.5, 'Sand', seed=seed, sq=.25, sub=1, rough=.1, loc=(0, 0, -.05)))
    return P

def palm_a(): return {'Palm': palm(7.0, .22, 1, 9, 4)}
def palm_b(): return {'Palm': palm(8.5, .38, 2, 10, 3)}
def palm_c(): return {'Palm': palm(5.2, .12, 3, 8, 5, bend=.6)}

# ------------------------------------------------------------------------------------------------ umbrellas, chair, towel
def umbrella(cols, tilt=0, R_=1.3, h=2.3, n=8):
    P = [pole((0, 0, -.3), (0, 0, h), .03, 'Town_White', 8), cyl('cl', .05, .12, 'Town_Iron', (0, 0, h*.55), n=8, bv=0)]
    prof = [(.0, h+.26), (.12, h+.24), (R_*.55, h+.02), (R_, h-.25), (R_, h-.29), (R_*.55, h-.03), (.1, h+.18), (0, h+.2)]
    c = lathe('can', prof, cols[0], n=n*4, angle=40); paint_by(c, cols[1], lambda q: int((math.degrees(math.atan2(q.y, q.x))+360) % 360/(360/n)) % 2 == 1)
    P.append(c)
    for i in range(n):
        a = (i+.5)*2*math.pi/n; x, y = math.cos(a)*R_*.97, math.sin(a)*R_*.97
        P.append(place(slab([(-.22*R_/1.3, 0), (.22*R_/1.3, 0)] + [(.22*R_/1.3*math.cos(math.pi*k/6), -.12-.1*math.sin(math.pi*k/6)) for k in range(7)], .02, cols[i % 2], c=.004), (x, y, h-.26), (0, 0, math.degrees(a)+90)))
    for i in range(n): a = i*2*math.pi/n; P.append(pole((0, 0, h*.55), (math.cos(a)*R_*.55, math.sin(a)*R_*.55, h-.04), .008, 'Steel', 4))
    P += [ball(.06, 'Town_White', (0, 0, h+.27), u=8, v=6)]
    return turn(P, rot=(tilt, 0, 0))
def umbrella_a(): return {'Umbrella': umbrella(('Town_Red', 'Town_White'), 0)}
def umbrella_b(): return {'Umbrella': umbrella(('Town_SkyDeep', 'Town_Lemon'), 10, 1.45, 2.4, 10)}

def beach_chair():
    P = []; w = .62
    for s in (-1, 1):
        P += [beam((s*w/2, .55, .0), (s*w/2, -.45, .9), .05, .035, 'Town_Timber'), beam((s*w/2, -.6, 0), (s*w/2, .35, .42), .05, .035, 'Town_Timber'), beam((s*(w/2+.04), .5, .02), (s*(w/2+.04), .05, .3), .045, .03, 'Town_Timber')]
        P.append(beam((s*(w/2+.04), -.1, .45), (s*(w/2+.04), .3, .45), .04, .04, 'Town_Timber'))
    P += [pole((-w/2, -.43, .88), (w/2, -.43, .88), .02, 'Town_Timber', 6), pole((-w/2, .3, .38), (w/2, .3, .38), .02, 'Town_Timber', 6), pole((-w/2, .5, .05), (w/2, .5, .05), .02, 'Town_Timber', 6)]
    # sagging striped canvas between the top bar and the seat bar
    V = []; F = []; nu, nv = 6, 10
    for j in range(nv+1):
        t = j/nv; p = Vector((0, -.43, .88)).lerp(Vector((0, .3, .38)), t); p.z -= .12*math.sin(math.pi*t); p.y += .05*math.sin(math.pi*t)
        for i in range(nu+1): V.append((-w/2+.03+(w-.06)*i/nu, p.y, p.z))
    for j in range(nv):
        for i in range(nu): a = j*(nu+1)+i; F.append((a, a+1, a+nu+2, a+nu+1))
    cv = two_sided(V, F, 'Town_Berry', .01)
    for o in cv: paint_by(o, 'Town_White', lambda c: int((c.x+w/2)/(w/6)) % 2 == 1)
    P += cv
    return {'Chair': P}

def beach_towel():
    V = []; F = []; nx, ny = 6, 12; w, l = .9, 1.8
    for j in range(ny+1):
        for i in range(nx+1): x = -w/2+w*i/nx; y = -l/2+l*j/ny; V.append((x, y, .012+.01*math.sin(x*9+y*4)+(.04*max(0, (y-l/2+.25)/.25) if j > ny-2 else 0)))
    for j in range(ny):
        for i in range(nx): a = j*(nx+1)+i; F.append((a, a+1, a+nx+2, a+nx+1))
    o = raw(V, F, 'Town_Towel', 60); paint_by(o, 'Town_White', lambda c: int((c.y+.9)/.15) % 3 == 1); paint_by(o, 'Town_Sky', lambda c: int((c.y+.9)/.15) % 3 == 2)
    rl = cyl('roll', .07, w, 'Town_Towel', (0, l/2+.02, .07), (0, 90, 0), .01, 1, 12)
    P = [o, rl, place(slab([(-.04, 0), (.04, 0), (.03, .07), (-.03, .07)], .01, 'Town_Lemon', c=.002), (.25, -.3, .03), (-90, 0, 30))]
    P += [lathe('sun', [(0, 0), (.04, 0), (.045, .14), (.02, .17), (0, .18)], 'Town_Sunset', (.32, -.55, .06), (90, 0, 20), 10)]
    return {'Towel': P}

# ------------------------------------------------------------------------------------------------ rocks, grass, driftwood
def rock_a(): return {'Rock': [rock(1.0, 'Town_Rock', seed=101, sq=.65, sub=3)]}
def rock_b(): return {'Rock': [rock(1.6, 'Town_RockDark', seed=102, sq=.5, sub=3, rough=.26), rock(.7, 'Town_Rock', seed=103, sq=.6, loc=(1.5, -.6, 0))]}
def rock_c(): return {'Rock': [rock(.6, 'Town_Stone', seed=104, sq=.8, sub=2), rock(.4, 'Town_Rock', seed=105, sq=.7, sub=2, loc=(.6, .3, 0)), rock(.3, 'Town_RockDark', seed=106, sq=.6, sub=1, loc=(-.45, -.35, 0))]}
def rock_d(): return {'Rock': [rock(2.4, 'Town_Rock', seed=107, sq=.42, sub=3, rough=.22)] + [ball(.07, 'Town_White', (R(-1.5, 1.5), R(-1.5, 1.5), .0), (1, 1, .6), 6, 4) for _ in range(0)]}
def rock_e():
    P = [rock(1.1, 'Town_RockDark', seed=108, sq=1.25, sub=3, rough=.2, scale=(1, .8, 1)), rock(.75, 'Town_Rock', seed=109, sq=.9, loc=(.9, .4, 0))]
    P += [shell(.06, random.choice(SHELLS), (R(-1.2, 1.4), R(-1.0, 1.0), .0), (0, 0, R(0, 360)), 0) for _ in range(6)]
    for o in P[2:]:
        if abs(o.location.x) < 1: pass
    return {'Rock': P}

def grass_clump(n, h, r, seed, cols=('Town_Grass', 'Town_GrassDry', 'Town_Grass')):
    random.seed(seed); P = [rock(r*.8, 'Sand', seed=seed, sq=.3, sub=1, rough=.1)]
    for i in range(n):
        a = R(0, 6.28); d = R(0, r*.7); base = Vector((math.cos(a)*d, math.sin(a)*d, .05)); out = Vector((math.cos(a), math.sin(a), 0)); hh = h*R(.6, 1.1); lean = R(.15, .5)+d/r*.4; w = R(.025, .04)
        V = []; F = []; K = 5
        for k in range(K+1):
            t = k/K; p = base+out*(lean*hh*t*t)+Vector((0, 0, hh*t)); side = Vector((-out.y, out.x, 0))*w*(1-t*.95); V += [p-side, p+side]
        F = [(2*k, 2*k+1, 2*k+3, 2*k+2) for k in range(K)]
        P += two_sided(V, F, random.choice(cols), .004)
    return P
def dune_grass_a(): return {'Grass': grass_clump(46, .8, .5, 11)}
def dune_grass_b(): return {'Grass': grass_clump(70, 1.1, .8, 12, ('Town_GrassDry', 'Town_Grass', 'Town_GrassDry'))}

def drift(L, r, seed, branches=2):
    random.seed(seed); pts = []; rad = []
    for i in range(9):
        t = i/8; pts.append((L*(t-.5), .18*math.sin(t*3+seed), r*.3+.05*math.sin(t*5)*0)); rad.append(r*(1.0-.55*t)*(1+.15*math.sin(t*11+seed)))
    P = [tube('dw', pts, r, 'Town_DriftLog', 10, radii=rad, smooth_pts=3)]
    P.append(ball(r*1.25, 'Town_DriftLog', (-L/2, pts[0][1], r*.3), (1, 1.1, .9), 10, 7))
    for b in range(branches):
        t = R(.25, .7); x = L*(t-.5); P.append(tube('br', [(x, 0, r*.3), (x+R(.1, .3), R(-.5, .5), r*.4+R(.1, .3)), (x+R(.3, .6), R(-.7, .7), r*.4+R(.15, .4))], r*.35, 'Town_DriftLog', 7, radii=[r*.35, r*.25, r*.1], smooth_pts=3))
    return P
def driftwood_a(): return {'Wood': drift(2.6, .16, 21)}
def driftwood_b(): return {'Wood': drift(1.6, .11, 22, 1) + turn(drift(1.1, .08, 23, 1), (.2, .45, .05), (0, 0, 35))}

# ------------------------------------------------------------------------------------------------ props
def crate_m():
    s = .8; P = [cb((s, s, s), 'Town_PlankWarm', (0, 0, s/2), c=.02)]
    for sx, sy, rz in SIDES.values():
        Q = [cb((s+.02, .04, .1), 'Town_Timber', (0, 0, z), c=.012, hide='+y') for z in (.07, s-.07)] + [cb((.1, .04, s-.2), 'Town_Timber', (x, 0, s/2), c=.012, hide='+y') for x in (-s/2+.06, s/2-.06)]
        if rz != 0: Q.append(beam((-s/2+.1, -.02, .12), (s/2-.1, -.02, s-.12), .09, .03, 'Town_Timber', up=(0, -1, 0)))
        turn(Q, (0, -s/2-.0, 0)); P += turn(Q, rot=(0, 0, rz))
    for i in range(4): P.append(cb((s-.04, .005, .004), 'Town_TimberDark', (0, -s/2-.022, .2+i*.16), c=0, cell=0))
    P += [cb((s+.02, s+.02, .04), 'Town_Timber', (0, 0, s+.0), c=.01)]
    for z in (.1, .7): P += [cb((.14, .02, .05), 'Town_Iron', (x, -s/2-.045, z), c=.004) for x in (-.3, .3)]
    P += turn([text('BURROWBAY', .062, .008, 'Town_Navy', bv=.002), plate(rr(.6, .3, .03), .01, 'Town_Cream', (0, .008, -.03), c=.002), plate([(0, .05), (.045, -.03), (-.045, -.03)], .01, 'Town_Red', (0, 0, -.1), c=.002)], (0, -s/2-.035, .45))
    return {'Crate': P}

def barrel_m():
    P = barrel(.34, .95, 'Town_Timber', 'Town_Iron') + [cyl('lid', .3, .02, 'Town_TimberDark', (0, 0, .955), n=16, bv=0)]
    P += [place(plate(rr(.26, .14, .03), .01, 'Town_Cream', c=.002), (0, -.355, .55), (0, 0, 0)), text('FISH', .06, .006, 'Town_Red', (0, -.367, .55), bv=.0015)]
    return {'Barrel': P}

def lantern_post():
    S = {}; P = []; H = 3.2
    P += [cb((.2, .2, H), 'Town_Timber', (0, 0, H/2), c=.03), cb((.32, .32, .25), 'Town_TimberDark', (0, 0, .125), c=.03), cb((1.3, .14, .14), 'Town_Timber', (0, 0, H-.35), c=.025)]
    for s in (-1, 1): P.append(beam((0, 0, H-1.0), (s*.5, 0, H-.38), .08, .08, 'Town_TimberDark'))
    P += [pyr for pyr in [cb((.3, .3, .06), 'Town_Iron', (0, 0, H+.03), c=.01)]] + turn(lantern(k=1.6), (0, 0, H+.06))
    for s in (-1, 1): P += [lathe_ring('hk', .05, .012, 'Town_Iron', (s*.62, 0, H-.45), (90, 0, 0), 10, 4, (1, 1, 1))]
    # two short swags of string lights hanging off the arm (they end at the hooks; longer runs can use the hook points)
    G = []
    for s in (-1, 1):
        G += bulbs((s*.62, 0, H-.5), (s*2.6, 0, H-.7), .35, 5)
    S['Post'] = P; S['Bulbs'] = G
    return S

def bench(): return {'Bench': bench_geo((0, 0, 0), 0, 1.8, 'Town_PlankWarm', 'Town_SkyDeep')}

def buoy():
    P = [lathe('by', [(0, -.6), (.22, -.55), (.42, -.25), (.48, .05), (.44, .3), (.3, .42), (0, .44)], 'Town_Red', n=20, angle=45)]
    paint_by(P[0], 'Town_White', lambda c: .0 < c.z < .25)
    P += [lathe_ring('br', .47, .04, 'Town_Iron', (0, 0, .05), (0, 0, 0), 20, 5, (1, 1, 1))]
    for i in range(4): a = i*math.pi/2+math.pi/4; P.append(pole((math.cos(a)*.25, math.sin(a)*.25, .4), (math.cos(a)*.1, math.sin(a)*.1, 1.5), .025, 'Town_Iron', 6))
    P += [lathe_ring('cr', .2, .025, 'Town_Iron', (0, 0, 1.0), (0, 0, 0), 12, 4, (1, 1, 1)), cyl('lt', .12, .2, 'Town_EmberHot', (0, 0, 1.62), n=10, bv=0), lathe('cap', [(0, 1.82), (.16, 1.72), (.14, 1.7), (0, 1.75)], 'Town_Iron', n=10)]
    P += [lathe_ring('ey', .06, .02, 'Town_Iron', (0, 0, -.65), (90, 0, 0), 8, 4, (1, 1, 1)), lathe('mk', [(0, 0), (.0, 0)], 'Town_Iron', n=4)] if False else [lathe_ring('ey', .06, .02, 'Town_Iron', (0, 0, -.65), (90, 0, 0), 8, 4, (1, 1, 1))]
    return {'Buoy': P}

def lifeguard_tower():
    P = []; Hf = 2.2; w = 2.4; d = 2.2
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(beam((sx*(w/2+.15), sy*(d/2+.15), 0), (sx*(w/2-.1), sy*(d/2-.1), Hf), .16, .16, 'Town_White'))
    for sx in (-1, 1): P += [beam((sx*(w/2+.1), -d/2, .4), (sx*(w/2), d/2, Hf-.2), .08, .1, 'Town_White'), beam((sx*(w/2+.1), d/2, .4), (sx*(w/2), -d/2, Hf-.2), .08, .1, 'Town_White')]
    P += [cb((w+.4, d+.8, .14), 'Town_Timber', (0, -.2, Hf), c=.02)] + deck(w+.4, d+.8, Hf+.08, PLANKS, board=.22, loc=(0, -.2, 0))
    # hut
    hw, hd, hh = w-.2, d-.4, 1.9
    P += turn(shack(hw, hd, hh, 'Town_Red', 'Town_White', 'Town_Cream', {'front': [(0, .9, 1.6, .8)], 'left': [(0, .9, 1.0, .7)], 'right': [(0, .9, 1.0, .7)]}, Hf+.08, board=.24, alt='Town_White'), (0, .2, 0))
    P += roof(hw, hd, .6, 'Town_Lemon', over=.35, rows=4, alt='Town_SunsetDeep', loc=(0, .2, Hf+.08+hh), axis='x')
    # railing round the front porch
    for x in (-w/2-.1, w/2+.1): P += [cb((.08, .08, .9), 'Town_White', (x, y, Hf+.53), c=.015) for y in (-1.5, -.5)] + [cb((.08, 1.1, .08), 'Town_White', (x, -1.0, Hf+.95), c=.015)]
    P += [cb((w+.28, .08, .08), 'Town_White', (0, -1.5, Hf+.95), c=.015), cb((w+.28, .06, .06), 'Town_White', (0, -1.5, Hf+.5), c=.015)]
    # ramp to the sand
    P += [beam((.0, -1.55, Hf+.05), (0, -5.0, 0.05), .9, .08, 'Town_PlankWarm', up=(0, 0, 1))]
    for i in range(10): t = (i+.5)/10; P.append(cb((.9, .05, .04), 'Town_Timber', (0, -1.55-3.45*t, Hf+.1-(Hf+.0)*t), c=.01))
    for s in (-1, 1): P.append(tube('hr', [(s*.5, -1.55, Hf+.95), (s*.5, -5.0, .95)], .03, 'Town_White', 6))
    for s in (-1, 1): P += [pole((s*.5, -5.0, 0), (s*.5, -5.0, .95), .035, 'Town_White', 6), pole((s*.5, -3.3, 0), (s*.5, -3.3, Hf/2+.95), .035, 'Town_White', 6)]
    # sign, flag, life ring, binoculars
    t = text('LIFEGUARD', .26, .05, 'Town_White', (0, -.0, 0), bv=.007)
    P += turn([t, plate(rr(width(t)+.3, .45, .08), .05, 'Town_Red', (0, .05, 0), c=.01)], (0, -hd/2+.2-.06, Hf+.08+hh+.18)) if False else turn([t] + [plate(rr(width(t)+.3, .45, .08), .05, 'Town_Red', (0, .05, 0), c=.01)], (0, -d/2-.3, Hf+.42))
    P += [pole((w/2-.1, d/2, Hf), (w/2-.1, d/2, Hf+4.0), .04, 'Town_White', 8), place(slab([(0, 0), (1.0, 0), (1.0, .65), (0, .65)], .02, 'Town_Red', c=.005), (w/2-.08, d/2, Hf+3.3)), place(slab([(0, 0), (1.0, .65), (.0, .65)], .021, 'Town_Lemon', c=.005), (w/2-.08, d/2, Hf+3.3))]
    P += life_ring(.3, (-w/2-.2, -1.0, Hf+.95), (90, 0, 90))
    P += [cyl('bn', .05, .16, 'Town_Iron', (x, -1.6, Hf+1.02), (90, 0, 0), .01, 1, 8) for x in (-.07, .07)]
    return {'Tower': P}

def sandcastle():
    P = [lathe('mound', [(0, .02), (.9, .02), (1.05, 0), (1.25, -.01)], 'Sand_Wet', n=24)]
    P += [lathe('moat', [(1.05, .0), (1.2, -.04), (1.35, .0)], 'Water_Sea', n=24)]
    P += [cb((1.1, 1.1, .35), 'Sand', (0, 0, .175), c=.06, seg=2), cb((.6, .6, .3), 'Sand', (0, 0, .5), c=.05, seg=2)]
    for sx in (-1, 1):
        for sy in (-1, 1): P += [lathe('tw', [(0, 0), (.17, 0), (.15, .45), (.19, .5), (.19, .56), (0, .56)], 'Sand', (sx*.52, sy*.52, 0), n=12, angle=35)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i in range(4): a = i*math.pi/2; P.append(cb((.07, .07, .07), 'Sand', (sx*.52+math.cos(a)*.15, sy*.52+math.sin(a)*.15, .59), (0, 0, math.degrees(a)), .015))
    P += [lathe('keep', [(0, .65), (.18, .65), (.15, 1.05), (.19, 1.1), (.0, 1.3)], 'Sand', n=12, angle=35)]
    for i in range(5): P.append(cb((.08, .08, .07), 'Sand', (-.24+.12*i, -.3, .68), c=.015))
    P += [cb((.22, .05, .25), 'Sand_Wet', (0, -.56, .12), c=.02), pole((0, 0, 1.25), (0, 0, 1.6), .008, 'Town_White', 4), place(slab([(0, 0), (.22, .05), (0, .12)], .006, 'Town_Red', c=.002), (.005, 0, 1.47))]
    for i in range(6): P.append(shell(.04, random.choice(SHELLS), (math.cos(i)*.45, -.56+.0*i, .2+.05*i) if False else (-.4+.16*i, -.56, .3), (90, 0, 0), 0))
    return {'Castle': P}

def beach_ball():
    o = sphere('ball', .2, 'Town_White', (0, 0, .2), u=24, v=16)
    cols = ('Town_Red', 'Town_Lemon', 'Town_SkyDeep', 'Town_Green', 'Town_SunsetDeep', 'Town_Berry')
    for i, c in enumerate(cols): paint_by(o, c, lambda q, i=i: abs(q.z-.2) < .17 and int(((math.degrees(math.atan2(q.y, q.x))+360) % 360)//60) == i)
    return {'Ball': [o]}

def bucket_spade():
    P = [lathe('bk', [(0, .0), (.1, 0), (.14, .22), (.15, .23), (.145, .24), (.125, .02), (0, .02)], 'Town_Red', n=16, angle=40), lathe_ring('rim', .146, .012, 'Town_Red', (0, 0, .235), (0, 0, 0), 16, 4, (1, 1, 1))]
    P += [tube('hd', [(-.145, 0, .2)] + [(-.15*math.cos(math.pi*k/8), 0, .24+.11*math.sin(math.pi*k/8)) for k in range(1, 8)] + [(.145, 0, .2)], .006, 'Town_Lemon', 5)]
    P += [cyl('sd', .13, .03, 'Sand', (0, 0, .2), n=14, bv=0)]
    sp = [pole((0, 0, 0), (0, 0, .32), .012, 'Town_SkyDeep', 6), cb((.08, .03, .03), 'Town_SkyDeep', (0, 0, .33), c=.008), place(slab([(-.06, 0), (.06, 0), (.065, -.12), (0, -.17), (-.065, -.12)], .015, 'Town_SkyDeep', c=.004), (0, 0, 0))]
    P += turn(sp, (.26, .05, .02), (0, 80, 20))
    return {'Bucket': P}

def trash_can():
    P = [cyl('bs', .3, .04, 'Town_Iron', (0, 0, .02), n=16, bv=.01)]
    for i in range(14): a = 2*math.pi*i/14; P.append(cb((.1, .03, .82), 'Town_Seafoam', (math.cos(a)*.3, math.sin(a)*.3, .45), (0, 0, math.degrees(a)+90), .01))
    P += [lathe_ring('b', .31, .02, 'Town_Iron', (0, 0, z), (0, 0, 0), 20, 4, (1, 1, 1)) for z in (.2, .75)]
    P += [lathe('lid', [(0, .98), (.33, .9), (.34, .87), (0, .87)], 'Town_SeafoamDeep', n=20), ball(.05, 'Town_Iron', (0, 0, 1.0), u=8, v=6)]
    P += [cyl('in', .27, .02, 'Town_Iron', (0, 0, .2), n=14, bv=0)]
    P += turn([text('TIDY!', .07, .01, 'Town_White', bv=.002), plate(rr(.26, .12, .03), .01, 'Town_Navy', (0, .01, 0), c=.002)], (0, -.33, .5))
    return {'Bin': P}

def flower_planter():
    P = [cb((1.2, .5, .45), 'Town_Sky', (0, 0, .225), c=.03), cb((1.26, .56, .06), 'Town_White', (0, 0, .45), c=.015), cb((1.1, .4, .03), 'Soil', (0, 0, .44), c=0)]
    for x in (-.5, .5): P += [cb((.08, .52, .44), 'Town_White', (x, 0, .22), c=.012)]
    for i in range(11):
        x = -.5+i*.1+R(-.02, .02); y = R(-.12, .12); h = R(.15, .35)
        P += [pole((x, y, .44), (x, y, .44+h), .008, 'Town_FrondDeep', 4), ball(.05, random.choice(('Town_Berry', 'Town_Lemon', 'Town_White', 'Town_SunsetDeep', 'Town_Lilac')), (x, y, .44+h), (1, 1, .8), 8, 6)]
        P.append(ball(.08, random.choice(('Town_Frond', 'Town_FrondDeep')), (x, y+R(-.05, .05), .5), (1.3, 1, .7), 8, 5))
    return {'Planter': P}

def bunting_m():
    return {'Bunting': bunting((-3, 0, 0), (3, 0, 0), .45, ('Town_Red', 'Town_Lemon', 'Town_SkyDeep', 'Town_White', 'Town_Berry', 'Town_Seafoam'), n=15, flag=.3)}

ITEMS = [('palm_a', palm_a, {'lookf': .55, 'view': (1, -1.4, .3)}), ('palm_b', palm_b, {'lookf': .55, 'view': (1, -1.4, .3)}), ('palm_c', palm_c, {'lookf': .55, 'view': (1, -1.4, .3)}), ('umbrella_a', umbrella_a, {'lens': 50}), ('umbrella_b', umbrella_b, {'lens': 50}),
         ('beach_chair', beach_chair, {'lens': 50}), ('beach_towel', beach_towel, {'lens': 50, 'view': (1, -1.2, 1.1)}), ('rock_a', rock_a, {}), ('rock_b', rock_b, {}), ('rock_c', rock_c, {}), ('rock_d', rock_d, {}), ('rock_e', rock_e, {}),
         ('dune_grass_a', dune_grass_a, {'lens': 50}), ('dune_grass_b', dune_grass_b, {'lens': 50}), ('driftwood_a', driftwood_a, {'lens': 50}), ('driftwood_b', driftwood_b, {'lens': 50}),
         ('crate', crate_m, {'lens': 50}), ('barrel', barrel_m, {'lens': 50}), ('lantern_post', lantern_post, {}), ('bench', bench, {'lens': 50}), ('buoy', buoy, {'lens': 50, 'gz': 0, 'gmat': 'Water_Sea'}),
         ('lifeguard_tower', lifeguard_tower, {}), ('sandcastle', sandcastle, {'lens': 50}), ('beach_ball', beach_ball, {'lens': 50}), ('bucket_spade', bucket_spade, {'lens': 50}),
         ('trash_can', trash_can, {'lens': 50}), ('flower_planter', flower_planter, {'lens': 50}), ('bunting', bunting_m, {'lens': 45, 'view': (.3, -1.5, .3), 'gz': -2.2})]

if __name__ == '__main__':
    for n, f, kw in ITEMS: make(n, 'Env', f, **kw)
