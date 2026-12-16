"""Burrowbay boardwalk shops. Run: blender -b --factory-startup -P art/blender/town_shops.py [-- name ...]"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from town_kit import *

def porch(w, d, z, y0, y1, mats=PLANKS, posts='Town_Timber', along='x'):
    """Raised plank deck covering y0..y1, top at z, on short posts."""
    P = deck(w, y1-y0, z, mats, along=along, loc=(0, (y0+y1)/2, 0))
    P.append(cb((w+.04, y1-y0+.04, .12), 'Town_TimberDark', (0, (y0+y1)/2, z-.12), c=.02, hide='+z'))
    nx = max(2, round(w/1.6)+1)
    for i in range(nx):
        for y in (y0+.15, y1-.15): P.append(cb((.18, .18, z-.12), posts, (-w/2+.15+(w-.3)*i/(nx-1), y, (z-.12)/2), c=.02))
    return P

def steps(w, n, rise, run, m=PLANKS, loc=(0,0,0)):
    P = []
    for i in range(n):
        z = rise*(n-i); P += deck(w, run, z, m, board=run, along='x', loc=(0, -run*(i+.5), 0)); P.append(cb((w, run, z-.06), 'Town_TimberDark', (0, -run*(i+.5), (z-.06)/2), c=.015, hide='-z'))
    return turn(P, loc)

def scallop_shell(r, d, mats, n=9, loc=(0,0,0), rot=(0,0,0)):
    """Big fan shell sign standing on its hinge: alternating ribs bulge forward."""
    P = []; spread = 150
    for i in range(n):
        a0 = math.radians(90-spread/2+spread*i/n); a1 = math.radians(90-spread/2+spread*(i+1)/n); am = (a0+a1)/2
        pts = [(0, 0)] + [((r*.98)*math.cos(a0+(a1-a0)*k/6), (r*.98)*math.sin(a0+(a1-a0)*k/6)+r*.06*math.sin(math.pi*k/6)) for k in range(7)]
        bulge = .10+.16*math.sin(math.pi*(i+.5)/n)
        P.append(plate(pts, d+bulge, mats[i % len(mats)], c=.05))
        P.append(plate([(0, 0), (r*.97*math.cos(am-.012), r*.97*math.sin(am-.012)), (r*.97*math.cos(am+.012), r*.97*math.sin(am+.012))], d+bulge+.03, 'Town_White', c=.01))
    P += [plate([(-r*.32, -.02), (r*.32, -.02), (r*.22, r*.22), (-r*.22, r*.22)], d+.2, mats[0], (0, 0, -r*.06), c=.04)]
    return turn(P, loc, rot)

# ------------------------------------------------------------------------------------------------ Marge's Shell & Sell
def shop_sell():
    W, D, H, Z = 5.4, 3.8, 2.8, .35; yb = .6                  # body centred at y=yb, porch in front
    S = {}; B = []
    B += porch(6.0, 5.0, Z, -2.5, 2.5)
    win = (0.55, 1.0, 2.7, 1.25); dr = (-1.85, 0, 1.0, 2.15)
    body = shack(W, D, H, 'Town_Seafoam', 'Town_White', 'Town_Cream', {'front': [win, dr], 'right': [(0, 1.1, 1.2, 1.0)], 'left': [(.4, 1.1, 1.0, 1.0)]}, Z, alt=None)
    B += turn(body, (0, yb, 0))
    fy = yb-D/2                                               # front face y
    # roof (ridge front-to-back) and gable
    B += roof(W, D, 1.6, 'Town_Berry', over=.4, rows=7, alt='Town_BerryDeep', loc=(0, yb, Z+H))
    B += [gable_end(W-.1, 1.55, 'Town_White', (0, fy-.01, Z+H), d=.08), gable_end(W-.1, 1.55, 'Town_White', (0, yb+D/2+.01, Z+H), (0, 0, 180), d=.08)]
    B += [cb((W-.4, .04, .05), 'Town_Seafoam', (0, fy-.1, Z+H+.12+i*.28), c=.01) for i in range(0)]
    # counter window: frame, deep counter ledge, shutters propped up as awning
    B += frame(2.7, 1.25, .12, .12, 'Town_White', (.55, fy, Z+1.0))
    B += [cb((3.1, .75, .09), 'Town_PlankWarm', (.55, fy-.18, Z+.97), c=.025), cb((2.9, .1, .9), 'Town_SeafoamDeep', (.55, fy-.08, Z+.48), c=.02)]
    for x in (-.65, 1.75): B.append(cb((.1, .5, .12), 'Town_White', (x, fy-.25, Z+.86), (0, 0, 0), .02))
    B += awning(3.3, 1.25, .55, ('Town_Sunset', 'Town_White'), (.55, fy-.06, Z+2.75), n=8)
    # inside: back shelves with jars and shells, a lamp
    for z in (1.35, 1.85):
        B.append(cb((2.6, .35, .05), 'Town_Timber', (.55, yb+D/2-.35, Z+z), c=.01))
        for i in range(7):
            x = -.6+i*.38; m = random.choice(('Town_Glass', 'Town_Sky', 'Shell_Pink', 'Town_Lemon'))
            B.append(cyl('j', .08, .2+R(0, .1), m, (x, yb+D/2-.33, Z+z+.13), n=8, bv=0))
    B.append(cb((3.2, .9, .9), 'Town_Timber', (.55, fy+.7, Z+.45), c=.02))
    B += shell_pile(.9, .5, .18, (.0, fy+.72, Z+.9), 30) + shell_pile(.7, .5, .14, (1.2, fy+.72, Z+.9), 22)
    # door + porthole
    B += door(1.0, 2.15, 'Town_Sky', (-1.85, fy, Z))
    # side windows
    B += window(1.2, 1.0, 'Town_White', (W/2, yb, Z+1.1), (0, 0, 90), shutters='Town_Sunset', box='Town_Berry')
    B += window(1.0, 1.0, 'Town_White', (-W/2, yb+.4, Z+1.1), (0, 0, -90), shutters='Town_Sky')
    # counter top: platform scale, ledger, shell bins
    sc = [cb((.42, .32, .1), 'Town_Red', (0, 0, .05), c=.03), cyl('sp', .03, .3, 'Steel', (0, .08, .25), n=8), cyl('sd', .17, .06, 'Town_White', (0, .08, .52), (90, 0, 0), .01, 1, 20),
          lathe_ring('sr', .17, .025, 'Brass', (0, .08, .52), (90, 0, 0), 24, 6, (1, 1, 1)), cb((.012, .01, .13), 'Town_Red', (.03, .04, .55), (0, -30, 0), .002),
          lathe('pan', [(0, .1), (.22, .1), (.26, .16), (.27, .17), (0, .13)], 'Brass', (0, 0, 0), n=20), cyl('pc', .02, .08, 'Steel', (0, 0, .08), n=6, bv=0)]
    B += turn(sc, (1.35, fy-.2, Z+1.02))
    B += turn(shell_pile(.4, .4, .12, n=18), (1.35, fy-.2, Z+1.19))
    B += [cb((.3, .22, .04), 'Town_Navy', (-.25, fy-.22, Z+1.03), (0, 0, 12), .01), cb((.28, .2, .03), 'Paper', (-.25, fy-.22, Z+1.06), (0, 0, 12), .005)]
    B += turn(lantern(), (2.0, fy-.6, Z+2.05)) + [cb((.04, .5, .04), 'Town_Iron', (2.0, fy-.35, Z+2.4), c=.005)]
    # porch bins of shells and a barrel
    for i, (x, y, rz) in enumerate(((-.3, -2.0, 4), (.55, -2.05, -6), (1.45, -1.95, 9))):
        B += crate(.75, .55, .42, loc=(x, y, Z), rz=rz); B += turn(shell_pile(.66, .46, .16, n=26, mats=(SHELLS[i:]+SHELLS[:i])[:3]), (x, y, Z+.36), (0, 0, rz))
        B += turn([plate(rr(.36, .16, .04), .02, 'Town_White', c=.005), text(('$1', '$2', '$5')[i], .1, .012, 'Town_Navy', (0, -.02, 0), bv=.002, bres=0)], (x, y-.29, Z+.3), (0, 0, rz))
    B += barrel(loc=(2.6, -1.9, Z)) + turn(shell_pile(.5, .5, .1, n=12), (2.6, -1.9, Z+.88))
    B += steps(1.4, 2, Z/2*.99, .32, loc=(-1.85, -2.5, 0))
    # roof-top shell sign + banner
    S['Sign'] = scallop_shell(1.25, .12, ('Coral_Orange', 'Shell_Pink', 'Town_Sunset', 'Town_Cream'), 9, (0, fy-.3, Z+H+1.15))
    S['Sign'] += [cb((.25, .35, 1.4), 'Town_Timber', (0, fy-.05, Z+H+.8), c=.03)]
    t = text('SHELL & SELL', .42, .1, 'Town_Navy', (0, fy-.62, Z+H+.62), bv=.012)
    S['Sign'] += [t] + sign_board(width(t)+.6, .72, 'Town_Lemon', 'Town_White', (0, fy-.48, Z+H+.62), d=.12)
    S['Sign'] += turn([text("MARGE'S", .2, .05, 'Town_White', (0, -.01, 0), bv=.006, bres=0), plate(rr(1.25, .32, .1), .04, 'Town_Berry', (0, .03, 0), c=.01, back=True)], (0, fy-.63, Z+H+1.13), (0, 0, 0))
    # hanging net with starfish on the right side, a bunting run along the eave
    S['Body'] = B
    S['Deco'] = bunting((-W/2-.1, fy-.35, Z+H+.05), (W/2+.1, fy-.35, Z+H+.05), .3, ('Town_Sky', 'Town_Lemon', 'Town_Berry', 'Town_White', 'Town_Seafoam'))
    for i, (y, z) in enumerate(((-.2, 1.6), (.7, 1.25), (1.4, 1.75))):
        st = slab([(.16*math.cos(math.radians(90+36*k))*(1 if k % 2 == 0 else .45), .16*math.sin(math.radians(90+36*k))*(1 if k % 2 == 0 else .45)) for k in range(10)], .05, ('Coral_Orange', 'Town_Sunset', 'Town_Berry')[i], c=.015)
        S['Deco'].append(place(st, (W/2+.09, yb-D/2+y+.8, Z+z+.4), (0, 0, 90)))
    S['Deco'] += [place(slab(rect(.03, 1.0, 0, 0), .02, 'Town_Rope', c=.005), (W/2+.07, yb-1.2+.4*k, Z+2.0), (0, 0, 90)) for k in range(5)]
    S['Deco'] += [place(slab(rect(1.7, .02, 0, 0), .02, 'Town_Rope', c=.005), (W/2+.07, yb-.4, Z+1.6+.25*k), (0, 0, 90)) for k in range(4)]
    return S

def chalkboard():
    S = {}; F = []; H = 1.2; w = .72; tilt = 12
    def leafT(P, s):
        for o in P: xform(o, (0, 0, -H)); xform(o, rot=(s*tilt, 0, 0)); xform(o, (0, 0, H*math.cos(math.radians(tilt))))
        return P
    for s in (-1, 1):                       # A-frame: front leaf (-Y) holds the Board, back leaf has its own chalk face
        leaf = [cb((.06, .05, H), 'Town_Timber', (x, 0, H/2), c=.012) for x in (-w/2, w/2)] + [cb((w+.06, .05, .07), 'Town_Timber', (0, 0, .2), c=.012)]
        leaf += [cb((w+.1, .07, .2), 'Town_Berry', (0, 0, H-.1), c=.02)]
        if s > 0: leaf += [cb((w-.06, .03, H-.46), 'Town_Chalk', (0, .03, .24+(H-.46)/2), c=.005)]
        if s < 0: leaf += [text('HOT PICKS', .1, .015, 'Town_White', (0, -.035, H-.1), bv=.003, bres=0), cb((w+.06, .1, .04), 'Town_Timber', (0, -.06, .25), c=.008)] + \
            [cyl('ch', .011, .08, c_, (-.15+i*.12, -.08, .285), (0, 90, 0), .002, 1, 6) for i, c_ in enumerate(('Town_White', 'Town_Lemon', 'Pink'))]
        F += leafT(leaf, s)
    F += [cyl('hg', .02, .12, 'Town_Iron', (x, 0, H*math.cos(math.radians(tilt))-.02), (90, 0, 0), .002, 1, 8) for x in (-.25, .25)]
    S['Frame'] = F
    b = leafT([cb((w-.06, .03, H-.46), 'Town_Chalk', (0, -.03, .24+(H-.46)/2), c=.006, cell=0)], -1)[0]
    mn, mx = bounds([b]); set_origin(b, (mn+mx)/2); plane_uv(b)
    S['Board'] = [b]
    return S

# ------------------------------------------------------------------------------------------------ Dex's Gearworks
def tool_silhouettes(w, h, loc, rot=(0,0,0)):
    """Pegboard with hanging tools, facing -Y."""
    P = [cb((w, .04, h), 'Town_Cream', (0, 0, h/2), c=.01, hide='+y')]
    for i in range(int(w/.2)):
        for j in range(int(h/.2)): P.append(disc(.014, .004, 'Town_Interior', (-w/2+.1+i*.2, -.02, .1+j*.2), n=4, c=0, side=False))
    T = []
    def wrench(L, x, z, m='Steel'): return [place(slab(rect(.05, L, 0, 0), .025, m, c=.006), (x, 0, z)), place(slab([(.06*math.cos(a), .06*math.sin(a)) for a in [math.radians(40+k*35) for k in range(9)]], .025, m, c=.006), (x, 0, z+L/2+.02))]
    def hammer(x, z): return [place(slab(rect(.045, .38, 0, 0), .03, 'Town_Timber', c=.008), (x, 0, z)), place(slab(rect(.2, .07, 0, 0), .05, 'Town_Iron', c=.012), (x, 0, z+.2))]
    def saw(x, z): return [place(slab([(-.06, -.25), (.06, -.25), (.1, .25), (-.1, .25)], .01, 'Steel', c=.003), (x, 0, z)), place(slab(rr(.12, .14, .04), .04, 'Town_Red', c=.01), (x, 0, z+.31))]
    def driver(x, z, m): return [pole((x, -.03, z-.05), (x, -.03, z+.13), .025, m, 8), pole((x, -.03, z-.25), (x, -.03, z-.05), .007, 'Steel', 5)]
    T += wrench(.34, -w/2+.3, h*.55) + wrench(.28, -w/2+.5, h*.58, 'Town_Zinc') + wrench(.22, -w/2+.68, h*.6) + hammer(-.1, h*.5) + saw(.3, h*.5)
    T += driver(.6, h*.75, 'Town_Lemon') + driver(.7, h*.75, 'Town_Red') + driver(.8, h*.75, 'Town_Sky') + hammer(1.05, h*.45)
    T += [place(slab(gear_outline(.16, 10), .03, 'Brass', c=.006), (-.55, 0, h*.22)), place(slab(gear_outline(.11, 8), .03, 'Copper', c=.006), (-.3, 0, h*.18))]
    for o in T: xform(o, (0, -.06, 0))
    return turn(P+T, loc, rot)

def shop_gear():
    W, D, H, Z, yb = 6.2, 4.4, 3.2, .35, .7; S = {}; B = []; fy = yb-D/2
    B += porch(7.0, 6.0, Z, -3.0, 3.0)
    win = (.7, .95, 3.4, 1.55); dr = (-2.25, 0, 1.1, 2.3)
    B += turn(shack(W, D, H, 'Town_Sky', 'Town_Navy', 'Town_Cream', {'front': [win, dr], 'right': [(-.4, 1.0, 1.2, 1.1)]}, Z, alt=None), (0, yb, 0))
    # mono-pitch corrugated roof: high at the front
    rise = .8; ang = math.degrees(math.atan2(rise, D)); Lr = math.hypot(rise, D)+1.0
    B += corrugated(W+.7, Lr, 'Town_Corrugated', loc=(0, yb, Z+H+rise/2+.12), rot=(-ang, 0, 0))
    for sx in (-1, 1):
        lo, hi = (.04, rise+.04)[::sx]   # both high at the front, under the roof
        B.append(place(plate([(-D/2, 0), (D/2, 0), (D/2, lo), (-D/2, hi)], .08, 'Town_Navy', c=.02), (sx*W/2, yb, Z+H), (0, 0, 90*sx)))
    for i in range(6): x = -W/2+.3+(W-.6)*i/5; B.append(beam((x, yb+D/2+.3, Z+H+.1-.15), (x, fy-.45, Z+H+rise+.25-.15), .1, .16, 'Town_TimberDark'))
    B.append(cb((W+.3, .14, .32), 'Town_Navy', (0, fy-.05, Z+H+rise-.05), c=.03))
    # service window: frame, steel counter, rolled shutter
    B += frame(3.4, 1.55, .12, .12, 'Town_Lemon', (.7, fy, Z+.95))
    B += [cb((3.8, .8, .08), 'Steel', (.7, fy-.15, Z+.92), c=.02), cb((3.6, .1, .88), 'Town_Navy', (.7, fy-.06, Z+.44), c=.02)]
    B += [cyl('roll', .16, 3.6, 'Town_Lemon', (.7, fy-.2, Z+2.72), (0, 90, 0), .01, 1, 16)] + [cyl('rb', .165, .1, 'Town_Navy', (.7+x, fy-.2, Z+2.72), (0, 90, 0), .01, 1, 16) for x in (-1.2, 0, 1.2)]
    for x in (-1.0, 2.4): B += [cb((.08, .5, .08), 'Town_Iron', (x, fy-.28, Z+.78), (0, 0, 0), .01)]
    # inside: pegboard, workbench with vise, lamp
    B += tool_silhouettes(3.2, 1.6, (.7, yb+D/2-.17, Z+.9))
    B += [cb((3.4, .7, .1), 'Town_Timber', (.7, yb+D/2-.55, Z+.9), c=.02), cb((3.2, .6, .8), 'Town_TimberDark', (.7, yb+D/2-.55, Z+.45), c=.02)]
    B += [cb((.25, .15, .14), 'Town_Red', (-.4, yb+D/2-.5, Z+1.02), c=.02), cyl('vs', .02, .3, 'Steel', (-.4, yb+D/2-.65, Z+1.02), (90, 0, 0), 0, 1, 6)]
    B += [pole((.7, yb+.6, Z+H), (.7, yb+.6, Z+2.4), .01, 'Town_Iron', 5), lathe('sh', [(.05, .0), (.3, -.18), (.28, -.2), (0, -.05)], 'Town_Lemon', (.7, yb+.6, Z+2.4), n=14), ball(.1, 'Town_Bulb', (.7, yb+.6, Z+2.27), u=8, v=6)]
    # counter clutter: gears, oil can, a little robot head
    B += [place(slab(gear_outline(.18, 10), .06, 'Brass', c=.01), (-.4, fy-.3, Z+.96), (90, 0, 20)), place(slab(gear_outline(.12, 8), .06, 'Copper', c=.01), (-.1, fy-.25, Z+.96), (90, 0, -10))]
    B += [lathe('oil', [(0, 0), (.09, 0), (.1, .08), (.07, .16), (.02, .2), (0, .2)], 'Town_Red', (1.9, fy-.3, Z+.96), n=12), pole((1.95, fy-.3, Z+1.12), (2.1, fy-.36, Z+1.26), .01, 'Brass', 5)]
    B += [cb((.26, .22, .22), 'Town_Zinc', (1.2, fy-.25, Z+1.07), c=.04), ball(.035, 'Town_Bulb', (1.15, fy-.37, Z+1.1), u=8, v=6), ball(.035, 'Town_Bulb', (1.25, fy-.37, Z+1.1), u=8, v=6), pole((1.2, fy-.25, Z+1.18), (1.2, fy-.25, Z+1.38), .008, 'Town_Iron', 4), ball(.03, 'Town_Red', (1.2, fy-.25, Z+1.39), u=8, v=6)]
    B += door(1.1, 2.3, 'Town_Lemon', (-2.25, fy, Z), trim='Town_Navy', knob='Steel')
    B += window(1.2, 1.1, 'Town_Lemon', (W/2, yb-.4, Z+1.0), (0, 0, 90), panes=(3, 2), box='Town_Navy')
    # side pipes, valve wheel and gauge
    px = -W/2-.12; P = [tube('p1', [(px, yb-1.6, Z), (px, yb-1.6, Z+2.2), (px, yb-1.2, Z+2.6), (px, yb+1.5, Z+2.6), (px, yb+1.5, Z+H+1.6)], .07, 'Copper', 12, smooth_pts=2),
         tube('p2', [(px-.05, yb-.6, Z), (px-.05, yb-.6, Z+1.4), (px-.05, yb+.4, Z+1.4), (px-.05, yb+.4, Z+.3), (px+.1, yb+.4, Z+.2)], .05, 'Brass', 10, smooth_pts=2)]
    for y, z in ((yb-1.6, Z+.6), (yb-1.6, Z+1.8), (yb+1.5, Z+2.0)): P.append(cyl('fl', .11, .07, 'Town_Iron', (px, y, z), n=12, bv=.005))
    P += life_ring(.16, (px-.22, yb-.1, Z+1.4), (90, 0, 90), a='Town_Red', b='Town_Red') + [pole((px-.05, yb-.1, Z+1.4), (px-.22, yb-.1, Z+1.4), .02, 'Steel', 6)]
    P += [cyl('gg', .16, .08, 'Brass', (px-.1, yb-1.6, Z+1.2), (0, 90, 0), .01, 1, 16), cyl('gf', .13, .02, 'Town_White', (px-.15, yb-1.6, Z+1.2), (0, 90, 0), 0, 1, 16), cb((.01, .015, .11), 'Town_Red', (px-.165, yb-1.6, Z+1.23), (30, 0, 0), .002)]
    B += P
    # chimney stack with smoke
    cx, cy = 2.2, yb+1.2; ztop = Z+H+.3
    S['Chimney'] = [cyl('ch', .22, 2.6, 'Town_Iron', (cx, cy, ztop+.9), n=14, bv=.01), cyl('cr', .26, .1, 'Town_Rust', (cx, cy, ztop+.6), n=14, bv=.01), cyl('cr2', .26, .1, 'Town_Rust', (cx, cy, ztop+1.6), n=14, bv=.01),
                    lathe('cc', [(.0, .3), (.42, 0), (.38, -.04), (0, .24)], 'Town_Iron', (cx, cy, ztop+2.45), n=14), cyl('cp', .02, .2, 'Town_Iron', (cx, cy, ztop+2.3), n=4, bv=0)]
    S['Smoke'] = smoke((cx, cy, ztop+2.55), 5, .9)
    # big gear sign on the roof edge
    g = slab(gear_outline(1.15, 14, .26), .22, 'Town_Lemon', c=.04); h = slab([(.42*math.cos(a), .42*math.sin(a)) for a in [2*math.pi*i/20 for i in range(20)]], .26, 'Town_Navy', c=.03)
    spokes = [place(slab(rect(.12, 1.5, 0, 0), .24, 'Town_Lemon', c=.03), rot=(0, a, 0)) for a in (0, 60, 120)]
    gz = Z+H+rise+1.35; S['Sign'] = turn([g, h]+spokes+[place(slab(gear_outline(.5, 9, .12), .2, 'Town_Sunset', c=.03), (.95, -.08, -.35))], (-.9, fy-.15, gz))
    t = text('GEARWORKS', .46, .1, 'Town_White', (.35, fy-.35, Z+H+.55), bv=.012); S['Sign'] += [t] + sign_board(width(t)+.6, .75, 'Town_Navy', 'Town_Lemon', (.35, fy-.2, Z+H+.55), d=.15)
    S['Sign'] += turn([text("DEX'S", .2, .05, 'Town_Navy', (0, -.01, 0), bv=.006, bres=0), plate(rr(.9, .32, .1), .04, 'Town_White', (0, .03, 0), c=.01, back=True)], (.35+width(t)/2-.2, fy-.38, Z+H+1.05), (0, 0, -6))
    S['Sign'] += [cb((.1, .1, 1.4), 'Town_Iron', (-.9, fy-.04, Z+H+rise+.2), c=.02)]
    # yard clutter
    B += crate(.6, .6, .5, 'Town_Sky', loc=(2.7, -2.4, Z), rz=12, open_top=False) + [cb((.7, .4, .35), 'Town_Red', (-.5, -2.5, Z+.175), (0, 0, -8), .04), cb((.5, .1, .06), 'Steel', (-.5, -2.5, Z+.4), (0, 0, -8), .02)]
    B += [place(slab(gear_outline(.45, 12, .1), .1, 'Town_Rust', c=.02), (3.0, fy+.3, Z+.45), (0, 0, 90))]
    B += barrel(.28, .8, 'Town_Navy', loc=(2.6, -1.8, Z))
    S['Body'] = B
    S['Deco'] = bulbs((-W/2, fy-.45, Z+H+.05), (W/2, fy-.45, Z+H+.05), .25, 10)
    return S

# ------------------------------------------------------------------------------------------------ Juni's Ember & Anvil
def anvil(k=1.0):
    P = [cyl('st', .32, .55, 'Town_Timber', (0, 0, .275), n=14, bv=.02), lathe_ring('sb', .325, .02, 'Town_Iron', (0, 0, .45), (0, 0, 0), 16, 4, (1, 1, 1))]
    prof = [(-.28, 0), (.22, 0), (.18, .06), (.14, .16), (.24, .2), (.24, .3), (-.16, .3), (-.42, .28), (-.5, .26), (-.3, .2), (-.18, .16), (-.22, .06)]
    P += [place(slab(prof, .18, 'Town_Iron', c=.025), (0, 0, .55)), cb((.36, .3, .08), 'Town_Iron', (-.03, 0, .59), c=.02)]
    return turn(P, scale=(k, k, k))

def shop_forge():
    W, D, H, Z, yb = 5.6, 3.8, 3.0, .3, 1.0; S = {}; B = []; fy = yb-D/2
    B += porch(7.0, 6.0-(yb+D/2-3)*0, Z, -3.0, 3.0, mats=('Town_Stone', 'Town_StoneDark', 'Town_Stone'), along='y')
    win = (-1.4, 1.0, 1.4, 1.1); dr = (.6, 0, 1.5, 2.3)
    B += turn(shack(W, D, H, 'Town_Cream', 'Town_TimberDark', 'Town_Cream', {'front': [win, dr], 'left': [(0, 1.0, 1.2, 1.1)]}, Z), (0, yb, 0))
    for sx, sy, rz in SIDES.values():      # stone skirt to 1.2 m
        L = W if sx == 0 else D; off = (D if sx == 0 else W)/2; hs = [win, dr] if (sx, sy) == (0, -1) else ([(0, 1.0, 1.2, 1.1)] if sx == -1 else [])
        st = stones(L+.12, 1.0, holes=[(cx, cz, hw+.1, hh) for cx, cz, hw, hh in hs]); 
        for o in st: xform(o, (0, -off-.05, Z)); xform(o, (0, 0, 0), (0, 0, rz)); xform(o, (0, yb, 0))
        B += st
    for x in (-2.6, -.4, 2.6):  # half-timber posts and braces
        B.append(cb((.16, .06, H-1.0), 'Town_TimberDark', (x, fy-.08, Z+1.0+(H-1.0)/2), c=.015))
    B += roof(W, D, 1.4, 'Town_RoofPlum', over=.4, rows=6, alt='Town_Navy', loc=(0, yb, Z+H), axis='x', ridge='Town_SunsetDeep')
    B += [gable_end(D-.1, 1.35, 'Town_Cream', (sx*(W/2+.01), yb, Z+H), (0, 0, 90*sx), d=.08) for sx in (-1, 1)]
    B += [cb((.04, .12, 1.15), 'Town_TimberDark', (sx*(W/2+.1), yb, Z+H+.6), c=.01) for sx in (-1, 1)]
    B += window(1.4, 1.1, 'Town_TimberDark', (-1.4, fy, Z+1.0), panes=(2, 2), glass='Town_GlassDark', box='Town_SunsetDeep')
    B += door(1.5, 2.3, 'Town_SunsetDeep', (.6, fy, Z), trim='Town_TimberDark', knob='Town_Iron', port=False)
    B += awning(4.2, 1.7, .6, ('Town_SunsetDeep', 'Town_Lemon'), (-.6, fy-.06, Z+H-.05), n=9)
    # furnace: stone mass, arched glowing mouth, brick chimney
    fx, fyc = 2.45, -1.75; fw, fd, fh = 1.9, 1.5, 1.55
    F = [cb((fw, fd, fh), 'Town_StoneDark', (fx, fyc, Z+fh/2), c=.08, seg=2)]
    F += stones(fw+.06, fh, (fx, fyc-fd/2, Z), mats=('Town_Stone', 'Town_StoneDark', 'Town_Brick'), row=.3, holes=[(0, .35, .95, 1.0)])
    for sx in (-1, 1): F += turn(stones(fd, fh, mats=('Town_Stone', 'Town_StoneDark'), row=.3), (fx+sx*fw/2, fyc, Z), (0, 0, 90*sx))
    arch = [(-.42, 0), (.42, 0)] + [(.42*math.cos(math.pi*k/10), .55+.42*math.sin(math.pi*k/10)) for k in range(11)]
    F += [place(plate(arch, .02, 'Town_Soot', c=.005), (fx, fyc-fd/2-.11, Z+.35))]
    F += [place(plate([(x*1.18, z*1.12) for x, z in arch], .06, 'Town_Brick', c=.02), (fx, fyc-fd/2-.1, Z+.32))]
    F += [cb((2.1, .5, .16), 'Town_Stone', (fx, fyc-fd/2-.1, Z+.24), c=.04)]   # hearth ledge
    S['Glow'] = [place(plate(arch, .02, 'Town_Ember', c=.005), (fx, fyc-fd/2-.06, Z+.35), scale=(.86, 1, .86))] + \
        [ball(R(.07, .12), random.choice(('Town_Ember', 'Town_EmberHot')), (fx+R(-.3, .3), fyc-fd/2-.15, Z+.4+R(0, .1)), (1, 1, .7), 8, 6) for i in range(7)] + \
        [ball(.11, 'Town_EmberHot', (fx, fyc-fd/2-.12, Z+.62), (2.6, .5, 1.8), 10, 6)]
    F += [cb((.9, .9, 5.2), 'Town_Brick', (fx, fyc+.3, Z+fh+2.6), c=.05)] + [cb((1.0, 1.0, .16), 'Town_StoneDark', (fx, fyc+.3, Z+fh+z), c=.04) for z in (1.4, 5.2)]
    F += [cb((1.1, 1.1, .1), 'Town_Soot', (fx, fyc+.3, Z+fh+5.32), c=.03)]
    for i in range(int(5.0/.26)):  # brick courses
        z = Z+fh+.13+i*.26
        for s in (-1, 1): F.append(cb((.92, .02, .03), 'Town_StoneDark', (fx, fyc+.3+s*.455, z), c=0, cell=0))
    B += F
    S['Smoke'] = smoke((fx, fyc+.3, Z+fh+5.4), 6, 1.1)
    # bellows on the left of the furnace
    bel = [slab([(-.0, -.22), (.75, -.1), (.75, .1), (0, .22)], .08, 'Town_Timber', c=.02), slab([(-.0, -.22), (.75, -.1), (.75, .1), (0, .22)], .08, 'Leather', c=.02)]
    xform(bel[0], (0, 0, .12)); xform(bel[0], rot=(-90, 0, 0)); xform(bel[1], (0, 0, -.12)); xform(bel[1], rot=(-90, 0, 0))
    bel += [lathe('bl', [(.02, 0), (.2, .1), (.22, .2), (.2, .3), (.05, .42), (0, .42)], 'LeatherTan', (0, 0, -.05), (0, 90, 0), 12, scale=(1, 1, 1)), pole((.75, 0, 0), (1.0, 0, 0), .04, 'Brass', 8), pole((-.0, 0, .14), (-.5, 0, .3), .025, 'Town_Timber', 6)]
    B += turn(bel, (fx-fw/2-.95, fyc, Z+.75), (0, -12, 0))
    B += [cb((.3, .3, .6), 'Town_Timber', (fx-fw/2-.6, fyc, Z+.3), c=.02)]
    B += turn(anvil(), (.0, -1.9, Z), (0, 0, 20))
    B += barrel(.34, .75, 'Town_Timber', loc=(-1.1, -2.3, Z)) + [cyl('wt', .3, .02, 'Water_Sea', (-1.1, -2.3, Z+.7), n=16, bv=0)]
    # tongs, hammers on a rack; ingot stack
    B += [cb((1.4, .1, .1), 'Town_TimberDark', (-1.3, fy-.06, Z+2.1), c=.02)] + [pole((-1.8+i*.25, fy-.15, Z+2.05), (-1.8+i*.25+.03, fy-.15, Z+1.4), .018, 'Town_Iron', 5) for i in range(5)]
    for i in range(6): B.append(cb((.24, .1, .07), ('Brass', 'Copper', 'Steel', 'Gold')[i % 4], (-2.4+(i % 3)*.26, -1.5, Z+.04+.075*(i//3)), (0, 0, 0), .015))
    # sign: anvil plaque + name
    t = text('EMBER & ANVIL', .38, .09, 'Town_Lemon', (-.4, fy-.3, Z+H+.42), bv=.01); S['Sign'] = [t] + sign_board(width(t)+.6, .66, 'Town_TimberDark', 'Town_SunsetDeep', (-.4, fy-.17, Z+H+.42), d=.14)
    anv = [(-.55, -.3), (.5, -.3), (.35, -.12), (.25, 0), (.55, .1), (.55, .3), (-.3, .3), (-.75, .22), (-.3, .1), (-.35, -.05)]
    fl = [(-.3, .3), (-.25, .62), (-.1, .48), (0, .85), (.12, .5), (.25, .66), (.3, .3)]
    S['Sign'] += [place(plate(anv, .1, 'Town_Iron', c=.02, back=True), (-.4, fy-.17, Z+H+1.22)), place(plate(fl, .08, 'Town_SunsetDeep', c=.02, back=True), (-.4, fy-.14, Z+H+1.22))]
    S['Body'] = B
    return S

# ------------------------------------------------------------------------------------------------ Captain Pike's harbour hut
def ship_wheel(r=.55, m='Town_Timber', hub='Brass'):
    P = [lathe_ring('wr', r, .045, m, (0, 0, 0), (90, 0, 0), 32, 8, (1, 1, 1)), cyl('wh', .12, .12, hub, (0, 0, 0), (90, 0, 0), .01, 1, 16)]
    for i in range(8):
        a = i*math.pi/4; P += [pole((0, 0, 0), (math.cos(a)*(r+.22), 0, math.sin(a)*(r+.22)), .025, m, 6), lathe('hd', [(0, 0), (.035, .02), (.04, .1), (.02, .14), (0, .15)], m, (math.cos(a)*(r+.1), 0, math.sin(a)*(r+.1)), (0, 90-math.degrees(a), 0), 8)]
    return P

def shop_bounty():
    W, D, H, Z, yb = 3.8, 3.2, 2.6, .45, .55; S = {}; B = []; fy = yb-D/2
    B += porch(5.0, 5.0, Z, -2.5, 2.5, mats=('Town_PlankGrey', 'Town_Driftwood', 'Town_PlankGrey'))
    dr = (-.6, 0, 1.0, 2.1); win = (.9, 1.0, .9, .9)
    B += turn(shack(W, D, H, 'Town_Driftwood', 'Town_Navy', 'Town_Cream', {'front': [dr, win], 'right': [(0, 1.0, .9, .9)]}, Z, alt='Town_PlankGrey'), (0, yb, 0))
    B += roof(W, D, 1.35, 'Town_RoofTeal', over=.4, rows=6, alt='Town_Teal', loc=(0, yb, Z+H))
    B += [gable_end(W-.1, 1.3, 'Town_Navy', (0, fy-.01, Z+H), d=.08), gable_end(W-.1, 1.3, 'Town_Navy', (0, yb+D/2+.01, Z+H), (0, 0, 180), d=.08)]
    B += door(1.0, 2.1, 'Town_Red', (-.6, fy, Z), trim='Town_White', knob='Brass')
    B += window(.9, .9, 'Town_White', (.9, fy, Z+1.0), panes=(2, 2), shutters='Town_Navy')
    B += window(.9, .9, 'Town_White', (W/2, yb, Z+1.0), (0, 0, 90), panes=(2, 2))
    # ship wheel on the gable, life ring by the door, anchor
    B += turn(ship_wheel(.5), (0, fy-.12, Z+H+.62))
    B += life_ring(.3, (-1.45, fy-.12, Z+1.5))
    anc = [pole((0, 0, -.5), (0, 0, .45), .045, 'Town_Iron', 8), lathe_ring('ar', .1, .03, 'Town_Iron', (0, 0, .55), (90, 0, 0), 12, 6, (1, 1, 1)), pole((-.25, 0, .3), (.25, 0, .3), .04, 'Town_Iron', 8),
           tube('aa', [(-.42, 0, -.2), (-.3, 0, -.45), (0, 0, -.55), (.3, 0, -.45), (.42, 0, -.2)], .05, 'Town_Iron', 8, smooth_pts=3), place(slab([(-.1, -.05), (.1, -.05), (0, .12)], .06, 'Town_Iron', c=.01), (-.45, 0, -.17), (0, 30, 0)), place(slab([(-.1, -.05), (.1, -.05), (0, .12)], .06, 'Town_Iron', c=.01), (.45, 0, -.17), (0, -30, 0))]
    B += turn(anc, (W/2+.12, yb-.7, Z+1.45), (0, 0, 90))
    # porch: posts with rope rails, coils, lobster pots, crates
    for x in (-2.35, -1.2, 1.2, 2.35):
        B.append(cyl('pp', .09, 1.15, 'Town_Driftwood', (x, -2.35, Z+.57), n=10, bv=.02)); B.append(ball(.1, 'Town_DriftDark', (x, -2.35, Z+1.17), u=10, v=6))
    for a, b in ((-2.35, -1.2), (1.2, 2.35)): B.append(rope(sag((a, -2.35, Z+1.0), (b, -2.35, Z+1.0), .12, 8), .025))
    for x in (-2.35, 2.35): B.append(rope(sag((x, -2.35, Z+1.0), (x, 1.5, Z+1.0), .15, 10), .025)); B.append(cyl('pp', .09, 1.15, 'Town_Driftwood', (x, 1.5, Z+.57), n=10, bv=.02))
    coil = tube('cl', [(.22*math.cos(t)*(1-.015*t), .22*math.sin(t)*(1-.015*t), .03+.012*t) for t in [i*.35 for i in range(60)]], .03, 'Town_Rope', 6)
    B += turn([coil], (1.7, -1.6, Z))
    for i, (x, y) in enumerate(((-1.8, -1.6), (2.0, .6))):
        pot = [cb((.6, .45, .4), 'Town_Timber', (0, 0, .2), c=.03, hide='-z')]
        pot = [lathe('lp', [(0, 0), (.3, 0), (.3, .25)], 'Town_TimberDark', n=4, angle=10)] + [tube('lpb', [(.3*math.cos(a), -.3, .0), (.3*math.cos(a), -.3+.0, .25+.15*math.sin(a+.0)*0), (.3*math.cos(a), 0, .38*math.sin(a)+.0), (.3*math.cos(a), .3, .25), (.3*math.cos(a), .3, 0)], .015, 'Town_Timber', 4, smooth_pts=3) for a in (0.3, 1.2, 1.94, 2.84)]
        for j in range(5): pot.append(tube('n', [(-.3, -.3+.15*j, .0), (-.3, -.3+.15*j, .2), (0, -.3+.15*j, .36), (.3, -.3+.15*j, .2), (.3, -.3+.15*j, 0)], .008, 'Town_Rope', 4, smooth_pts=3))
        B += turn(pot, (x, y, Z), (0, 0, 30*i))
    B += crate(.6, .5, .45, 'Town_PlankGrey', loc=(-1.3, -1.8, Z), rz=-8, open_top=False) + turn([text('FRAGILE', .07, .008, 'Town_Red', bv=.002, bres=0)], (-1.3, -2.06, Z+.25), (0, 0, -8))
    # flagpole with pennant on the roof
    B += [pole((1.2, yb+.4, Z+H+.4), (1.2, yb+.4, Z+H+3.0), .04, 'Town_White', 8), ball(.07, 'Gold', (1.2, yb+.4, Z+H+3.05), u=10, v=6),
          place(slab([(0, 0), (1.1, .18), (0, .4)], .02, 'Town_Red', c=.005), (1.22, yb+.4, Z+H+2.55))]
    B += [pole((1.2, yb+.4, Z+H+2.9), (W/2+.3, fy-.4, Z+H-.1), .008, 'Town_Rope', 4)]
    t = text('HARBOUR MASTER', .2, .05, 'Town_White', (0, fy-.17, Z+H-.1), bv=.006, bres=0)
    S['Sign'] = [t] + sign_board(width(t)+.4, .38, 'Town_Navy', 'Town_White', (0, fy-.08, Z+H-.1), d=.09, r=.08)
    S['Body'] = B
    S['Deco'] = sum([bunting((s*(W/2+.25), fy-.35, Z+H-.05), (s*2.35, -2.35, Z+1.2), .2, ('Town_Red', 'Town_Lemon', 'Town_SkyDeep', 'Town_White')) for s in (-1, 1)], [])
    return S

def bounty_board():
    S = {}; F = []; w, h, z0 = 2.4, 1.6, .75
    for s in (-1, 1): F += [cb((.16, .16, z0+h+.5), 'Town_Timber', (s*(w/2+.1), 0, (z0+h+.5)/2), c=.025), cb((.22, .22, .1), 'Town_TimberDark', (s*(w/2+.1), 0, .05), c=.02)]
    F += [cb((w+.1, .1, .1), 'Town_Timber', (0, .0, z0+h+.05), c=.02), cb((w+.1, .1, .1), 'Town_Timber', (0, 0, z0-.05), c=.02)]
    F += [cb((.1, .1, h), 'Town_Timber', (s*(w/2+.0), 0, z0+h/2), c=.02) for s in (-1, 1)]
    F += [cb((w, .06, h), 'Town_TimberDark', (0, .05, z0+h/2), c=.01)]
    # little roof
    F += roof(w+.3, .7, .2, 'Town_RoofTeal', over=.12, t=.08, rows=2, alt='Town_Teal', loc=(0, .05, z0+h+.55), axis='x', ridge_r=.06)
    F += [cb((.1, .1, .3), 'Town_Timber', (s*(w/2+.1), 0, z0+h+.4), c=.02) for s in (-1, 1)]
    t = text('BOUNTIES', .2, .05, 'Town_Lemon', (0, -.13, z0+h+.25), bv=.006, bres=0)
    F += [t] + sign_board(width(t)+.4, .32, 'Town_Navy', 'Town_Timber', (0, -.05, z0+h+.25), d=.08, r=.06)
    for s in (-1, 1):
        F += [lathe_ring('lash', .1, .02, 'Town_Rope', (s*(w/2+.1), 0, z0+h-.2+dz), (0, 0, 0), 10, 5, (1, 1.05, 1)) for dz in (0, .05)]
    F += turn(lantern(k=.9), (w/2+.32, -.05, z0+h+.1)) + [cb((.24, .05, .05), 'Town_Iron', (w/2+.24, 0, z0+h+.45), c=.005)]
    S['Frame'] = F
    b = cb((w-.06, .04, h-.04), 'Town_Cork', (0, -.0, z0+h/2), c=.01, cell=0, hide='+y'); set_origin(b, (0, -.02, z0+h/2)); plane_uv(b)
    S['Board'] = [b]
    return S

# ------------------------------------------------------------------------------------------------ Mayor Pudge's kiosk
def column(h, m='Town_White', cap='Gold', r=.12):
    return [lathe('cs', [(r*1.5, 0), (r*1.5, .1), (r*1.2, .14), (r, .2), (r, h-.22), (r*1.2, h-.16), (r*1.55, h-.1), (r*1.6, h)], m, n=14, angle=40),
            lathe_ring('cr', r*1.1, .025, cap, (0, 0, h-.2), (0, 0, 0), 14, 5, (1, 1, 1)), lathe_ring('cr', r*1.4, .025, cap, (0, 0, .14), (0, 0, 0), 14, 5, (1, 1, 1))]

def shop_mayor():
    S = {}; B = []; Rr = 2.15; Z = .45; H = 2.6
    # octagonal stepped platform
    B += [lathe('pl', [(0, Z), (Rr+.25, Z), (Rr+.3, Z-.05), (Rr+.3, Z-.22), (Rr+.55, Z-.25), (Rr+.6, Z-.3), (Rr+.6, 0), (0, 0)], 'Town_White', n=8, angle=30, rot=(0, 0, 22.5))]
    B += [lathe('pt', [(0, Z+.005), (Rr+.2, Z+.005)], 'Town_Berry', n=8, rot=(0, 0, 22.5))]
    B += [lathe_ring('gt', Rr+.29, .03, 'Gold', (0, 0, Z-.02), (0, 0, 22.5), 8, 5, (1, 1, 1))]
    cols = [(Rr*math.cos(math.radians(22.5+45*i)), Rr*math.sin(math.radians(22.5+45*i))) for i in range(8)]
    for x, y in cols: B += turn(column(H), (x, y, Z))
    # entablature ring with gold scallops
    B += [lathe('en', [(Rr-.25, Z+H), (Rr+.3, Z+H), (Rr+.32, Z+H+.32), (Rr+.4, Z+H+.38), (Rr+.4, Z+H+.45), (Rr-.25, Z+H+.45)], 'Town_Berry', n=8, angle=30, rot=(0, 0, 22.5))]
    B += [lathe_ring('eg', Rr+.36, .04, 'Gold', (0, 0, Z+H+.42), (0, 0, 22.5), 8, 5, (1, 1, 1)), lathe_ring('eg', Rr+.33, .03, 'Gold', (0, 0, Z+H+.04), (0, 0, 22.5), 8, 5, (1, 1, 1))]
    for i in range(8):
        a0 = math.radians(22.5+45*i); a1 = math.radians(22.5+45*(i+1)); p0 = Vector((math.cos(a0), math.sin(a0), 0))*(Rr+.3); p1 = Vector((math.cos(a1), math.sin(a1), 0))*(Rr+.3)
        n_ = 4
        for k in range(n_):
            c = p0.lerp(p1, (k+.5)/n_); rz = math.degrees(math.atan2(p1.y-p0.y, p1.x-p0.x))
            sc_ = [(.2*math.cos(math.pi*j/8), -.18*math.sin(math.pi*j/8)) for j in range(9)]
            B.append(place(slab(sc_, .04, 'Town_Red' if k % 2 else 'Town_White', c=.008), (c.x, c.y, Z+H+.02), (0, 0, rz)))
    # striped onion dome
    prof = [(Rr+.15, 0), (Rr+.2, .12), (Rr*.95, .7), (Rr*.7, 1.3), (Rr*.4, 1.75), (.2, 2.05), (.12, 2.25), (0, 2.3)]
    dome = lathe('dm', prof, 'Town_Red', n=32, angle=60); paint_by(dome, 'Town_White', lambda c: (math.degrees(math.atan2(c.y, c.x))+360) % 45 < 22.5)
    B += [place(dome, (0, 0, Z+H+.45))]
    B += [lathe('fn', [(0, 0), (.14, .05), (.1, .2), (.05, .35), (.12, .45), (.08, .58), (0, .62)], 'Gold', (0, 0, Z+H+.45+2.25), n=12), ball(.14, 'Gold', (0, 0, Z+H+.45+2.95), u=12, v=8), pole((0, 0, Z+H+3.0), (0, 0, Z+H+3.9), .025, 'Gold', 6), place(slab([(0, 0), (.7, .15), (0, .32)], .02, 'Town_Red', c=.005), (.02, 0, Z+H+3.55))]
    # counter (front 5 bays) with gold trim and red skirt
    cnt = lathe('ct', [(Rr-.7, Z), (Rr-.2, Z), (Rr-.2, Z+1.0), (Rr-.7, Z+1.0)], 'Town_Berry', n=8, angle=30, rot=(0, 0, 22.5)); 
    bm = bmesh.new(); bm.from_mesh(cnt.data); bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), plane_co=(0, .5, 0), plane_no=(0, 1, 0), clear_outer=True); bmesh.ops.contextual_create(bm, geom=[e for e in bm.edges if e.is_boundary]) if False else None; bm.to_mesh(cnt.data); bm.free()
    B += [cnt, place(lathe('ctt', [(Rr-.78, Z+1.0), (Rr-.12, Z+1.0), (Rr-.1, Z+1.04), (Rr-.12, Z+1.08), (Rr-.78, Z+1.08)], 'Town_White', n=8, angle=30, rot=(0, 0, 22.5)))]
    for o in B[-1:]:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), plane_co=(0, .5, 0), plane_no=(0, 1, 0), clear_outer=True); bm.to_mesh(o.data); bm.free()
    B += [lathe_ring('cg', Rr-.2, .025, 'Gold', (0, 0, Z+.9), (0, 0, 22.5), 8, 5, (1, 1, 1))]
    B[-1].data.update()
    bm = bmesh.new(); bm.from_mesh(B[-1].data); bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), plane_co=(0, .5, 0), plane_no=(0, 1, 0), clear_outer=True); bm.to_mesh(B[-1].data); bm.free()
    # on the counter: brass bell, rolled plans, gavel, a fat donation jar
    B += [lathe('bell', [(0, 0), (.1, 0), (.08, .02), (.05, .08), (.02, .1), (.02, .13), (0, .14)], 'Brass', (-.7, -Rr+.45, Z+1.08), n=12)]
    B += [cyl('scroll', .06, .7, 'Paper', (.4, -Rr+.42, Z+1.14), (0, 90, 15), .01, 1, 10), lathe_ring('sr', .062, .012, 'Town_Red', (.4, -Rr+.42, Z+1.14), (0, 90, 15), 10, 4, (1, 1, 1))]
    B += [lathe('jar', [(0, 0), (.14, 0), (.16, .2), (.12, .3), (.1, .34), (0, .34)], 'Glass', (1.15, -Rr+.9, Z+1.08), n=14)] + [cyl('co', .03, .008, 'Gold', (1.15+R(-.07, .07), -Rr+.9+R(-.07, .07), Z+1.1+i*.012), n=8, bv=0) for i in range(12)]
    # resort model under a glass dome on a pedestal (front-left)
    mx, my = -1.35, -1.0
    md = [lathe('ped', [(0, 0), (.32, 0), (.3, .08), (.18, .15), (.15, .8), (.24, .86), (.42, .9), (.42, .95), (0, .95)], 'Town_White', n=16), lathe_ring('pg', .42, .02, 'Gold', (0, 0, .93), (0, 0, 0), 16, 4, (1, 1, 1))]
    md += [cyl('mb', .38, .04, 'Sand', (0, 0, .97), n=16, bv=.01), cyl('pool', .14, .01, 'Water_Sea', (.08, -.1, .995), n=12, bv=0)]
    for i, (x, y, h, m) in enumerate(((-.15, .1, .32, 'Town_Berry'), (.05, .18, .42, 'Town_Sky'), (.2, .05, .25, 'Town_Lemon'))): md += [cb((.12, .12, h), m, (x, y, 1+h/2), c=.01), cb((.14, .14, .02), 'Gold', (x, y, 1+h), c=.004)]
    for x, y in ((-.22, -.18), (.26, -.2)): md += [pole((x, y, 1), (x+.02, y, 1.16), .008, 'Town_Trunk', 4), ball(.05, 'Town_Frond', (x+.02, y, 1.17), (1.2, 1.2, .5), 8, 5)]
    md += [lathe('gd', [(.4, 0), (.4, .25)] + [(.4*math.cos(math.pi/2*k/8), .25+.4*math.sin(math.pi/2*k/8)) for k in range(1, 9)], 'Glass', (0, 0, .97), n=24, angle=180)]
    B += turn(md, (mx, my, Z))
    # sign: TOWN PROJECTS on a gold-framed arch board, ribbon and giant scissors above
    sz = Z+H+.85
    t = text('TOWN PROJECTS', .32, .08, 'Town_White', (0, -Rr-.62, sz), bv=.01)
    arch = [(-width(t)/2-.35, -.35), (width(t)/2+.35, -.35)] + [((width(t)/2+.35)*math.cos(math.pi*k/12), .3+.12*math.sin(math.pi*k/12)) for k in range(13)]
    S['Sign'] = [t, place(plate(arch, .1, 'Gold', c=.025), (0, -Rr-.42, sz)), place(plate([(x*.94, z*.86) for x, z in arch], .04, 'Town_Red', c=.01, side=False), (0, -Rr-.51, sz))]
    S['Sign'] += [cb((.12, .5, .5), 'Gold', (s*1.2, -Rr-.2, sz-.3), c=.03) for s in (-1, 1)]
    S['Sign'] += turn([text('MAYOR B. PUDGE', .1, .02, 'Gold', bv=.004, bres=0), plate(rr(1.05, .18, .06), .03, 'Town_Navy', (0, .02, 0), c=.006)], (0, -Rr-.55, sz-.47))
    # ribbon with a bow, scissors cutting it
    rz = sz+.75
    rib = [place(slab([(-1.3, -.07), (-.15, -.07), (-.15, .07), (-1.3, .07)], .02, 'Town_Red', c=.004), (0, -Rr-.6, rz), (0, -8, 0)), place(slab([(.15, -.07), (1.3, -.07), (1.3, .07), (.15, .07)], .02, 'Town_Red', c=.004), (0, -Rr-.6, rz), (0, 8, 0))]
    rib += [place(slab([(0, 0), (-.32, .22), (-.36, -.2)], .05, 'Town_Red', c=.015), (-.05, -Rr-.62, rz)), place(slab([(0, 0), (.32, .22), (.36, -.2)], .05, 'Town_Red', c=.015), (.05, -Rr-.62, rz)), ball(.08, 'Town_Red', (0, -Rr-.64, rz), (1, .6, 1), 10, 6)]
    blade = [(0, -.06), (.95, -.02), (1.0, 0), (.95, .03), (0, .06)]
    for s, rot in ((1, 28), (-1, -28)):
        sc = [place(slab(blade, .05, 'Steel', c=.012), rot=(0, rot, 0)), place(lathe_ring('sh', .2, .05, 'Gold', (0, 0, 0), (90, 0, 0), 20, 8, (1.3, 1, 1)), (-.38, 0, 0)), ]
        sc = turn(sc, rot=(0, 0, 0))
        xform(sc[1], rot=(0, rot, 0))
        S['Sign'] += turn(sc, (.45, -Rr-.72+(.03*s), rz+.55), (0, 0, 0))
    S['Sign'] += [cyl('piv', .05, .14, 'Gold', (.45, -Rr-.72, rz+.55), (90, 0, 0), .01, 1, 10)] + rib
    S['Sign'] += [pole((0, -Rr-.35, sz+.38), (0, -Rr-.35, rz+.3), .03, 'Gold', 8)]
    S['Body'] = B
    # bunting from the finial to each column top
    D_ = []
    for i, (x, y) in enumerate(cols):
        D_ += bunting((x*.2, y*.2, Z+H+2.7), (x*1.05, y*1.05, Z+H+.47), .25, ('Town_Red', 'Town_White'), n=8, flag=.22)
    S['Deco'] = D_
    return S

if __name__ == '__main__':
    make('shop_sell', 'Town', shop_sell)
    make('chalkboard', 'Town', chalkboard, lens=50)
    make('shop_gear', 'Town', shop_gear)
    make('shop_forge', 'Town', shop_forge)
    make('shop_bounty', 'Town', shop_bounty)
    make('bounty_board', 'Town', bounty_board, lens=50)
    make('shop_mayor', 'Town', shop_mayor)
