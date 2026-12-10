"""Town-project rewards that appear when the player funds a project at the Mayor's kiosk.
Run: blender -b --factory-startup -P art/blender/town_projects.py [-- name ...]
Models: market_stall, museum_wing, forge_chimney, forge_bellows, charm_case, charm_cabinet, charm_vault, pebble_sign.
After a full run (or `-- _sheet`) the per-model previews are tiled into art/previews/Town/_projects.png."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from town_kit import *
from town_museum import arch, arch_window, column, banner, shell_emblem

GEMS = ('Town_CharmRuby', 'Town_CharmSapphire', 'Town_CharmJade')

def charm(m, r=.05, loc=(0,0,0), rot=(0,0,0), bail=True):
    """Faceted glowing gem in a gold bezel, table facing -Y, with a little hanging loop on top."""
    gem = lathe('gm', [(0, -r*.55), (r*.86, 0), (r*.66, r*.28), (0, r*.32)], m, n=8, angle=20)
    P = [place(gem, rot=(90, 0, 0)), lathe_ring('bz', r*.9, r*.14, 'Gold', (0, 0, 0), (90, 0, 0), 16, 5, (1, 1, 1))]
    if bail: P.append(lathe_ring('bl', r*.24, r*.08, 'Gold', (0, 0, r*1.2), (90, 0, 90), 10, 4, (1, 1, 1)))
    return turn(P, loc, rot)

# ------------------------------------------------------------------------------------------------ Marge's market stall
def fish(L, loc, rz, back='Town_SkyDeep', belly='Town_Zinc'):
    """Fish lying on its side (flat on the ice), nose towards +X before rz."""
    b = ball(L/2, belly, (0, 0, 0), (1, .36, .2), 10, 6); paint_by(b, back, lambda c: c.y > L*.04)
    tail = place(slab([(0, 0), (-L*.26, L*.16), (-L*.2, 0), (-L*.26, -L*.16)], .012, back, c=.004), (-L*.44, 0, 0), (90, 0, 0))
    fin = place(slab([(-L*.12, 0), (L*.08, 0), (-L*.06, L*.1)], .008, back, c=.003), (0, L*.17, 0), (90, 0, 0))
    eye = [ball(L*.035, 'Eye_White', (L*.34, L*.03, L*.055), u=8, v=6), ball(L*.02, 'Eye_Pupil', (L*.355, L*.03, L*.07), u=6, v=4)]
    return turn([b, tail, fin] + eye, loc, (0, 0, rz))

def star(r, k=.45):
    return [(r*(1 if i % 2 == 0 else k)*math.cos(math.radians(90+36*i)), r*(1 if i % 2 == 0 else k)*math.sin(math.radians(90+36*i))) for i in range(10)]

def market_stall():
    S = {}; B = []; W = 2.6; cy = -.42; cd = .76; ch = .95; fy = cy-cd/2
    # counter: white carcass, seafoam front, oak top, dark kick plate
    B += [cb((W, cd, ch-.07), 'Town_White', (0, cy, (ch-.07)/2), c=.03), cb((W+.02, cd+.02, .1), 'Town_TimberDark', (0, cy, .05), c=.02)]
    B += [cb((W-.12, .05, ch-.32), 'Town_Seafoam', (0, fy-.02, .55), c=.015)]
    for i in range(1, 9): B.append(cb((.025, .02, ch-.36), 'Town_SeafoamDeep', (-W/2+.06+(W-.12)*i/9, fy-.05, .55), c=0, cell=0))
    B += [cb((W+.14, cd+.14, .07), 'Wood_Oak', (0, cy, ch-.035), c=.02), cb((W+.16, .04, .06), 'Awning_Red', (0, fy-.085, ch-.1), c=.012)]
    for i, (x, m, a) in enumerate(((-.85, 'Coral_Orange', 8), (0, 'Shell_Pink', -12), (.85, 'Town_Sunset', 20))):   # starfish nailed on the front
        B.append(place(plate(star(.15), .035, m, c=.012), (x, fy-.045, .5), (0, a, 0)))
    # posts and frame
    for sx in (-1, 1):
        for y, h in ((-.9, 2.12), (.82, 2.56)):
            B += [cyl('po', .045, h, 'Town_White', (sx*1.36, y, h/2), n=10, bv=0), cyl('pb', .07, .08, 'Town_TimberDark', (sx*1.36, y, .04), n=10, bv=.01)]
        B.append(beam((sx*1.36, -.9, 2.08), (sx*1.36, .82, 2.52), .07, .07, 'Town_White'))
    B += [cb((2.8, .07, .07), 'Town_White', (0, -.9, 2.08), c=.012), cb((2.8, .07, .07), 'Town_White', (0, .82, 2.52), c=.012)]
    # striped canvas awning, high at the back, scalloped valance at the front
    B += awning(3.0, 1.82, .46, ('Awning_Red', 'Town_White'), (0, .9, 2.62), n=7, arms=None)
    # counter top: crate of shells, fish on ice, small shell tray with a price tag
    B += crate(.62, .42, .2, loc=(-.82, cy, ch)) + turn(shell_pile(.56, .36, .12, mats=('Shell_Pink', 'Town_White', 'Coral_Orange', 'Town_Lilac'), n=14), (-.82, cy, ch+.15))
    B += [cb((.84, .5, .07), 'Town_Zinc', (.12, cy, ch+.035), c=.015), cb((.78, .44, .03), 'Town_Glass', (.12, cy, ch+.08), c=.01)]
    for i in range(12): B.append(cb((.06, .06, .05), 'Town_Glass', (.12+R(-.36, .36), cy+R(-.19, .19), ch+.1), (R(0, 40), R(0, 40), R(0, 90)), c=0, cell=0))
    for i, (x, y, rz, back) in enumerate(((-.12, cy-.1, 12, 'Town_SkyDeep'), (.1, cy+.08, -8, 'Town_Teal'), (.3, cy-.08, 168, 'Town_SkyDeep'), (.4, cy+.11, 192, 'Town_Navy'))):
        B += fish(.34, (x, y, ch+.13), rz, back)
    B += crate(.42, .36, .14, m='Town_Plank', loc=(.88, cy+.04, ch)) + turn(shell_pile(.38, .3, .1, mats=('Coral_Orange', 'Town_Sunset', 'Shell_Pink'), n=8), (.88, cy+.04, ch+.1))
    tag = [plate(rr(.2, .14, .02), .015, 'Town_Navy', c=.004), text('$', .09, .01, 'Town_White', (0, -.015, 0), bv=.002)]
    B += turn(turn(tag, rot=(-15, 0, 0)), (1.1, fy+.02, ch+.13), (0, 0, -10)) + [cb((.02, .02, .12), 'Town_TimberDark', (1.1, fy+.04, ch+.06), c=0)]
    # behind the counter: barrel of shells, crate stack, stool
    B += [cyl('tub', .25, .55, 'Town_Timber', (.9, .45, .275), n=12, bv=.01, r2=.28)] + [lathe_ring('tb', r_, .015, 'Town_Iron', (.9, .45, z), (0, 0, 0), 12, 4, (1, 1, 1)) for r_, z in ((.258, .1), (.275, .45))] + turn(shell_pile(.5, .5, .1, n=6), (.9, .45, .53))
    B += crate(.6, .45, .38, loc=(-.85, .48, 0), rz=6, open_top=False) + crate(.5, .4, .3, m='Town_Plank', loc=(-.82, .46, .38), rz=-8)
    B += turn(shell_pile(.42, .32, .1, mats=('Shell_Pink', 'Coral_Orange'), n=6), (-.82, .46, .62))
    B += [cyl('st', .18, .05, 'Town_PlankWarm', (0, .25, .58), n=14, bv=.01)] + [pole((.12*math.cos(a), .25+.12*math.sin(a), 0), (.08*math.cos(a), .25+.08*math.sin(a), .56), .02, 'Town_Timber', 6) for a in (0.5, 2.6, 4.7)]
    # hanging sign under the front beam (both faces)
    t = text("MARGE'S", .13, .02, 'Town_Navy', (0, -.03, 0), bv=0); sw = width(t)+.26
    sg = [slab(rr(sw, .3, .07), .04, 'Town_White', c=.012), plate(rr(sw-.08, .22, .04), .01, 'Shell_Pink', (0, -.02, 0), c=.003, side=False), t]
    t2 = text("MARGE'S", .13, .02, 'Town_Navy', (0, -.03, 0), bv=0); sg += [place(t2, rot=(0, 0, 180)), place(plate(rr(sw-.08, .22, .04), .01, 'Shell_Pink', (0, -.02, 0), c=.003, side=False), rot=(0, 0, 180))]
    sg += [place(shell(.07, 'Coral_Orange', kind=0), (s*(sw/2-.02), -.02, .15), (90, 0, 0)) for s in (-1, 1)]
    B += turn(sg, (0, -.9, 1.66))
    for s in (-1, 1): B += [pole((s*sw*.36, -.9, 1.8), (s*sw*.36, -.9, 2.05), .008, 'Town_Rope', 5), lathe_ring('hk', .025, .006, 'Brass', (s*sw*.36, -.9, 2.045), (90, 0, 90), 10, 4, (1, 1, 1))]
    S['Stall'] = B
    return S

# ------------------------------------------------------------------------------------------------ museum wing (annex)
def hip_roof(B, rise, m='Town_RoofTeal', seam='Town_Teal', hip='Town_White', d=.08, seams=7):
    """Square pyramid roof on z=0, base B, with standing-seam battens and white hip rolls."""
    s = math.hypot(B/2, rise); th = math.degrees(math.atan2(rise, B/2)); P = []
    for side in range(4):
        F = [plate([(-B/2, 0), (B/2, 0), (0, s)], d, m, c=.02, back=True)]
        for i in range(1, seams):
            x = -B/2+B*i/seams; L = s*(1-abs(x)/(B/2))-.05
            if L > .15: F.append(cb((.05, .04, L), seam, (x, -d-.015, L/2), c=.01, cell=0))
        turn(F, rot=(-(90-th), 0, 0)); turn(F, (0, -B/2, 0)); P += turn(F, rot=(0, 0, 90*side))
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(pole((sx*B/2, sy*B/2, .03), (0, 0, rise+.05), .07, hip, 10))
    return P

def museum_wing():
    CELL[0] = 2.0; B = []
    W = D = 5.0; yb = .4; Z = .4; H = 2.45; wt = .26; fy = yb-D/2
    y0, y1 = fy-.85, yb+D/2+.2
    # podium with a marble terrace in front
    B += [cb((W+.5, y1-y0, Z), 'Town_Stone', (0, (y0+y1)/2, Z/2), c=.05), cb((W+.56, y1-y0+.06, .12), 'Town_StoneDark', (0, (y0+y1)/2, .06), c=.03)]
    B += deck(W+.3, fy-y0-.1, Z+.03, ('Marble_Cream', 'Town_Cream'), board=.42, along='x', loc=(0, (y0+fy)/2-.04, 0))
    # walls (cream sandstone) with arched openings
    hf = {'front': [(0, .45, 1.5, 1.5)], 'right': [(0, .5, 1.0, 1.4)], 'left': [(0, .5, 1.0, 1.4)]}
    for k, (sx, sy, rz) in SIDES.items():
        L = W if sx == 0 else D; off = (D if sx == 0 else W)/2
        hs = [(cx, cz, hw, hh-hw/2+.02) for cx, cz, hw, hh in hf.get(k, ())]
        o = wall(L-.02, H, wt, 'Town_Sandstone', hs, (0, wt/2, 0)); xform(o, (0, -off, Z)); xform(o, rot=(0, 0, rz)); xform(o, (0, yb, 0)); B.append(o)
        P = []
        for cx, cz, hw, hh in hf.get(k, ()):
            spring = cz+hh-hw/2
            sp = [(cx+hw/2, spring), (cx+hw/2, cz+hh+.02), (cx-hw/2, cz+hh+.02), (cx-hw/2, spring)] + [(cx-hw/2*math.cos(math.pi*j/10), spring+hw/2*math.sin(math.pi*j/10)) for j in range(1, 10)]
            P.append(plate(sp, wt, 'Town_Sandstone', (0, wt, 0), c=0))
        for j in range(4): P.append(cb((L+.06, .05, .04), 'Town_Stone', (0, -.02, .5+j*.5), c=.008, hide='+y', cell=0))   # rustication lines
        P += [cb((L+.08, .1, .32), 'Town_Stone', (0, -.04, .16), c=.02),                                     # base band
              cb((L+.3, .3, .28), 'Town_SkyDeep', (0, -.1, H-.19), c=.03),                                     # frieze
              cb((L+.36, .34, .05), 'Gold', (0, -.12, H-.03), c=.01),                                        # gold fillet
              cb((L+.6, .55, .25), 'Town_White', (0, -.2, H+.12), c=.04)]                                    # cornice
        for s in (-1, 1):                                                                                   # white quoins
            for j in range(int((H-.4)/.42)): P.append(cb((.56 if j % 2 else .4, .1, .38), 'Town_White', (s*(L/2-(.28 if j % 2 else .2)), -.05, .38+.2+j*.42), c=.025, hide='+y', cell=0))
        for o in P: xform(o, (0, -off, Z)); xform(o, rot=(0, 0, rz)); xform(o, (0, yb, 0)); B.append(o)
    # inside: gallery floor, a cream core so the windows never see through, an exhibit behind the front window
    B += [cb((W-2*wt, D-2*wt, .04), 'Lobby_Floor', (0, yb, Z+.02), c=0), cb((W-2*wt-1.2, D-2*wt-1.2, H-.05), 'Town_Cream', (0, yb, Z+H/2), c=.02)]
    B += [lathe('pl', [(0, 0), (.26, 0), (.26, .08), (.2, .14), (.2, .78), (.26, .84), (.26, .9), (0, .9)], 'Marble_Cream', (0, fy+.6, Z), n=8, angle=30),
          cyl('vt', .25, .02, 'Velvet_Red', (0, fy+.6, Z+.91), n=8, bv=0),
          lathe('urn', [(0, 0), (.08, 0), (.05, .05), (.15, .2), (.17, .3), (.1, .45), (.07, .5), (.11, .55), (0, .55)], 'Gold', (0, fy+.6, Z+.92), n=12)]
    B += [cb((W-.1, D-.1, .12), 'Town_Stone', (0, yb, Z+H+.08), c=.02)]
    # windows: big arched display window at the front, one each side
    B += arch_window(1.5, 1.5, loc=(0, fy, Z+.45), glass='Glass', key='Gold')
    for k in ('right', 'left'):
        P = arch_window(1.0, 1.4, loc=(0, -W/2, Z+.5), glass='Glass', key='Gold'); turn(P, rot=(0, 0, SIDES[k][2])); B += turn(P, (0, yb, 0))
    # teal pyramid roof with a gold finial
    rz0 = Z+H+.25; B += turn(hip_roof(W+.6, .65), (0, yb, rz0))
    B += [lathe('fin', [(0, 0), (.22, 0), (.18, .06), (.08, .12), (.06, .2), (.1, .26), (0, .42)], 'Gold', (0, yb, rz0+.62), n=12), ball(.07, 'Gold', (0, yb, rz0+1.06), u=10, v=7)]
    # portico: two columns, entablature, pediment with a gold shell
    for x in (-1.3, 1.3): B += turn(column(2.3, .2), (x, fy-.5, Z))
    ez = Z+2.42; ey0, ey1 = fy-.92, fy+.08
    B += [cb((3.4, ey1-ey0, .36), 'Town_White', (0, (ey0+ey1)/2, ez+.18), c=.03), cb((3.2, .06, .18), 'Town_SkyDeep', (0, ey0-.02, ez+.2), c=.015), cb((3.44, .05, .04), 'Gold', (0, ey0-.02, ez+.04), c=.008)]
    pz = ez+.36
    B += [plate([(-1.8, 0), (1.8, 0), (0, .62)], ey1-ey0, 'Town_White', (0, ey1, pz), c=.03, back=True), plate([(-1.45, .07), (1.45, .07), (0, .5)], .03, 'Town_SkyDeep', (0, ey0, pz), c=.01)]
    for s in (-1, 1): B.append(beam((0, ey0-.06, pz+.68), (s*1.92, ey0-.06, pz-.02), .14, .12, 'Town_White', up=(0, 1, 0)))
    B += turn(shell_emblem(.34, 'Gold'), (0, ey0-.03, pz+.2)) + [ball(.07, 'Gold', (0, ey0+.1, pz+.76), u=10, v=7)]
    # berry banners and teal urns with greenery at the terrace corners (mirror-symmetric)
    for s in (-1, 1): B += banner(.4, 1.2, 'Town_Berry', 'Gold', (s*1.75, fy-.28, Z+H-.36))
    leaves = [(R(-.12, .12), R(-.12, .12), R(0, .12), R(.12, .18)) for i in range(5)]
    for s in (-1, 1):
        x, y = s*2.45, y0+.45
        B += [cb((.5, .5, .12), 'Town_White', (x, y, Z+.06), c=.02), lathe('urn', [(0, 0), (.14, 0), (.08, .06), (.24, .3), (.2, .5), (.25, .55), (0, .55)], 'Town_SeafoamDeep', (x, y, Z+.12), n=12)]
        B += [ball(r_, 'Town_FrondDeep' if i % 2 else 'Town_Frond', (x+s*dx, y+dy, Z+.68+dz), u=10, v=7) for i, (dx, dy, dz, r_) in enumerate(leaves)]
    CELL[0] = 1.4
    return {'Wing': B}

# ------------------------------------------------------------------------------------------------ Juni's second chimney
def forge_chimney():
    S = {}; B = []; G = []; sw = .9
    # stone base
    B += [cb((1.26, 1.26, .7), 'Town_StoneDark', (0, 0, .35), c=.05), cb((1.42, 1.42, .1), 'Town_Stone', (0, 0, .75), c=.03)]
    for rz in (0, 90, 180, -90): B += turn(turn(stones(1.34, .7, row=.35, d=.07, mats=('Town_Stone', 'Town_StoneDark', 'Town_Brick')), (0, -.63, 0)), rot=(0, 0, rz))
    # brick shaft with an ember band near the top
    z0, zb0, zb1, zt = .8, 5.75, 6.1, 6.75
    B += [cb((sw, sw, zb0-z0), 'Town_Brick', (0, 0, (z0+zb0)/2), c=.04), cb((sw, sw, zt-zb1), 'Town_Brick', (0, 0, (zb1+zt)/2), c=.04)]
    for z in (z0+.08, 2.8): B.append(cb((1.0, 1.0, .16), 'Town_StoneDark', (0, 0, z), c=.04))
    for rz in (0, 90, 180, -90):
        P = []
        for i in range(int((zb0-z0-.3)/.26)):
            z = z0+.3+i*.26
            if abs(z-2.8) > .12: P.append(cb((sw+.02, .02, .03), 'Town_StoneDark', (0, -sw/2, z), c=0, cell=0))
        for i in range(2): P.append(cb((sw+.02, .02, .03), 'Town_StoneDark', (0, -sw/2, zb1+.2+i*.26), c=0, cell=0))
        for i in range(3): P.append(cb((.24, .04, .1), random.choice(('Clay', 'Terracotta')), (R(-.25, .25), -sw/2-.01, R(1.2, 5.4)), c=.012, cell=0))
        P += [cb((.045, .05, zb1-zb0), 'Town_Iron', (-.34+.17*i, -sw/2+.01, (zb0+zb1)/2), c=.008, cell=0) for i in range(5)]   # grille bars over the glow
        B += turn(P, rot=(0, 0, rz))
    B += [cb((.98, .98, .07), 'Town_Iron', (0, 0, zb0-.02), c=.015), cb((.98, .98, .07), 'Town_Iron', (0, 0, zb1+.02), c=.015)]
    G += [cb((.84, .84, zb1-zb0), 'Town_Ember', (0, 0, (zb0+zb1)/2), c=.01, cell=0), cb((.86, .86, .09), 'Town_EmberHot', (0, 0, (zb0+zb1)/2), c=.01, cell=0)]
    # cap with a sooty flue
    B += [cb((1.08, 1.08, .18), 'Town_StoneDark', (0, 0, zt+.09), c=.04), cb((.92, .92, .1), 'Town_Brick', (0, 0, zt+.23), c=.03), cb((.62, .62, .02), 'Town_Soot', (0, 0, zt+.285), c=0)]
    # little clean-out door at the foot, glowing at the seams
    arc_ = [(-.2, 0), (.2, 0)] + [(.2*math.cos(math.pi*k/8), .25+.2*math.sin(math.pi*k/8)) for k in range(9)]
    B += [place(plate(arc_, .04, 'Town_Iron', c=.01), (0, -.7, .12)), ball(.03, 'Brass', (.12, -.75, .3), u=8, v=6)]
    G += [place(plate(rect(.3, .035, 0, 0), .045, 'Town_Ember', c=.005), (0, -.7, .19))]
    S['Chimney'] = B; S['Glow'] = G; S['Smoke'] = smoke((0, 0, zt+.32), 5, .85)
    return S

# ------------------------------------------------------------------------------------------------ Forge III: big bellows
def bellows_outline(L, Wd, nose=.09):
    """Teardrop in the XY plane, CCW, narrow nozzle end at x = -L/2."""
    r = Wd/2; cx = L/2-r
    return [(-L/2, -nose)] + [(cx+r*math.cos(math.radians(a)), r*math.sin(math.radians(a))) for a in range(-90, 91, 15)] + [(-L/2, nose)]

def forge_bellows():
    S = {}; B = []; G = []; bw, bd, bh = 1.8, 1.1, .45
    # stone base
    B += [cb((bw-.1, bd-.1, bh), 'Town_StoneDark', (0, 0, bh/2), c=.05)]
    for k, (sx, sy, rz) in SIDES.items():
        L = bw if sx == 0 else bd; off = (bd if sx == 0 else bw)/2
        st = stones(L, bh, row=.25, d=.07, mats=('Town_Stone', 'Town_StoneDark', 'Town_Stone')); turn(st, (0, -off+.07, 0)); B += turn(st, rot=(0, 0, rz))
    zt = bh+.1; B += [cb((bw+.04, bd+.04, .1), 'Town_Stone', (0, 0, bh+.05), c=.03)]
    B += turn([plate(rr(.34, .16, .03), .04, 'Brass', c=.006), text('III', .1, .012, 'Town_Navy', (0, -.04, 0), bv=0)], (0, -bd/2, bh*.5))
    # bellows: wooden boards, pleated leather between, top board hinged at the nozzle and propped open
    L, Wd, x0, t, a = 1.36, .82, .26, .06, 15
    ol = bellows_outline(L, Wd); xh = x0-L/2+.05; zb = zt+.1+t/2
    B += [cb((.14, .6, .1), 'Town_TimberDark', (x, 0, zt+.05), c=.015) for x in (x0-.3, x0+.35)]
    def board(m):
        P = [place(slab([(x, y) for x, y in ol], t, m, c=.015), rot=(90, 0, 0))]
        for i, (x, y) in enumerate(ol[1:-1]):
            if i % 2 == 0: P.append(ball(.018, 'Brass', ((x-0)*.92+x0*0, y*.9, t/2), u=8, v=5))
        return turn(P, (x0, 0, 0))
    B += turn(board('Town_TimberDark'), (0, 0, zb))
    top = board('Town_TimberDark'); turn(top, (-xh, 0, 0)); turn(top, rot=(0, -a, 0)); B += turn(top, (xh, 0, zb+.07))
    lift = lambda x: zb+.07+(x-xh)*math.tan(math.radians(a))
    K = 6; V = []; F = []; n = len(ol); c0 = Vector((x0+.1, 0))
    for k in range(K+1):
        f = k/K; sc = .86 if k % 2 else 1.0
        for x, y in ol:
            p = c0+(Vector((x+x0, y))-c0)*sc; zz = zb+t/2-.005; zz2 = lift(p.x)-t/2+.005
            V.append((p.x, p.y, zz+(zz2-zz)*f))
    for k in range(K):
        for i in range(n): j = (i+1) % n; F.append((k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i))
    B.append(raw(V, F, 'LeatherTan', 35, 'lea'))
    B += [lathe_ring('nr', .085, .025, 'Brass', (x0-L/2-.01, 0, zb+.04), (0, 90, 0), 16, 6, (1, 1, 1)), pole((x0-L/2, 0, zb+.04), (x0-L/2-.3, 0, zb+.09), .075, 'Brass', 14, .03)]
    # rocker post and lever with a chain down to the top board
    px, py = .8, .5; B += [cb((.12, .12, 1.0), 'Town_Timber', (px, py, zt+.5), c=.02), ball(.05, 'Brass', (px, py-.08, zt+.94), u=8, v=6)]
    ax, ay = .36, 0; B.append(beam((px+.2, py+.06, zt+.98), (ax, ay, zt+.9), .08, .1, 'Town_Timber'))
    zc = lift(ax)+t/2; B += [pole((ax, ay, zc), (ax, ay, zt+.86), .01, 'Town_Iron', 5), lathe_ring('ey', .04, .01, 'Brass', (ax, ay, zc+.02), (90, 0, 90), 10, 4, (1, 1, 1))] + [lathe_ring('ch', .03, .008, 'Town_Iron', (ax, ay, zc+.09+i*.07), (90, 0, 90*(i % 2)), 10, 4, (1, 1, 1)) for i in range(int((zt+.86-zc-.1)/.07))]
    B.append(cb((.18, .16, .16), 'Town_StoneDark', (px+.2, py+.06, zt+.88), c=.03))   # counterweight
    # coal pan with glowing coals
    cx_ = -.72; B += [lathe('pan', [(0, 0), (.2, 0), (.27, .1), (.29, .17), (.26, .17), (.23, .11), (0, .11)], 'Town_Iron', (cx_, 0, zt), n=18, angle=40)]
    G += [cyl('cd', .235, .02, 'Town_Ember', (cx_, 0, zt+.12), n=18, bv=0)]
    for i in range(16):
        q = R(0, 6.28); r_ = R(0, .17); G.append(ball(R(.04, .065), random.choice(('Town_Ember', 'Town_EmberHot', 'Town_Ember')), (cx_+r_*math.cos(q), r_*math.sin(q), zt+.14+R(0, .03)), (1, 1, .7), 8, 6))
    for i in range(6):
        q = R(0, 6.28); r_ = R(.1, .19); B.append(ball(R(.04, .055), 'Town_Soot', (cx_+r_*math.cos(q), r_*math.sin(q), zt+.15), (1, 1, .7), 7, 5))
    B += [pole((cx_-.34, .3, zt), (cx_-.1, .22, zt+.5), .016, 'Town_Iron', 6), pole((cx_-.36, .26, zt), (cx_-.08, .2, zt+.5), .016, 'Town_Iron', 6)]   # tongs leaning in the pan
    S['Bellows'] = B; S['Glow'] = G
    return S

# ------------------------------------------------------------------------------------------------ charm displays
def charm_case():
    S = {}; B = []; C = []; w, d, top = 1.06, .66, .84
    # stand: turned legs, apron, low shelf
    for sx in (-1, 1):
        for sy in (-1, 1): B.append(lathe('lg', [(0, 0), (.035, 0), (.045, .04), (.03, .12), (.038, .5), (.05, .6), (.045, top-.2), (0, top-.2)], 'Wood_Walnut', (sx*(w/2-.02), sy*(d/2-.02), 0), n=10, angle=40))
    B += [cb((w+.02, d+.02, .16), 'Wood_Walnut', (0, 0, top-.13), c=.02), cb((w+.16, d+.16, .05), 'Wood_Walnut', (0, 0, top-.025), c=.02), cb((w-.04, d-.04, .03), 'Wood_Walnut', (0, 0, .16), c=.01)]
    B += [plate(rr(w-.24, .09, .03), .012, 'Wood_Oak', (0, -d/2-.01, top-.13), c=.004), plate(rr(.18, .06, .02), .01, 'Gold', (0, -d/2-.022, top-.13), c=.003)]
    # case: walnut plinth, red velvet bed, brass frame, glass box
    cw, cdp, gh = w-.04, d-.04, .38; z1 = top+.09
    B += [cb((cw, cdp, .09), 'Wood_Walnut', (0, 0, top+.045), c=.02), cb((cw-.06, cdp-.06, .025), 'Velvet_Red', (0, 0, z1+.0), c=.008)]
    for sx in (-1, 1):
        for sy in (-1, 1): B.append(cb((.035, .035, gh), 'Brass', (sx*(cw/2-.02), sy*(cdp/2-.02), z1+gh/2), c=.006))
    for sy in (-1, 1): B.append(cb((cw, .035, .035), 'Brass', (0, sy*(cdp/2-.02), z1+gh), c=.006))
    for sx in (-1, 1): B.append(cb((.035, cdp, .035), 'Brass', (sx*(cw/2-.02), 0, z1+gh), c=.006))
    B += [ball(.04, 'Brass', (0, 0, z1+gh+.04), u=12, v=8), cyl('kb', .025, .03, 'Brass', (0, 0, z1+gh+.01), n=10, bv=0)]
    # three charms leaning back on little velvet cushions
    for x, m in zip((-.3, 0, .3), GEMS):
        C += [ball(.09, 'Velvet_Red', (x, .02, z1+.03), (1.2, 1, .45), 12, 7)] + charm(m, .065, (x, -.02, z1+.1), (-35, 0, 0))
    S['Case'] = B; S['Charms'] = C
    S['Glass'] = [cb((cw-.05, cdp-.05, gh-.02), 'Glass', (0, 0, z1+gh/2), c=.006, cell=0)]
    return S

def charm_cabinet():
    S = {}; B = []; C = []; w, d = 1.3, .62; zl, zu, zt = .08, .52, 1.76
    for sx in (-1, 1):
        for sy in (-1, 1): B.append(ball(.06, 'Wood_Walnut', (sx*(w/2-.1), sy*(d/2-.1), .05), (1, 1, .85), 10, 7))
    # lower drawer section
    B += [cb((w, d, zu-zl), 'Wood_Walnut', (0, 0, (zl+zu)/2), c=.03), plate(rr(w-.16, .3, .03), .025, 'Wood_Oak', (0, -d/2, (zl+zu)/2), c=.008)]
    B += [ball(.03, 'Brass', (s*.3, -d/2-.04, (zl+zu)/2), u=10, v=6) for s in (-1, 1)] + [cb((.1, .02, .05), 'Brass', (s*.3, -d/2-.03, (zl+zu)/2), c=.005) for s in (-1, 1)]
    B += [cb((w+.06, d+.04, .05), 'Wood_Walnut', (0, 0, zu+.025), c=.015)]
    # upper glass case: sides, back lined with velvet, shelves
    hu = zt-zu-.05; zc = zu+.05+hu/2
    B += [cb((.06, d, hu), 'Wood_Walnut', (s*(w/2-.03), 0, zc), c=.015) for s in (-1, 1)] + [cb((w, .05, hu), 'Wood_Walnut', (0, d/2-.025, zc), c=.01)]
    B += [cb((w-.12, .02, hu), 'Velvet', (0, d/2-.06, zc), c=0)]
    shelves = (zu+.05, zu+.47, zu+.87)
    for z in shelves: B += [cb((w-.12, d-.1, .03), 'Wood_Oak', (0, -.02, z+.015), c=.006)]
    for z in shelves[1:]: B += [cb((w-.12, .02, .03), 'Brass', (0, -d/2+.04, z+.03), c=.004)]
    # crown with a gold shell on the crest
    B += [cb((w, d, .05), 'Wood_Walnut', (0, 0, zt+.025), c=.01), cb((w+.12, d+.08, .08), 'Wood_Walnut', (0, 0, zt+.09), c=.02)]
    crest = [(-.45, 0), (.45, 0)] + [(.45*math.cos(math.pi*k/12), .06+.12*math.sin(math.pi*k/12)) for k in range(13)]
    B += [place(plate(crest, .05, 'Wood_Walnut', c=.012, back=True), (0, -d/2+.05, zt+.13))] + turn(shell_emblem(.1, 'Gold'), (0, -d/2-.0, zt+.2))
    # two glazed doors (frames in Body, panes in Glass)
    dw = (w-.12)/2; gz = []
    for s in (-1, 1):
        x = s*dw/2; fyd = -d/2-.02
        B += [cb((dw, .04, .05), 'Wood_Walnut', (x, fyd, zu+.075), c=.01), cb((dw, .04, .05), 'Wood_Walnut', (x, fyd, zt-.025), c=.01)]
        B += [cb((.05, .04, hu), 'Wood_Walnut', (x+sx_*(dw/2-.025), fyd, zc), c=.01) for sx_ in (-1, 1)]
        gz.append(cb((dw-.08, .01, hu-.08), 'Glass', (x, fyd, zc), c=.002, cell=0))
        B += [cb((.03, .03, .1), 'Brass', (s*(w/2-.07), fyd-.01, z), c=.005) for z in (zu+.25, zt-.25)]
    B += [ball(.022, 'Brass', (s*.04, -d/2-.06, zc), u=8, v=6) for s in (-1, 1)]
    # charms: three per shelf on little velvet stands
    for j, z in enumerate(shelves):
        for i, x in enumerate((-.36, 0, .36)):
            m = GEMS[(i+j) % 3]
            C += [cb((.13, .1, .05), 'Velvet_Red', (x, .02, z+.055), c=.015, cell=0)] + charm(m, .055, (x, -.02, z+.135), (-12, 0, 0))
    S['Cabinet'] = B; S['Charms'] = C; S['Glass'] = gz
    return S

def charm_vault():
    S = {}; B = []; C = []; W, D = 1.44, .86; z0, z1 = .2, 1.88; zd = 1.02; Rd = .52; fy = -D/2
    # brass plinth on ball feet
    for sx in (-1, 1):
        for sy in (-1, 1): B.append(ball(.07, 'BrassDark', (sx*(W/2-.08), sy*(D/2-.08), .07), u=10, v=7))
    B += [cb((W+.12, D+.12, .1), 'Brass', (0, 0, .12+.03), c=.025), cb((W+.04, D+.04, .04), 'Gold', (0, 0, z0-.02), c=.01)]
    # teal body, brass corner straps with rivets, raised side panels
    B += [cb((W, D, z1-z0), 'Enamel_Teal', (0, 0, (z0+z1)/2), c=.05)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.append(cb((.1, .1, z1-z0+.02), 'Brass', (sx*(W/2-.03), sy*(D/2-.03), (z0+z1)/2), c=.02))
            if sy < 0: B += [ball(.018, 'Gold', (sx*(W/2-.03), -D/2-.085+.06, z0+.15+i*.25), u=6, v=4) for i in range(7)]
        P = [plate(rr(D-.3, z1-z0-.4, .06), .03, 'Enamel_TealDark', c=.01), plate(rr(D-.4, z1-z0-.5, .05), .012, 'Brass', (0, -.03, 0), c=.004), plate(rr(D-.44, z1-z0-.54, .04), .016, 'Enamel_TealDark', (0, -.03, 0), c=.004)]
        turn(P, (0, -W/2, (z0+z1)/2)); B += turn(P, rot=(0, 0, -90*sx))
    # crown: brass cornice, teal arched crest edged in brass, gold finial
    B += [cb((W+.12, D+.1, .1), 'Brass', (0, 0, z1+.05), c=.025)]
    crest = lambda k: [(-.56*k, 0), (.56*k, 0)] + [(.56*k*math.cos(math.pi*i/14), .24*k*math.sin(math.pi*i/14)) for i in range(15)]
    B += [place(plate(crest(1.0), .1, 'Brass', c=.015, back=True), (0, fy+.15, z1+.1)), place(plate(crest(.85), .02, 'Enamel_TealDark', c=.005), (0, fy+.05, z1+.12))]
    B += turn(shell_emblem(.13, 'Gold'), (0, fy+.03, z1+.13)) + [ball(.05, 'Gold', (0, fy+.1, z1+.4), u=10, v=7), lathe('fn', [(0, 0), (.06, 0), (.03, .05), (0, .07)], 'Gold', (0, fy+.1, z1+.33), n=10)]
    # round porthole door: thick teal disc with a glass porthole, brass rim, bolts, three-spoke handle, hinges
    circ = lambda r, n=36: [(r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n)) for i in range(n)]
    door = prism('dr', circ(Rd), .14, 'Enamel_TealDark', (0, fy-.07, zd), bv=.012, holes=[circ(.24, 24)])
    B += [door, lathe_ring('rim', Rd, .045, 'Brass', (0, fy-.14, zd), (90, 0, 0), 40, 8, (1, 1, 1)), lathe_ring('rim2', Rd+.06, .03, 'Gold', (0, fy-.02, zd), (90, 0, 0), 40, 6, (1, 1, 1))]
    B += [ball(.024, 'Brass', (.43*math.cos(2*math.pi*i/12+.26), fy-.145, zd+.43*math.sin(2*math.pi*i/12+.26)), u=8, v=5) for i in range(12)]
    B += [lathe_ring('pr', .26, .04, 'Brass', (0, fy-.15, zd), (90, 0, 0), 28, 8, (1, 1, 1))]
    for q in (90, 210, 330):
        c, s = math.cos(math.radians(q)), math.sin(math.radians(q))
        B += [beam((.29*c, fy-.17, zd+.29*s), (.4*c, fy-.17, zd+.4*s), .04, .04, 'Gold', up=(0, 1, 0)), ball(.04, 'Gold', (.42*c, fy-.17, zd+.42*s), u=10, v=7)]
    for z in (zd-.3, zd+.3): B += [cyl('hg', .04, .16, 'Brass', (-Rd-.06, fy-.07, z), n=12, bv=.006), cb((.16, .03, .06), 'Brass', (-Rd+.04, fy-.13, z), c=.008)]
    # porthole contents: velvet back, three glowing charms
    B += [cyl('vb', .245, .02, 'Velvet_Green', (0, fy-.01, zd), (90, 0, 0), 0, 1, 24)]
    for (x, z), m in zip(((-.1, -.06), (.1, -.06), (0, .1)), GEMS): C += charm(m, .055, (x, fy-.05, zd+z), (0, 0, 0), bail=False)
    S['Glass'] = [cyl('gl', .23, .012, 'Glass', (0, fy-.13, zd), (90, 0, 0), 0, 1, 24)]
    # dial and a red lamp above the door, brass name plate below (blank)
    B += [cyl('dl', .07, .04, 'Brass', (.52, fy-.02, z1-.2), (90, 0, 0), .008, 1, 20), lathe_ring('dr2', .07, .012, 'Gold', (.52, fy-.04, z1-.2), (90, 0, 0), 20, 5, (1, 1, 1)), cb((.012, .01, .05), 'Enamel_TealDark', (.52, fy-.045, z1-.18), c=0)]
    C += [ball(.04, 'Town_CharmRuby', (-.52, fy-.02, z1-.2), u=10, v=7)]; B += [lathe_ring('lr', .045, .012, 'Brass', (-.52, fy-.01, z1-.2), (90, 0, 0), 14, 5, (1, 1, 1))]
    B += [plate(rr(.4, .1, .03), .02, 'Brass', (0, fy, z0+.13), c=.005)]
    S['Vault'] = B; S['Charms'] = C
    return S

# ------------------------------------------------------------------------------------------------ Pebble's burrow sign
def paw(k=1.0, m='Pink'):
    """Mole paw print in the XZ plane, facing -Y: broad palm pad, five toes with claw ticks."""
    P = [place(plate([(.1*math.cos(2*math.pi*i/16), .075*math.sin(2*math.pi*i/16)) for i in range(16)], .006, m, c=.002, side=True), (0, 0, 0))]
    for i in range(5):
        a = math.radians(150-30*i); x, z = .14*math.cos(a), .02+.11*math.sin(a)
        P.append(place(plate([(.032*math.cos(2*math.pi*j/10), .04*math.sin(2*math.pi*j/10)) for j in range(10)], .006, m, c=.002), (x, 0, z), (0, -math.degrees(a)+90, 0)))
        P.append(place(plate([(-.012, 0), (.012, 0), (0, .05)], .006, m, c=.002), (x*1.36, 0, z*1.3+.012), (0, -math.degrees(a)+90, 0)))
    return turn(P, scale=(k, 1, k))

def pebble_sign():
    S = {}; B = []
    # rough post with a slanted top
    B += [cb((.12, .1, 1.42), 'Town_TimberDark', (0, .05, .71), (0, 1.5, 0), c=.02)]
    B += [place(plate([(-.06, 0), (.06, 0), (.06, .04), (-.06, .07)], .1, 'Town_TimberDark', c=.01, back=True), (0, .1, 1.42))]
    # three hand-cut planks, slightly skew, nailed on; the bottom one is an arrow pointing to the burrow
    planks = [((1.0, .25), 1.2, 2.0, 'Town_PlankWarm', None), ((.92, .2), .97, -1.5, 'Town_Plank', None), (None, .76, 1.0, 'Town_Timber', 'arrow')]
    for size, z, rot, m, kind in planks:
        if kind == 'arrow':
            o = place(slab([(-.46, -.09), (.3, -.09), (.3, -.13), (.48, 0), (.3, .13), (.3, .09), (-.46, .09)], .045, m, c=.012), (.02, -.0225, z), (0, rot, 0))
        else:
            o = cb((size[0], .045, size[1]), m, (0, -.0225, z), (0, rot, 0), c=.015)
        B.append(o)
        xs = (-.4, .4) if kind != 'arrow' else (-.38, .2)
        B += [ball(.013, 'Town_Iron', (x, -.047, z+R(-.02, .02)), (1, .5, 1), 6, 4) for x in xs]
    t = text("PEBBLE'S", .15, .014, 'Town_White', (0, -.045, 1.2), (0, 2.0, 0), bv=.003)
    k = min(1.0, .86/width(t)); t.data.transform(Matrix.Translation((0, 0, -1.2))); t.data.transform(Matrix.Diagonal((k, 1, k, 1))); t.data.transform(Matrix.Translation((0, 0, 1.2)))
    B.append(t)
    B += turn(paw(.9), (-.18, -.046, .9), (0, -8, 0))
    B += [text('SHOP', .07, .01, 'Town_Lemon', (.0, -.045, .76), (0, 1.0, 0), bv=.002)]
    # dug-earth mound at the foot with a few pebbles
    B += [lathe('md', [(0, .09), (.12, .08), (.24, .03), (.3, 0)], 'Loam', (0, .05, 0), n=14, angle=60, scale=(1, .8, 1))]
    for x, y, r_, m in ((-.28, -.12, .05, 'Rock_Beach'), (.22, -.16, .04, 'Rock_Dark'), (.3, .02, .035, 'Rock_Beach'), (-.16, -.2, .03, 'Town_Rock')):
        B.append(rock(r_, m, seed=int(x*100), sq=.6, sub=1, loc=(x, y, 0)))
    S['Sign'] = B
    return S

# ------------------------------------------------------------------------------------------------ contact sheet
ORDER = ('market_stall', 'museum_wing', 'forge_chimney', 'forge_bellows', 'charm_case', 'charm_cabinet', 'charm_vault', 'pebble_sign')
def sheet(cols=4, k=2):
    """Tile the per-model previews (half size) into art/previews/Town/_projects.png, in ORDER, left to right, top to bottom."""
    import numpy as np
    ims = []
    for n in ORDER:
        p = os.path.join(PREV, 'Town', n+'.png')
        if not os.path.exists(p): print('SHEET missing', n); return
        im = bpy.data.images.load(p); w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); ims.append(a.reshape(h, w, 4)[::k, ::k])
    h, w = ims[0].shape[:2]; rows = (len(ims)+cols-1)//cols; out = np.ones((h*rows, w*cols, 4), np.float32)
    for i, a in enumerate(ims):
        r = rows-1-i//cols; out[r*h:(r+1)*h, (i % cols)*w:(i % cols+1)*w] = a
    img = bpy.data.images.new('sheet', w*cols, h*rows, alpha=True); img.pixels.foreach_set(out.ravel())
    img.filepath_raw = os.path.join(PREV, 'Town', '_projects.png'); img.file_format = 'PNG'; img.save(); print('SHEET', img.filepath_raw)

if __name__ == '__main__':
    make('market_stall', 'Town', market_stall)
    make('museum_wing', 'Town', museum_wing, ao=.8)
    make('forge_chimney', 'Town', forge_chimney, view=(1.0, -1.45, .5), lookf=.45)
    make('forge_bellows', 'Town', forge_bellows, lens=50)
    make('charm_case', 'Town', charm_case, lens=50)
    make('charm_cabinet', 'Town', charm_cabinet, lens=50)
    make('charm_vault', 'Town', charm_vault, lens=50)
    make('pebble_sign', 'Town', pebble_sign, lens=50)
    if not names() or '_sheet' in names(): sheet()
