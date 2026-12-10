"""Prof. Finch's Curio Museum + exhibit furniture. Run: blender -b --factory-startup -P art/blender/town_museum.py [-- name ...]"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from town_kit import *

def arch(w, h, n=10, cx=0, cz=0):
    """Round-headed opening outline: straight sides to h - w/2, semicircle on top."""
    r = w/2; return [(cx-r, cz), (cx+r, cz)] + [(cx+r*math.cos(math.pi*k/n), cz+h-r+r*math.sin(math.pi*k/n)) for k in range(n+1)]

def arch_window(w, h, frame_m='Town_White', glass='Town_GlassDark', key='Town_Lemon', loc=(0,0,0), rot=(0,0,0), sill=True):
    P = [plate(arch(w+.24, h+.12, 8, 0, -.0), .1, frame_m, c=.025), plate(arch(w, h, 8), .02, glass, (0, -.1, 0), c=.004, side=False)]
    P += [cb((.05, .05, h-.05), frame_m, (0, -.13, h/2-.03), c=.01, hide='+y', cell=0), cb((w, .05, .05), frame_m, (0, -.13, h-w/2), c=.01, hide='+y', cell=0)]
    P += [place(plate([(-.1, 0), (.1, 0), (.14, .22), (-.14, .22)], .14, key, c=.02), (0, 0, h+.03))]       # keystone
    if sill: P.append(cb((w+.4, .24, .1), frame_m, (0, -.12, -.05), c=.02, hide='+y', cell=0))
    return turn(P, loc, rot)

def baluster_rail(L, h=.8, m='Town_White', step=.3):
    P = [cb((L, .3, .1), m, (0, 0, h-.05), c=.03), cb((L, .26, .1), m, (0, 0, .05), c=.02)]
    n = int(L/step)
    for i in range(n):
        x = -L/2+step*(i+.5)
        P.append(lathe('bl', [(.06, .1), (.09, .35), (.04, .55), (.06, h-.1)], m, (x, 0, 0), n=6, angle=60))
    return P

def column(h, r=.28, m='Town_White', cap='Gold'):
    return [lathe('cl', [(r*1.45, 0), (r*1.45, .16), (r*1.25, .22), (r*1.1, .3), (r, .4), (r*.88, h-.5), (r*1.05, h-.38), (r*1.4, h-.22), (r*1.5, h-.2), (r*1.5, h)], m, n=14, angle=45),
            lathe_ring('cr', r*1.0, .04, cap, (0, 0, h-.42), (0, 0, 0), 18, 6, (1, 1, 1))] + [cb((r*3.1, r*3.1, .12), m, (0, 0, h+.06), c=.03), cb((r*3.1, r*3.1, .14), m, (0, 0, .07), c=.03)]

def clock_face(r, loc, rot):
    P = [cyl('cf', r, .06, 'Town_Cream', (0, 0, 0), (90, 0, 0), .0, 1, 24), lathe_ring('cr', r, .06, 'Gold', (0, -.03, 0), (90, 0, 0), 24, 6, (1, 1, 1))]
    for i in range(12):
        a = math.pi/2-i*math.pi/6; P.append(cb((.05, .02, .16 if i % 3 == 0 else .09), 'Town_Navy', (math.cos(a)*r*.8, -.04, math.sin(a)*r*.8), (0, -math.degrees(math.pi/2-a), 0), 0, hide='+y', cell=0))
    P += [place(slab([(-.03, 0), (.03, 0), (0, r*.55)], .02, 'Town_Navy', c=.004), (0, -.06, 0), (0, -60, 0)), place(slab([(-.025, 0), (.025, 0), (0, r*.78)], .02, 'Town_Navy', c=.004), (0, -.07, 0), (0, 20, 0)), ball(.05, 'Gold', (0, -.08, 0), u=8, v=6)]
    return turn(P, loc, rot)

def banner(w, h, m, emblem='Gold', loc=(0,0,0)):
    pts = [(-w/2, 0), (w/2, 0), (w/2, -h), (0, -h+.25), (-w/2, -h)]
    P = [slab(pts, .03, m, c=.008), cyl('br', .035, w+.2, 'Gold', (0, 0, .03), (0, 90, 0), 0, 1, 8)] + [ball(.05, 'Gold', (s*(w/2+.12), 0, .03), u=8, v=6) for s in (-1, 1)]
    P += turn(shell_emblem(w*.32, emblem), (0, -.025, -h*.42))
    P += [cb((w-.06, .02, .05), emblem, (0, -.02, -.12), c=.005)]
    return turn(P, loc)
def shell_emblem(r, m):
    P = []
    for i in range(7):
        a0 = math.radians(20+140*i/7); a1 = math.radians(20+140*(i+1)/7)
        P.append(plate([(0, -r*.45)] + [(r*math.cos(a0+(a1-a0)*k/3), -r*.45+r*math.sin(a0+(a1-a0)*k/3)) for k in range(4)], .02+.012*math.sin(math.pi*(i+.5)/7), m, c=.006))
    return P

def shop_museum():
    CELL[0] = 2.6; S = {}; B = []
    W, D = 11.0, 7.6; yb = 1.0; fy = yb-D/2; Z = .5; H1, H2 = 3.8, 3.4; HT = H1+H2
    # plinth/podium with steps up to the portico
    B += [cb((W+.4, D+.4, Z), 'Town_Stone', (0, yb, Z/2), c=.05)]
    for i in range(3): B.append(cb((5.6+.0, .45, Z*(3-i)/3), 'Town_Stone' if i % 2 else 'Town_StoneDark', (0, fy-2.0-.45*(i+.5)+.45*0, Z*(3-i)/6), c=.03))
    B += [cb((6.4, 2.0, Z), 'Town_Stone', (0, fy-1.0, Z/2), c=.04)]
    B += deck(6.2, 1.9, Z+.03, ('Marble_Cream', 'Town_Cream'), board=.48, along='x', loc=(0, fy-1.0, 0))
    # walls with openings
    hf = {'front': [(0, 0, 2.2, 3.0), (-3.6, .9, 1.9, 2.3), (3.6, .9, 1.9, 2.3), (0, H1+.5, 1.3, 2.3), (-3.6, H1+.5, 1.2, 2.2), (3.6, H1+.5, 1.2, 2.2)],
          'right': [(-1.6, 1.0, 1.2, 2.2), (1.6, 1.0, 1.2, 2.2), (-1.6, H1+.5, 1.2, 2.2), (1.6, H1+.5, 1.2, 2.2)],
          'left': [(-1.6, 1.0, 1.2, 2.2), (1.6, 1.0, 1.2, 2.2), (-1.6, H1+.5, 1.2, 2.2), (1.6, H1+.5, 1.2, 2.2)]}
    wt = .3
    for k, (sx, sy, rz) in SIDES.items():
        L = W if sx == 0 else D; off = (D if sx == 0 else W)/2
        hs = [(cx, cz, hw, hh-hw/2+.02) for cx, cz, hw, hh in hf.get(k, ())]      # rectangle up to the springline; arch head is a separate plate
        o = wall(L-.02, HT, wt, 'Town_Sandstone', hs, (0, wt/2, 0)); xform(o, (0, -off, Z)); xform(o, rot=(0, 0, rz)); xform(o, (0, yb, 0)); B.append(o)
        P = []
        for cx, cz, hw, hh in hf.get(k, ()):
            tops = arch(hw, hh, 10, cx, cz); spring = cz+hh-hw/2
            # spandrel fill above the rectangle: wall material with a half-round cut
            sp = [(cx+hw/2, spring), (cx+hw/2, cz+hh+.02)] + [(cx-hw/2, cz+hh+.02), (cx-hw/2, spring)] + [(cx-hw/2*math.cos(math.pi*j/10), spring+hw/2*math.sin(math.pi*j/10)) for j in range(1, 10)]
            P.append(plate(sp, wt, 'Town_Sandstone', (0, wt, 0), c=0))
        # rusticated ground floor bands, string course, cornice
        for j in range(7): P.append(cb((L+.06, .05, .04), 'Town_Stone', (0, -.02, .5+j*.5), c=.008, hide='+y', cell=0))
        P += [cb((L+.3, .3, .3), 'Town_White', (0, -.1, H1+.05), c=.04), cb((L+.6, .55, .25), 'Town_White', (0, -.2, HT+.1), c=.04), cb((L+.4, .35, .2), 'Town_SkyDeep', (0, -.12, HT-.12), c=.03), cb((L+.06, .1, .35), 'Town_Stone', (0, -.04, .17), c=.02)]
        for s in ((-1, 1) if sx == 0 else ()):
            for j in range(int(HT/.5)): P.append(cb((.6 if j % 2 else .42, .1, .44), 'Town_White', (s*(L/2-(.3 if j % 2 else .21)), -.05, .25+j*.5), c=.025, hide='+y', cell=0))
        for o in P:
            xform(o, (0, -off, Z)); xform(o, rot=(0, 0, rz)); xform(o, (0, yb, 0)); B.append(o)
    B += [cb((W-.4, D-.4, .2), 'Town_Stone', (0, yb, Z+HT+.05), c=.02)]
    # parapet balustrade around the roof
    for k, (sx, sy, rz) in SIDES.items():
        L = W if sx == 0 else D; off = (D if sx == 0 else W)/2
        rail = baluster_rail(L-.2, .75) if k == 'front' else [cb((L-.2, .3, .75), 'Town_White', (0, 0, .375), c=.03)] + [cb((.9, .05, .45), 'Town_Sandstone', (-L/2+.8+i*1.2, -.16, .375), c=.02, cell=0) for i in range(int((L-1)/1.2))]; turn(rail, (0, -off+.15, Z+HT+.22), (0, 0, 0)); turn(rail, rot=(0, 0, rz)); turn(rail, (0, yb, 0)); B += rail
    for sx in (-1, 1):
        for sy in (-1, 1): B += [cb((.45, .45, .95), 'Town_White', (sx*(W/2-.1), yb+sy*(D/2-.1), Z+HT+.7), c=.03), lathe('urn', [(0, 0), (.14, .0), (.08, .06), (.2, .25), (.14, .42), (.18, .46), (0, .48)], 'Town_SeafoamDeep', (sx*(W/2-.1), yb+sy*(D/2-.1), Z+HT+1.17), n=12)]
    # windows (ground floor display windows have exhibits behind)
    for x in (-3.6, 3.6):
        B += arch_window(1.9, 2.3, loc=(x, fy, Z+.9), glass='Glass')
        B += [cb((1.6, .8, .6), 'Town_TimberDark', (x, fy+.6, Z+.9), c=.03), cb((1.5, .7, .05), 'Velvet_Red', (x, fy+.6, Z+1.22), c=.01)]
        B += [place(slab(gear_outline(.28, 9), .05, 'Bronze', c=.01), (x-.35, fy+.6, Z+1.6)), lathe('vase', [(0, 0), (.1, 0), (.16, .2), (.08, .38), (.12, .46), (0, .46)], 'Town_SeafoamDeep', (x+.35, fy+.6, Z+1.25), n=12)]
        B += [place(lathe('am', [(0, 0), (.2, .04), (.26, .1)], 'Town_Cream', n=12), (x, fy+.75, Z+1.55), (80, 0, 0)), lathe_ring('ar', .2, .05, 'Town_Cream', (x, fy+.75, Z+1.55), (90, 0, 0), 14, 6, (1, 1, 1)), lathe_ring('ar', .1, .04, 'Town_Cream', (x, fy+.73, Z+1.55), (90, 0, 0), 12, 6, (1, 1, 1))]
    for k, xs in (('right', (-1.6, 1.6)), ('left', (-1.6, 1.6))):
        sx, sy, rz = SIDES[k]
        for x in xs:
            for z in (1.0, H1+.5):
                P = arch_window(1.2, 2.2, loc=(x, -W/2, Z+z)); turn(P, rot=(0, 0, rz)); B += turn(P, (0, yb, 0))
    for x in (-3.6, 0, 3.6):
        hw = 1.3 if x == 0 else 1.2; B += arch_window(hw, 2.3 if x == 0 else 2.2, loc=(x, fy, Z+H1+.5))
    # double doors with fanlight
    dz = Z; B += [cb((2.2, .12, 2.15), 'Town_Teal', (0, fy+.02, dz+1.08), c=.02)]
    for s in (-1, 1):
        B += [cb((.9, .05, 1.8), 'Town_SeafoamDeep', (s*.53, fy-.06, dz+1.1), c=.02), cb((.06, .06, .5), 'Gold', (s*.12, fy-.1, dz+1.15), c=.015)]
        for zz in (.55, 1.55): B.append(cb((.6, .04, .6), 'Town_Teal', (s*.53, fy-.09, dz+zz), c=.02))
    B += [plate(arch(2.2, 3.0, 12), .01, 'Town_GlassDark', (0, fy+.1, dz), c=0)]
    B += [place(plate([(.0, 0), (1.1, 0)] + [(1.1*math.cos(math.pi*k/12), 1.1*math.sin(math.pi*k/12)) for k in range(13)] + [(-.0, 0)], .02, 'Town_Glass', c=.004), (0, fy+.08, dz+2.22))]
    for k in range(5): a = math.pi*(k+1)/6; B.append(beam((0, fy-.0, dz+2.22), (1.08*math.cos(a), fy, dz+2.22+1.08*math.sin(a)), .04, .05, 'Gold', up=(0, 1, 0)))
    B += [place(plate([(-1.3, 0), (-1.1, 0), (-1.1, 1.9)] + [(1.1*math.cos(math.pi-math.pi*k/12), 1.9+1.1*math.sin(math.pi-math.pi*k/12)) for k in range(13)] + [(1.1, 0), (1.3, 0), (1.3, 1.9)] + [(1.3*math.cos(math.pi*k/12), 1.9+1.3*math.sin(math.pi*k/12)) for k in range(13)], .1, 'Town_White', c=.02), (0, fy, dz))]
    # portico: four columns, entablature with lettering, pediment with shell
    cz = Z; ch = H1+.6; py = fy-1.7
    for x in (-2.6, -1.1, 1.1, 2.6): B += turn(column(ch), (x, py, cz))
    ent_z = cz+ch+.12
    fr = fy-2.2
    B += [cb((6.6, 2.3, .8), 'Town_White', (0, fy-1.05, ent_z+.4), c=.04), cb((6.8, 2.45, .14), 'Town_White', (0, fy-1.1, ent_z+.87), c=.03), cb((6.3, .1, .56), 'Town_SkyDeep', (0, fr-.03, ent_z+.4), c=.02)]
    t = text('CURIO MUSEUM', .44, .08, 'Town_Lemon', (0, fr-.07, ent_z+.4), bv=.012)
    B.append(t)
    ped = [(-3.4, 0), (3.4, 0), (0, 1.5)]; pz = ent_z+.94
    B += [place(plate(ped, 2.5, 'Town_White', c=.05), (0, fr+2.5, pz)), place(plate([(-2.85, .16), (2.85, .16), (0, 1.22)], .04, 'Town_SkyDeep', c=.012), (0, fr, pz))]
    for s in (-1, 1): B.append(beam((0, fr-.08, pz+1.58), (s*3.6, fr-.08, pz-.04), .2, .16, 'Town_White', up=(0, 1, 0)))
    B.append(cb((7.0, .2, .16), 'Town_White', (0, fr-.08, pz+.0), c=.03))
    B += turn(shell_emblem(.8, 'Gold'), (0, fr-.04, pz+.62))
    B += [lathe('acro', [(0, 0), (.16, 0), (.22, .22), (.0, .5)], 'Gold', (0, fr+.1, pz+1.6), n=10)]
    # clock tower with a copper dome
    tz = Z+HT+.2; tw = 3.0; th = 3.2; ty = yb+.4
    B += [cb((tw, tw, th), 'Town_Sandstone', (0, ty, tz+th/2), c=.05), cb((tw+.3, tw+.3, .3), 'Town_White', (0, ty, tz+th), c=.04), cb((tw+.2, tw+.2, .25), 'Town_White', (0, ty, tz+.12), c=.04)]
    for sx in (-1, 1):
        for sy in (-1, 1): B.append(cb((.35, .35, th), 'Town_White', (sx*(tw/2-.05), ty+sy*(tw/2-.05), tz+th/2), c=.04))
    for rz in (0, 90, 180, -90): B += turn(turn(clock_face(.95, (0, -tw/2-.02, tz+th/2+.1), (0, 0, 0)), (0, 0, 0), (0, 0, rz)), (0, ty, 0))
    lz = tz+th+.15; B += [cyl('drum', 1.25, 1.1, 'Town_Sandstone', (0, ty, lz+.55), n=24, bv=.03)]
    for i in range(12):
        a = 2*math.pi*i/12; B.append(cb((.16, .16, 1.1), 'Town_White', (1.27*math.cos(a), ty+1.27*math.sin(a), lz+.55), (0, 0, math.degrees(a)), .03))
        if i % 2 == 0:
            P = [plate(arch(.42, .75, 6), .03, 'Town_GlassDark', (0, -1.27, lz+.2), c=.005)]; turn(P, rot=(0, 0, math.degrees(a)+15+90)); B += turn(P, (0, ty, 0))
    B += [lathe('dome', [(1.45, 0), (1.45, .14), (1.35, .2)] + [(1.35*math.cos(math.pi/2*k/10), .2+1.6*math.sin(math.pi/2*k/10)) for k in range(1, 11)], 'Town_RoofTeal', (0, ty, lz+1.1), n=32, angle=60)]
    dome = B[-1]; paint_by(dome, 'Town_Teal', lambda c: (math.degrees(math.atan2(c.y-ty, c.x))+360) % 30 < 4)
    fz = lz+1.1+1.8
    B += [lathe('lan', [(0, 0), (.35, 0), (.3, .1), (.25, .5), (.32, .55), (.1, .7), (.08, 1.2), (0, 1.25)], 'Gold', (0, ty, fz-.05), n=14), ball(.16, 'Gold', (0, ty, fz+.8), u=12, v=8)]
    # banner flags hanging from the entablature between the columns
    for x in (-1.85, 1.85): B += banner(.9, 2.3, 'Town_Berry', 'Gold', (x, py-.5, ent_z-.15))
    for x in (-3.6, 3.6): B += banner(.8, 2.0, 'Town_Navy', 'Gold', (x, fy-.25, Z+HT-.4))
    # flagpoles on the roof corners
    for sx in (-1, 1):
        B += [pole((sx*(W/2-.1), fy+.1, Z+HT+1.66), (sx*(W/2-.1), fy+.1, Z+HT+4.2), .04, 'Town_White', 8), ball(.07, 'Gold', (sx*(W/2-.1), fy+.1, Z+HT+4.25), u=8, v=6),
              place(slab([(0, 0), (1.3, .25), (0, .55)], .02, 'Town_Berry' if sx < 0 else 'Town_SkyDeep', c=.005), (sx*(W/2-.1)+.03, fy+.1, Z+HT+3.6), (0, 0, 0))]
    # planters and lamps by the steps
    for s in (-1, 1):
        B += [cb((.8, .8, .7), 'Town_White', (s*3.6, fy-3.0, .35), c=.05), cb((.7, .7, .05), 'Soil', (s*3.6, fy-3.0, .69), c=0)] + [ball(R(.2, .3), random.choice(('Town_Frond', 'Town_FrondDeep')), (s*3.6+R(-.2, .2), fy-3.0+R(-.2, .2), .8+R(0, .15)), u=10, v=7) for i in range(5)] + [ball(.07, random.choice(('Town_Berry', 'Town_Lemon')), (s*3.6+R(-.25, .25), fy-3.0-.3, .95+R(0, .1)), u=8, v=6) for i in range(4)]
        B += [lathe('lp', [(0, 0), (.25, 0), (.2, .15), (.08, .3), (.06, 2.6), (.1, 2.7), (0, 2.72)], 'Town_Navy', (s*3.25, fy-2.2, Z), n=10)] + turn(lantern(k=1.4), (s*3.25, fy-2.2, Z+2.7))
    S['Body'] = B; CELL[0] = 1.4
    return S

def museum_plinth():
    P = [lathe('pl', [(0, 0), (.42, 0), (.42, .08), (.38, .12), (.34, .18), (.3, .22), (.3, .82), (.34, .86), (.4, .9), (.42, .92), (.42, 1.0), (0, 1.0)], 'Marble_Cream', n=8, angle=30, rot=(0, 0, 22.5)),
         lathe_ring('gb', .32, .02, 'Gold', (0, 0, .24), (0, 0, 22.5), 8, 4, (1, 1, 1)), lathe_ring('gt', .32, .02, 'Gold', (0, 0, .8), (0, 0, 22.5), 8, 4, (1, 1, 1)),
         lathe('vt', [(0, 1.0), (.36, 1.0), (.36, 1.015), (0, 1.015)], 'Velvet_Red', n=8, rot=(0, 0, 22.5))]
    P += [plate(rr(.34, .12, .03), .02, 'Gold', (0, -.3, .5), c=.006)]
    return {'Plinth': P}

def museum_case():
    w, d, h = 1.3, .75, .92; S = {}
    B = [cb((w, d, h-.1), 'Wood_Walnut', (0, 0, (h-.1)/2+.1), c=.03), cb((w+.08, d+.08, .08), 'Wood_Walnut', (0, 0, h-.04), c=.02)]
    for sx in (-1, 1):
        for sy in (-1, 1): B += [lathe('ft', [(0, 0), (.05, 0), (.06, .05), (.04, .1), (0, .1)], 'Brass', (sx*(w/2-.08), sy*(d/2-.08), 0), n=8)]
    B += [plate(rr(w-.2, h-.35, .04), .02, 'Wood_Oak', (0, -d/2, .45), c=.008), plate(rr(.3, .1, .02), .015, 'Gold', (0, -d/2-.02, .5+.1), c=.004)]
    B += [cb((w-.06, d-.06, .03), 'Velvet_Red', (0, 0, h+.01), c=.008)]
    gh = .42
    for sx in (-1, 1):
        for sy in (-1, 1): B.append(cb((.04, .04, gh), 'Brass', (sx*(w/2-.02), sy*(d/2-.02), h+gh/2), c=.008))
    for sy in (-1, 1): B.append(cb((w, .04, .04), 'Brass', (0, sy*(d/2-.02), h+gh), c=.008))
    for sx in (-1, 1): B.append(cb((.04, d, .04), 'Brass', (sx*(w/2-.02), 0, h+gh), c=.008))
    S['Case'] = B
    S['Glass'] = [cb((w-.06, d-.06, gh-.02), 'Glass', (0, 0, h+gh/2+.01), c=.006, cell=0)]
    return S

if __name__ == '__main__':
    make('shop_museum', 'Town', shop_museum, ao=.8)
    make('museum_plinth', 'Town', museum_plinth, lens=50)
    make('museum_case', 'Town', museum_case, lens=50)
