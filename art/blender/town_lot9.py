"""Lot 9 (Nana's claim) and the Lift headframe. Run: blender -b --factory-startup -P art/blender/town_lot9.py [-- name ...]"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from town_kit import *

def driftwood_post(h, r=.11, m='Town_Driftwood', seed=0, bend=.06):
    random.seed(seed); n = 9; prof = []
    for k in range(n+1):
        t = k/n; prof.append((r*(1.05-.2*t+R(-.08, .08)), h*t))
    prof[-1] = (r*.55, h); prof.append((r*.25, h+.03)); prof.append((0, h+.035))
    o = lathe('dp', [(0, 0)]+prof, m, n=9, angle=50)
    for v in o.data.vertices:
        a = math.atan2(v.co.y, v.co.x); t = v.co.z/h; k = 1+.12*math.sin(a*3+seed)+.08*math.sin(a*5+t*7)
        k = k*(1.0 if v.co.z < h*.97 else 1); v.co.x *= k; v.co.y *= k; v.co.x += bend*math.sin(t*2.2+seed)*t; v.co.y += bend*.5*math.cos(t*1.7+seed)*t
    paint_by(o, 'Town_DriftDark', lambda c: c.z > h*.97)
    return o

def fence_post():
    P = [driftwood_post(1.1, seed=3)]
    # rope eye: two lashing turns with a loop for the rope at 0.95 m, plus a knot tail
    P += [lathe_ring('ln', .1, .022, 'Town_Rope', (0, 0, .93+dz), (R(-4, 4), R(-4, 4), 0), 14, 6, (1.05, 1.0, 1)) for dz in (-.035, .0, .035)]
    P += [lathe_ring('eye', .07, .02, 'Town_Rope', (0, -.16, .93), (90, 0, 0), 12, 6, (1, 1, 1))]
    P += [rope([(.06, -.08, .9), (.09, -.12, .8), (.07, -.11, .7)], .018, n=6, sm=2)]
    return {'Post': P}

def rope_span():
    pts = sag((-2, 0, .93), (2, 0, .93), .28, 16)
    P = [rope([Vector(p) for p in pts], .028, n=8, sm=0)]
    # twisted look: a thin helical strand around it
    hel = []
    for i in range(161):
        t = i/160; p = Vector((-2+4*t, 0, .93-.28*math.sin(math.pi*t))); a = t*4*2*math.pi*5
        hel.append(p+Vector((0, math.cos(a)*.022, math.sin(a)*.022)))
    P.append(tube('hx', hel, .01, 'Town_RopeDark', 4))
    # two little shell charms hung on it
    for x in (-.7, .9):
        t = (x+2)/4; z = .93-.28*math.sin(math.pi*t)
        P += [pole((x, 0, z-.02), (x, 0, z-.16), .004, 'Town_Rope', 4), shell(.05, 'Shell_Pink' if x < 0 else 'Town_Lilac', (x, 0, z-.2), (90, 0, 0))]
    return {'Rope': P}

def lot9_sign():
    P = [driftwood_post(2.0, .085, seed=5, bend=.03), driftwood_post(1.85, .08, seed=8, bend=.03)]
    xform(P[0], (-.85, 0, 0)); xform(P[1], (.85, .02, 0))
    brd = [plate(rr(2.0, .8, .08), .08, 'Town_PlankWarm', (0, -.08, 0), c=.02, back=True)]
    for z in (-.2, .2): brd.append(cb((2.0, .015, .015), 'Town_Timber', (0, -.165, z), c=0, cell=0))
    brd += [text('LOT 9', .5, .05, 'Town_SkyDeep', (0, -.16, .02), bv=.008), plate([(-.09, .0), (.09, 0), (0, -.12)], .01, 'Town_Berry', (.82, -.165, .22), c=.002)]
    for x in (-.85, .85): brd += [stud(.03, 'Town_Iron', (x, -.165, z)) for z in (-.25, .25)]
    P += turn(brd, (0, 0, 1.4), (0, 0, 0))
    sub = [plate(rr(1.35, .28, .05), .05, 'Town_Seafoam', (0, -.08, 0), c=.012, back=True), text("NANA'S CLAIM", .14, .02, 'Town_White', (0, -.125, 0), bv=.004)]
    P += turn(sub, (-.1, 0, .82), (0, -4, 0)) + [rope([(-.6, -.1, .97), (-.6, -.12, 1.02), (-.62, -.1, 1.1)], .012, n=5, sm=0)]
    # a spade stuck in the sand beside it, a pail
    P += [pole((1.25, -.3, -.15), (1.32, -.25, .9), .02, 'Town_Timber', 6), cb((.12, .05, .04), 'Town_Timber', (1.33, -.25, .93), (0, -4, 0), .01), place(slab([(-.12, -.0), (.12, 0), (.12, -.2), (0, -.3), (-.12, -.2)], .02, 'Town_Zinc', c=.005), (1.24, -.3, .1), (0, -4, 20))]
    P += [lathe('pail', [(0, 0), (.12, 0), (.16, .22), (.15, .22), (.11, .01), (0, .01)], 'Town_Red', (-1.2, -.35, 0), n=14, angle=45), tube('ph', [(-1.36, -.35, .2), (-1.2, -.35, .34), (-1.04, -.35, .2)], .006, 'Town_Iron', 4, smooth_pts=3)]
    return {'Sign': P}

def lot9_shed():
    W, D, H, Z = 2.6, 2.1, 2.2, .18; S = {}; B = []
    B += [cb((W+.5, D+.4, Z), 'Town_TimberDark', (0, 0, Z/2), c=.03)]
    B += deck(W+.4, D+.3, Z+.01, ('Town_PlankGrey', 'Town_Driftwood'), board=.26)
    hs = {'front': [(.35, 0, .9, 1.9)], 'right': [(0, 1.0, .6, .55)]}
    body = shack(W, D, H, 'Town_Lilac', 'Town_Driftwood', 'Town_PlankGrey', hs, Z, alt='Town_Seafoam', board=.22)
    # weather it: swap a few boards to bare wood
    for o in body:
        if o.data.materials and o.data.materials[0].name in ('Town_Lilac', 'Town_Seafoam') and random.random() < .18:
            o.data.materials[0] = mat(random.choice(('Town_Driftwood', 'Town_PlankGrey')))
    B += body
    # lean-to roof sloping to the back, tar-paper patches
    rise = .45; ang = math.degrees(math.atan2(rise, D))
    B += [cb((W+.5, math.hypot(D, rise)+.6, .1), 'Town_Timber', (0, 0, Z+H+rise/2+.06), (-ang, 0, 0), .03)]
    for i in range(5): B.append(cb((W+.55, .55, .05), ('Town_RoofTeal', 'Town_Teal')[i % 2], (0, -1.15+i*.5, 0), (0, 0, 0), .02))
    for o in B[-5:]: xform(o, (0, 0, Z+H+rise/2+.13+(-(o.data.vertices[0].co.y*0))), (-ang, 0, 0))
    for o in B[-5:]: pass
    B += [place(cb((.6, .5, .02), 'Town_Soot', c=.005), (.6, -.2, Z+H+rise/2+.16+.2*math.tan(math.radians(ang))), (-ang, 0, 8)), place(cb((.4, .35, .02), 'Town_Sky', c=.005), (-.7, .5, Z+H+rise/2+.16-.5*math.tan(math.radians(ang))), (-ang, 0, -12))]
    for sx in (-1, 1): B.append(place(plate([(-D/2, 0), (D/2, 0), (D/2, .02), (-D/2, rise+.02)], .06, 'Town_Driftwood', c=.015), (sx*W/2, 0, Z+H), (0, 0, 90*sx)))
    B += clap(W+.05, rise+.05, 'Town_Lilac', board=.25, loc=(0, -D/2, Z+H-.02), alt='Town_Seafoam')
    # plank door with a heart cut-out, Z-brace, hinges
    fy = -D/2; dw, dh = .9, 1.9
    door = [cb((dw/3-.01, .05, dh), random.choice(('Town_Lemon', 'Town_LemonPale')), (-dw/3+i*dw/3, 0, dh/2), c=.012) for i in range(3)]
    door += [cb((dw, .04, .12), 'Town_Timber', (0, -.04, z), c=.01) for z in (.3, dh-.3)] + [beam((-dw/2+.08, -.04, .34), (dw/2-.08, -.04, dh-.34), .1, .04, 'Town_Timber', up=(0, -1, 0))]
    door += [place(plate([(0, -.08), (.09, .02), (.05, .08), (0, .04), (-.05, .08), (-.09, .02)], .02, 'Town_Berry', c=.004), (0, -.05, dh-.18))]
    door += [cb((.3, .02, .05), 'Town_Iron', (-dw/2+.15, -.07, z), c=.005) for z in (.4, dh-.4)] + [ball(.035, 'Brass', (dw/2-.12, -.07, dh*.5), u=8, v=6)]
    B += frame(dw, dh, .1, .08, 'Town_Driftwood', (.35, fy, Z)) + turn(door, (.35, fy-.02, Z))
    B += window(.6, .55, 'Town_White', (W/2, 0, Z+1.0), (0, 0, 90), panes=(2, 2), box='Town_Sky')
    # painted name
    t = text('NANA OTTILIE', .17, .015, 'Town_White', (0, -.01, 0), bv=.003)
    B += turn([t, plate(rr(width(t)+.2, .3, .08), .02, 'Town_Berry', (0, .015, 0), c=.004)], (-.0, fy-.07, Z+H+.12), (0, 0, -2))
    B += turn([plate([(0, .1), (.1, .2), (.18, .1), (0, -.12), (-.18, .1), (-.1, .2)], .02, 'Town_Berry', c=.005)], (-.75, fy-.06, Z+1.3))
    # tools leaning against the wall, watering can, bucket, wind chime
    B += [pole((-1.0, fy-.45, Z), (-.95, fy-.08, Z+1.45), .022, 'Town_Timber', 6), place(slab([(-.12, 0), (.12, 0), (.12, -.22), (0, -.32), (-.12, -.22)], .02, 'Town_Zinc', c=.005), (-1.0, fy-.47, Z+.3), (14, 0, 0)),
          pole((-.6, fy-.4, Z), (-.62, fy-.08, Z+1.55), .02, 'Town_Timber', 6), cb((.45, .05, .04), 'Town_Iron', (-.62, fy-.07, Z+1.57), c=.005)] + [pole((-.8+i*.05, fy-.07, Z+1.57), (-.8+i*.05, fy-.12, Z+1.45), .006, 'Town_Iron', 4) for i in range(8)]
    B += [lathe('can', [(0, 0), (.14, 0), (.15, .28), (.12, .3), (0, .3)], 'Town_Seafoam', (1.05, fy-.35, Z), n=14), pole((1.17, fy-.35, Z+.08), (1.42, fy-.35, Z+.33), .02, 'Town_Seafoam', 6), lathe('rose', [(0, 0), (.05, .0), (.05, .02), (0, .02)], 'Town_Zinc', (1.43, fy-.35, Z+.34), (0, 50, 0), 10),
          tube('ch', [(.92, fy-.35, Z+.28), (1.05, fy-.35, Z+.45), (1.15, fy-.35, Z+.28)], .012, 'Town_Seafoam', 5, smooth_pts=3)]
    B += [lathe('sv', [(0, 0), (.28, 0), (.3, .1), (.28, .1), (0, .02)], 'Town_Timber', (-1.4, -.2, Z+.0), (75, 0, 90), 16)]
    ch = [cb((.36, .04, .04), 'Town_Driftwood', (0, 0, 0), c=.008)] + sum([[pole((x, 0, 0), (x, 0, -.25-.05*abs(x)*8), .003, 'Town_Rope', 3), shell(.04, random.choice(SHELLS), (x, 0, -.28-.05*abs(x)*8), (90, 0, 0), 1)] for x in (-.15, -.05, .05, .15)], [])
    B += turn(ch, (-.6, fy-.35, Z+H-.1))
    S['Body'] = B
    return S

# ------------------------------------------------------------------------------------------------ the Lift
def links(pts, m='Town_Iron', k=.045, r=.012):
    """A chain along a line: each link is turned a quarter from the last and hooked through it."""
    pts = [Vector(p) for p in pts]; seg = []; total = 0; out = []
    for a, b in zip(pts, pts[1:]): seg.append((total, a, b)); total += (b-a).length
    step = 2*(k*1.5-r); n = max(1, round(total/step))
    for i in range(n):
        s = (i+.5)*total/n; s0, a, b = [g for g in seg if g[0] <= s][-1]
        t = (b-a).normalized(); u = t.cross(Vector((0, 1, 0)))
        if u.length < 1e-3: u = t.cross(Vector((1, 0, 0)))
        u.normalize(); v = t.cross(u)
        if i % 2: u, v = v, -u
        o = lathe_ring('ch', k, r, m, (0, 0, 0), (0, 0, 0), 8, 4, (1.5*total/n/step, 1, 1))
        M = Matrix((t, u, v)).transposed().to_4x4(); M.translation = a+t*(s-s0); o.data.transform(M); o.data.update(); out.append(o)
    return out

def lift_tower():
    """Open at both ends: you walk in from the town on one side and out to the dig on the other, so the winch is up on the tower."""
    S = {}; B = []; T = 'Town_Timber'; TD = 'Town_TimberDark'; H = 11.0; half = 2.0; topw = 1.4; D = .3
    # ground collar around the 3x3 shaft opening
    for s in (-1, 1):
        B += [cb((4.4, .7, D-.02), TD, (0, s*1.85, D/2-.01), c=.04), cb((.7, 3.0, D-.02), TD, (s*1.85, 0, D/2-.01), c=.04)]
    for s in (-1, 1): B += deck(4.6, .65, D, PLANKS, board=.22, along='y', loc=(0, s*1.85, 0))
    for s in (-1, 1): B += deck(.65, 3.0, D, PLANKS, board=.22, along='x', loc=(s*1.85, 0, 0))
    # four raking legs
    legs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            p0 = Vector((sx*half, sy*half, D-.02)); p1 = Vector((sx*topw/2, sy*topw/2, H)); legs.append((p0, p1)); B.append(beam(p0, p1, .26, .26, T, c=.04))
            B += [cb((.5, .5, .25), 'Town_Stone', (sx*half, sy*half, D+.08), c=.05)]
    # girts all round and X-bracing between them, except across the two ways in
    lv = [2.6, 5.4, 8.2, H]
    def at(p0, p1, z): t = (z-p0.z)/(p1.z-p0.z); return p0.lerp(p1, t)
    sides = [((1, -1), (1, 1)), ((-1, -1), (-1, 1)), ((-1, 1), (1, 1)), ((-1, -1), (1, -1))]
    L = {(sx, sy): legs[(0 if sx < 0 else 2)+(0 if sy < 0 else 1)] for sx in (-1, 1) for sy in (-1, 1)}
    for ia, (a, b) in enumerate(sides):
        for i, z in enumerate(lv):
            pa, pb = at(*L[a], z), at(*L[b], z); B.append(beam(pa, pb, .18, .2, T, c=.03))
            if i > 0 and not (ia > 1 and i == 1):
                z0 = lv[i-1]; qa, qb = at(*L[a], z0), at(*L[b], z0)
                B += [beam(qa, pb, .12, .14, TD, c=.025), beam(qb, pa, .12, .14, TD, c=.025)]
    # iron straps on the joints
    for (a, b) in sides:
        for z in lv[:3]:
            for s in (a, b): p = at(*L[s], z); B.append(cb((.32, .32, .1), 'Town_Iron', (p.x, p.y, z), c=.02))
    # the sheave wheel stands a little back, so its cable hangs straight down the middle of the cage; the top deck reaches out under it
    wz = H+1.75; wr = 1.1; wy = wr-.02; dm = .35
    B += [cb((topw+1.0, 3.1, .2), TD, (0, dm, H+.1), c=.03)]
    B += deck(topw+.9, 3.0, H+.24, PLANKS, board=.2, loc=(0, dm, 0)) + [cb((.34, .34, .02), 'Town_Soot', (0, 0, H+.25), c=0)]
    for sx in (-1, 1):
        x = sx*(topw/2+.42); B += [beam((sx*.8, dm+1.45, H), (sx*.86, .9, H-1.3), .12, .14, TD, c=.02)]
        for y in (-1.12, 1.82): B.append(cb((.08, .08, 1.0), 'Town_Lemon', (x, y, H+.74), c=.015))
        B.append(cb((.06, 2.94, .08), 'Town_Lemon', (x, dm, H+1.2), c=.015))
    for y in (-1.12, 1.82): B.append(cb((topw+.9, .06, .08), 'Town_Lemon', (0, y, H+1.2), c=.015))
    for sx in (-1, 1): B += [beam((sx*.45, wy+s*.5, H+.25), (sx*.45, wy, wz), .14, .16, T) for s in (-1, 1)] + [cb((.2, .3, .25), 'Town_Iron', (sx*.45, wy, wz), c=.03)]
    wh = [lathe_ring('rim', wr, .07, 'Town_Red', (0, 0, 0), (0, 90, 0), 40, 8, (1, 1, 1)), lathe_ring('groove', wr-.02, .05, 'Town_Iron', (0, 0, 0), (0, 90, 0), 40, 6, (1, 1, 1)), cyl('hub', .2, .3, 'Town_Iron', (0, 0, 0), (0, 90, 0), .02, 1, 16), cyl('ax', .06, 1.05, 'Steel', (0, 0, 0), (0, 90, 0), .01, 1, 10)]
    for i in range(8): a = i*math.pi/4; wh.append(beam((0, math.cos(a)*.18, math.sin(a)*.18), (0, math.cos(a)*(wr-.05), math.sin(a)*(wr-.05)), .07, .05, 'Town_Red', up=(1, 0, 0)))
    w = join(wh, 'Wheel'); set_origin(w, (0, 0, 0)); w.location = (0, wy, wz); w.data.update()
    S['Wheel'] = [w]
    # cable: down the middle of the shaft (separate, 1 m long, scale Z to length), over the wheel, and down its back to the drum
    cab = tube('Cable', [(0, 0, 0), (0, 0, -1)], .03, 'Town_Iron', 8); set_origin(cab, (0, 0, 0)); cab.location = (0, 0, wz)
    S['Cable'] = [cab]
    pz = 5.5; dy = 2.45; dz = pz+.85
    B += [tube('top', [(0, wy-math.cos(a)*wy, wz+math.sin(a)*wy) for a in [math.radians(12*k) for k in range(16)]]+[(0, dy-.59, dz+.05)], .03, 'Town_Iron', 8)]
    # the winch, on a platform over the way in from town
    for sx in (-1, 1): B += [beam((sx*.95, 1.2, pz-.14), (sx*.95, 3.36, pz-.14), .16, .2, T, c=.025), beam((sx*.95, 3.1, pz-.22), (sx*1.05, 1.66, 3.5), .14, .14, TD, c=.025)]
    B += [beam((-1.2, 3.28, pz-.14), (1.2, 3.28, pz-.14), .14, .2, T, c=.025)] + deck(2.4, 1.95, pz, PLANKS, board=.2, loc=(0, 2.42, 0))
    for sx in (-1, 1):
        for y in (1.62, 3.3): B.append(cb((.07, .07, .95), 'Town_Lemon', (sx*1.13, y, pz+.46), c=.015))
        B += [cb((.05, 1.72, .06), 'Town_Lemon', (sx*1.13, 2.46, pz+z), c=.012) for z in (.5, .92)]
    B += [cb((2.3, .05, .06), 'Town_Lemon', (0, 3.3, pz+z), c=.012) for z in (.5, .92)]
    B += [cb((.22, .8, dz-pz+.12), 'Town_Iron', (sx*.93, dy, (pz+dz+.12)/2), c=.04) for sx in (-1, 1)]
    dr = [cyl('drum', .55, 1.4, 'Town_Red', (0, 0, 0), (0, 90, 0), .03, 1, 20)] + [cyl('fl', .75, .1, 'Town_Iron', (sx*.73, 0, 0), (0, 90, 0), .02, 1, 20) for sx in (-1, 1)] + [cyl('ax', .07, 2.2, 'Steel', (0, 0, 0), (0, 90, 0), .01, 1, 10)]
    dr += [lathe_ring('wind', .57, .025, 'Town_Iron', (x, 0, 0), (0, 90, 0), 18, 4, (1, 1, 1)) for x in (-.5, -.3, -.1, .1, .3, .5)]
    for sx in (-1, 1): dr += [cyl('bolt', .06, .04, 'Town_Lemon', (sx*.66, .64*math.cos(a), .64*math.sin(a)), (0, 90, 0), .008, 1, 6) for a in [i*math.pi/3 for i in range(6)]]
    dr += [cyl('gr', .34, .08, 'Brass', (1.1, 0, 0), (0, 90, 0), .01, 1, 18)]
    d = join(dr, 'Drum'); set_origin(d, (0, 0, 0)); d.location = (0, dy, dz); d.data.update()
    S['Drum'] = [d]
    # ladder up the front-right leg
    p0, p1 = L[(1, -1)]; off = Vector((.0, -.3, 0)); n_ = 30
    for s in (-.22, .22): B.append(beam(p0+off+Vector((s, 0, 0)), p1+off+Vector((s, 0, 0))+Vector((0, 0, .9)), .05, .06, TD))
    for i in range(n_): t = (i+.5)/n_; q = p0.lerp(p1+Vector((0, 0, .9)), t)+off; B.append(pole((q.x-.22, q.y, q.z), (q.x+.22, q.y, q.z), .02, 'Town_Iron', 5))
    # the same gate frame and sign at both ends
    S['Sign'] = []
    for rz in (0, 180):
        B += turn([beam((x, -2.05, D), (x, -2.05, 3.2), .2, .2, T) for x in (-1.5, 1.5)] + [beam((-1.7, -2.05, 3.2), (1.7, -2.05, 3.2), .22, .26, T)], rot=(0, 0, rz))
        t = text('THE LIFT', .38, .08, 'Town_White', (0, -2.35, 3.65), bv=.01)
        P = [t] + sign_board(width(t)+.6, .72, 'Town_Red', 'Town_Lemon', (0, -2.2, 3.65), d=.14) + [cb((.12, .12, .5), 'Town_Iron', (x, -2.1, 3.3), c=.02) for x in (-1, 1)]
        P += turn([text('A TOWN PROJECT', .1, .015, 'Town_Navy', bv=.003), plate(rr(1.3, .2, .05), .02, 'Town_Lemon', (0, .015, 0), c=.004, back=True)], (0, -2.3, 3.1))
        for x in (-1.5, 1.5): P += turn(lantern(k=1.3), (x, -2.3, 2.75)) + [cb((.06, .35, .06), 'Town_Iron', (x, -2.15, 3.15), c=.01)]
        S['Sign'] += turn(P, rot=(0, 0, rz))
    # rails down the two sides, and the gate chains hooked back out of the way
    for sx in (-1, 1):
        B += [cb((.08, .08, 1.1), 'Town_Lemon', (sx*1.55, y, D+.55), c=.015) for y in (-1.2, 0, 1.2)] + [cb((.07, 2.6, .08), 'Town_Lemon', (sx*1.55, 0, D+1.08), c=.015), cb((.06, 2.6, .06), 'Town_Lemon', (sx*1.55, 0, D+.58), c=.015)]
        for sy in (-1, 1): B += links(sag((sx*1.52, sy*1.96, 1.45), (sx*1.55, sy*1.26, 1.3), .5, 14))
    B += sum([bulbs((-1.5, -2.15, 3.1), (-topw/2, -topw/2-.1, 8.2), .3, 8), bulbs((1.5, -2.15, 3.1), (topw/2, -topw/2-.1, 8.2), .3, 8)], [])
    B += sum([bulbs((x, 2.15, 3.1), (x*.8, 3.36, pz-.05), .22, 4) for x in (-1.5, 1.5)], [])
    S['Frame'] = B
    return S

def lift_cage():
    """Open at both ends, like the tower. Each end has a bar on a hinge (its own child, origin at the hinge) that the game drops for the ride."""
    S = {}; F = []; w = 2.6; h = 2.5
    F += [cb((w, w, .14), 'Town_Iron', (0, 0, .07), c=.03)]
    F += [cb((w-.1, w-.1, .03), 'Steel', (0, 0, .155), c=.01)] + [cb((w-.2, .04, .015), 'Town_Zinc', (0, -w/2+.2+i*.22, .175), c=.004, cell=0) for i in range(11)]
    F += [cb((w, .08, .05), 'Town_Lemon', (0, s*(w/2-.04), .165), c=.015) for s in (-1, 1)] + [cb((.08, w, .08), 'Town_Lemon', (s*(w/2-.04), 0, .2), c=.02) for s in (-1, 1)]
    for sx in (-1, 1):
        for sy in (-1, 1): F.append(cb((.12, .12, h), 'Town_Red', (sx*(w/2-.06), sy*(w/2-.06), h/2+.14), c=.025))
    # roof frame with cross beams and a hook
    F += [cb((w+.1, .14, .16), 'Town_Red', (0, s*(w/2-.06), h+.14), c=.03) for s in (-1, 1)] + [cb((.14, w+.1, .16), 'Town_Red', (s*(w/2-.06), 0, h+.14), c=.03) for s in (-1, 1)]
    F += [beam((-w/2+.1, -w/2+.1, h+.16), (w/2-.1, w/2-.1, h+.16), .1, .12, 'Town_Iron'), beam((-w/2+.1, w/2-.1, h+.16), (w/2-.1, -w/2+.1, h+.16), .1, .12, 'Town_Iron')]
    F += [cyl('hb', .14, .14, 'Town_Iron', (0, 0, h+.27), n=12, bv=.02), lathe_ring('hook', .12, .035, 'Steel', (0, 0, h+.48), (90, 0, 0), 14, 6, (1, 1, 1))]
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)): F.append(tube('ch', [(sx*(w/2-.1), sy*(w/2-.1), h+.22), (0, 0, h+.6)], .015, 'Town_Iron', 5))
    # railings down both sides
    for side in ('left', 'right'):
        sx, sy, rz = SIDES[side]; P = []
        for z in (.65, 1.1): P.append(cb((w-.2, .06, .06), 'Town_Lemon', (0, 0, z), c=.015))
        P += [cb((.04, .04, .95), 'Town_Lemon', (-w/2+.35+i*.3, 0, .65), c=.008) for i in range(7)]
        P += [cb((w-.2, .03, .25), 'Town_Lemon', (0, 0, .33), c=.008)]
        turn(P, (0, -w/2+.06, 0)); F += turn(P, rot=(0, 0, rz))
    # a red and white bar at each end, hinged on the right-hand post
    for name, sy in (('BarFront', -1), ('BarBack', 1)):
        x1 = w/2-.16; L = w-.34; P = [cyl('hg', .07, .12, 'Town_Iron', (x1, sy*(w/2-.06), 1.02), (90, 0, 0), .01, 1, 12)]
        P += [cb((L/6, .05, .07), 'Town_Red' if i % 2 == 0 else 'Town_White', (x1-L*(i+.5)/6, sy*(w/2-.06), 1.02), c=.012) for i in range(6)]
        o = join(P, name); S[name] = [set_origin(o, (x1, sy*(w/2-.06), 1.02))]
    # control post with a big lever and a lamp
    F += [cb((.25, .25, 1.0), 'Town_Navy', (w/2-.3, -w/2+.4, .66), c=.03), cb((.28, .28, .06), 'Brass', (w/2-.3, -w/2+.4, 1.18), c=.01), pole((w/2-.3, -w/2+.4, 1.2), (w/2-.3, -w/2+.25, 1.6), .025, 'Steel', 6), ball(.06, 'Town_Red', (w/2-.3, -w/2+.25, 1.62), u=8, v=6)]
    F += [cyl('gauge', .08, .03, 'Town_White', (w/2-.3, -w/2+.27, .95), (90, 0, 0), .005, 1, 12), lathe_ring('gr', .08, .015, 'Brass', (w/2-.3, -w/2+.26, .95), (90, 0, 0), 12, 4, (1, 1, 1))]
    F += turn(lantern(k=1.0), (-w/2+.25, -w/2+.25, h-.4)) + [cb((.04, .04, .1), 'Town_Iron', (-w/2+.25, -w/2+.25, h-.03), c=.005)]
    for rz in (0, 180): F += turn(turn([text('LIFT', .13, .02, 'Town_Navy', bv=.004), plate(rr(.5, .2, .05), .02, 'Town_Lemon', (0, .02, 0), c=.004)], (0, -w/2-.03, h+.14)), rot=(0, 0, rz))
    S['Cage'] = F
    return S

if __name__ == '__main__':
    make('lot9_shed', 'Town', lot9_shed)
    make('fence_post', 'Town', fence_post, lens=55)
    make('rope_span', 'Town', rope_span, lens=50, view=(.3, -1.5, .5))
    make('lot9_sign', 'Town', lot9_sign, lens=50)
    make('lift_tower', 'Town', lift_tower, ao=1.0)
    make('lift_cage', 'Town', lift_cage, lens=50)
