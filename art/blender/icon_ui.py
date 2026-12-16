"""UI icons that have no model of their own: charms, knacks, set medallions, town projects, forge recipes, ingots,
misc toast/tile icons and the flat white touch-button glyphs. Everything goes to game/Assets/Resources/Icons/<name>.png
(512x512 transparent 3/4 renders with relic_kit's camera/light rig; touch glyphs are flat white at 128x128).

Names come from game/Assets/Scripts/Core/Content.cs (Charms, Knacks, Sets, Projects, Recipes, metal Ores), so new
entries there get an icon (a lettered fallback token if nobody wrote a builder yet - the run prints FALLBACK for those).

  blender -b --factory-startup -P art/blender/icon_ui.py
  ONLY=charm_penny,knack_grip blender -b --factory-startup -P art/blender/icon_ui.py
  SHARD=0/4 ...      # every 4th job starting at 0 (run several in parallel; copies are left for SHEET=1)
  LIST=1 ...         # print the job names and exit
  SHEET=1 ...        # make the copied icons, then the contact sheet build/shots/icons_new.png (system python3 + PIL)
"""
import sys, os, re, shutil, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *
import relic_kit as RK

HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, 'game', 'Assets', 'Scripts', 'Core', 'Content.cs')
SHEET_OUT = os.path.join(ROOT, 'build', 'shots', 'icons_new.png')
ONLY = set(os.environ['ONLY'].split(',')) if os.environ.get('ONLY') else None
TAU = 2*math.pi
def rad(a): return math.radians(a)

PALETTE.update({
    'UI_Glyph': ('#FFFFFF', .0, .0, 1.0),
    'UI_Cream': ('#FFF3D6', .0, .72, 0), 'UI_Ink': ('#2B2140', .0, .5, 0),
    'UI_Dig': ('#EE6A35', .0, .76, 0), 'UI_DigDeep': ('#9C3520', .0, .7, 0),
    'UI_Find': ('#1FA6A0', .0, .76, 0), 'UI_FindDeep': ('#0E5A60', .0, .7, 0),
    'UI_Trade': ('#8657C9', .0, .76, 0), 'UI_TradeDeep': ('#45286E', .0, .7, 0),
    'UI_Star': ('#FFC531', .55, .82, 0), 'UI_StarSpeck': ('#FFF2B0', .0, .5, 6), 'UI_Starmetal': ('#2C2D44', .8, .55, 0),
    'UI_Amber': ('#FF9410', .0, .94, .35), 'UI_Pearl': ('#FFF3F6', .25, .96, .25), 'UI_Coralite': ('#FF5F7A', .0, .72, .2),
    'UI_Moonstone': ('#B9CCFF', .2, .97, .35), 'UI_Amethyst': ('#A85CFF', .1, .96, .5), 'UI_Mythril': ('#5FF5E0', .8, .9, .15),
    'UI_Heartstone': ('#FF3E9E', .1, .95, .8), 'UI_Silver': ('#E4E9F2', 1., .88, 0), 'UI_Platinum': ('#EEF1F5', 1., .94, 0),
    'UI_Obsidian': ('#1C1726', .3, .97, 0), 'UI_ObsidianSheen': ('#5B3E86', .3, .97, .2), 'UI_Tin': ('#C9CDD6', 1., .66, 0),
    'UI_Mint': ('#5CF2B0', .0, .6, 1.6), 'UI_Shell': ('#F7D3C2', .0, .72, 0), 'UI_ShellDeep': ('#E58F86', .0, .66, 0),
    'UI_Money': ('#3FA34D', .0, .4, 0), 'UI_Steelish': ('#C3C8D2', 1., .8, 0),
})

PALETTE.update({'UI_PinIron': ('#A8603C', .45, .45, 0), 'Deep_Glow_Mint': ('#5CF2B8', .0, .50, 5)})   # as in deep_kit

def text(t, h, depth, m, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Letters facing -Y with the back at y=0 and the face at y=-depth (relic_kit.text sits them behind y=0)."""
    o = RK.text(t, h, depth, m); xform(o, (0, -depth, 0)); return xform(o, loc, rot)

# ================================================================ 2D shapes (unit box, x right / z up)
def T2(pts, dx=0, dz=0, a=0, s=1, sx=None, sz=None):
    ca, sa = math.cos(rad(a)), math.sin(rad(a)); sx = s if sx is None else sx; sz = s if sz is None else sz
    return [(dx+(x*sx)*ca-(z*sz)*sa, dz+(x*sx)*sa+(z*sz)*ca) for x, z in pts]
def lin(a, b, n): return [a+(b-a)*i/(n-1) for i in range(n)]
def arc(cx, cz, R, a0, a1, n=24): return [(cx+R*math.cos(rad(a)), cz+R*math.sin(rad(a))) for a in lin(a0, a1, n)]
def ribbon(pts, w, closed=False, caps=False):
    """Thick polyline -> list of simple outlines (closed rings come back as two overlapping halves)."""
    if closed:
        n = len(pts); h = n//2
        return ribbon(pts[:h+2], w) + ribbon(pts[h:]+pts[:2], w)
    P = [Vector(p) for p in pts]; n = len(P); W = list(w) if isinstance(w, (list, tuple)) else [w]*n
    L, R_ = [], []
    for i in range(n):
        t = P[min(i+1, n-1)]-P[max(i-1, 0)]; t = t.normalized() if t.length > 1e-9 else Vector((1, 0)); nr = Vector((-t.y, t.x))
        L.append(P[i]+nr*W[i]/2); R_.append(P[i]-nr*W[i]/2)
    out = [[(p.x, p.y) for p in L+R_[::-1]]]
    if caps:
        for i in (0, n-1):
            if W[i] > 1e-4: out.append(circ(W[i]/2, 16, P[i].x, P[i].y))
    return out
def heart(s=1, cx=0, cz=0, n=44):
    pts = []
    for i in range(n):
        t = TAU*i/n; x = 16*math.sin(t)**3; z = 13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t)
        pts.append((cx+x/17*s, cz+(z+2.5)/17*s))
    return pts
def flame(s=1, cx=0, cz=0, lean=.18, n=40, wob=.06):
    pts = []
    for i in range(n):
        t = TAU*i/n; z = math.cos(t); x = .64*math.sin(t)*abs(math.sin(t/2)) + lean*((z+1)/2)**2 + wob*math.sin(3*t)*(1-z)/2
        pts.append((cx+x*s, cz+z*s))
    return pts
def tear(s=1, cx=0, cz=0, n=32):   # point up
    return [(cx+.62*math.sin(t)*abs(math.sin(t/2))**.9*s, cz+math.cos(t)*s) for t in [TAU*i/n for i in range(n)]]
def scallop(r, k=16, amp=.07, n=128): return [(r*(1+amp*math.cos(k*TAU*i/n))*math.cos(TAU*i/n), r*(1+amp*math.cos(k*TAU*i/n))*math.sin(TAU*i/n)) for i in range(n)]
def arrow_up(w=.34, hw=.75, L=1.5, head=.62, cz=0):
    b = cz-L/2; t = cz+L/2; hb = t-head
    return [(-w/2, b), (w/2, b), (w/2, hb), (hw/2, hb), (0, t), (-hw/2, hb), (-w/2, hb)]
def shield(s=1):
    side = [(.62+(0-.62)*u*u, .15+(-.85-.15)*u) for u in lin(0, 1, 10)]   # curved flank to the tip
    right = [(.62, .75)] + side; return T2(right[:-1] + [(0, -.85)] + [(-x, z) for x, z in right[::-1][1:-1]] + [(-.62, .75)], s=s)
def vase_outline():
    prof = [(.18, -.78), (.34, -.62), (.5, -.25), (.46, .12), (.24, .40), (.2, .6), (.33, .76)]
    return [(r, z) for r, z in prof] + [(-r, z) for r, z in prof[::-1]]
def gear2d(ro, ri, teeth): return gear_outline(ro, ri, teeth)

# emblem items: ('p', outline, matkey, layer) / ('t', text, h, x, z, matkey, layer)
def it(polys, m='A', k=0): return [('p', p, m, k) for p in polys]
def tx(s, h, x=0, z=0, m='A', k=0): return [('t', s, h, x, z, m, k)]

# ---------------- emblems
def E_pick():
    d = Vector((.707, .707)); p = Vector((-.707, .707)); H = Vector((.36, .36)); S = lin(-1, 1, 13)
    head = [tuple(H+p*s*.78-d*(.30*s*s)) for s in S]; W = [.05+.2*(1-abs(s))**.6 for s in S]
    return it(ribbon([(-.72, -.72), (.42, .42)], .17, caps=True)) + it(ribbon(head, W)) + it(ribbon([(-.72, -.72), (-.45, -.45)], .21), 'B', 1)
def E_swing():
    pts = arc(0, -.45, .78, 150, 30, 24); I = it(ribbon(pts, .15))
    for e, q in ((pts[-1], pts[-2]), (pts[0], pts[1])):
        e = Vector(e); t = (e-Vector(q)).normalized(); n = Vector((-t.y, t.x)); I += it([[tuple(e+t*.3), tuple(e+n*.22), tuple(e-n*.22)]])
    return I + it([circ(.24, 24, 0, -.42)], 'A', 0) + it([circ(.1, 16, 0, -.42)], 'B', 1)
def E_boot():
    boot = [(-.42, .78), (.12, .78), (.12, .16), (.3, .06)] + arc(.5, -.24, .26, 105, -10, 10) + [(.76, -.5), (-.42, -.5)]
    return it([boot]) + it([rrect(1.3, .2, .08, 4, .13, -.6)], 'B', 0) + it(ribbon([(-.45, .55), (.12, .55)], .08), 'B', 1)
def E_tunnel():
    pts = [(-.62, -.62), (-.62, 0)] + arc(0, 0, .62, 180, 0, 18)[1:-1] + [(.62, 0), (.62, -.62)]
    return it(ribbon(pts, .18)) + it(ribbon([(-.9, -.72), (.9, -.72)], .1), 'B', 0) + it(ribbon([(-.32, -.28), (.18, -.28)], .13)) + it([[(.1, -.08), (.42, -.28), (.1, -.48)]])
def E_thermo():
    return (it([capsule(0, -.35, 0, .62, .17)]) + it([circ(.3, 28, 0, -.52)]) + it([capsule(0, -.5, 0, .3, .07)], 'Plastic_Red', 1)
            + it([circ(.18, 24, 0, -.52)], 'Plastic_Red', 1) + sum([it(ribbon([(.26, z), (.46, z)], .07)) for z in (.05, .28, .5)], []))
def E_shield():
    return it([shield()]) + it(ribbon([(0, .58), (0, -.62)], .14), 'B', 1) + it(ribbon([(-.42, .3), (.42, .3)], .14), 'B', 1)
def E_tap(): return it([star(.22, .5, 8, -.22, .2)]) + it([star(.16, .38, 8, .44, -.4)], 'B', 0)
def E_rock():
    left = [(.05, -.55), (-.7, -.55), (-.82, .1), (-.35, .65), (0, .677), (-.1, .35), (.1, .05), (-.06, -.25)]
    right = [(0, .677), (.3, .7), (.82, .2), (.65, -.55), (.05, -.55), (-.06, -.25), (.1, .05), (-.1, .35)]
    return it([T2(left, -.07, 0, 4)]) + it([T2(right, .07, 0, -4)]) + it([star(.06, .16, 4, -.9, .65), star(.05, .13, 4, .9, -.75)], 'B', 0)
def E_eye():
    X = lin(-.9, .9, 21); top = [(x, .5*(1-(x/.9)**2)**.85) for x in X]; bot = [(x, -.5*(1-(x/.9)**2)**.85) for x in X[::-1]][1:-1]
    return it([top+bot]) + it([circ(.36, 28)], 'B', 1) + it([circ(.16, 20)], 'UI_Ink', 2) + it([circ(.07, 12, .12, .12)], 'A', 3)
def E_pouch():
    return (it([circ(.56, 36, 0, -.24)]) + it([[(-.2, .2), (.2, .2), (.28, .46), (-.28, .46)]]) + it([[(-.45, .78), (.45, .78), (.22, .46), (-.22, .46)]])
            + it(ribbon([(-.3, .4), (.3, .4)], .12), 'B', 1) + tx('$', .55, 0, -.28, 'B', 1))
def E_bulb():
    I = it([circ(.42, 32, 0, .18)]) + it([[(-.26, -.12), (.26, -.12), (.2, -.42), (-.2, -.42)]]) + it([rrect(.42, .26, .08, 4, 0, -.55)], 'B', 0)
    for a in (10, 50, 90, 130, 170):
        c, s = math.cos(rad(a)), math.sin(rad(a)); I += it([capsule(.56*c, .18+.56*s, .76*c, .18+.76*s, .06)])
    return I
def E_clover():
    I = []
    for a in (45, 135, 225, 315): I += it([circ(.27, 24, .28*math.cos(rad(a)), .12+.28*math.sin(rad(a)))])
    return I + it(ribbon([(0, .1), (.1, -.4), (.28, -.82)], .11, caps=True)) + it([circ(.12, 16, 0, .12)], 'B', 1)
def E_vase():
    return (it([vase_outline()]) + it(ribbon([(.22, .52), (.56, .44), (.6, .18), (.45, .05)], .09)) + it(ribbon([(-.22, .52), (-.56, .44), (-.6, .18), (-.45, .05)], .09))
            + it([rrect(.9, .12, .05, 4, 0, -.12)], 'B', 1) + it([rrect(.7, .07, .03, 4, 0, -.42)], 'B', 1))
def E_X():
    return it([capsule(-.5, -.5, .5, .5, .13), capsule(-.5, .5, .5, -.5, .13)], 'Plastic_Red', 1) + it([circ(.07, 12, x, z) for x, z in ((-.88, -.82), (-.66, -.88), (-.44, -.84))], 'A', 0)
def E_gem():
    return (it([[(-.75, .25), (.75, .25), (0, -.8)]]) + it([[(-.75, .25), (-.42, .62), (.42, .62), (.75, .25)]], 'Paint_White', 0)
            + it(ribbon([(-.4, .25), (0, -.8)], .05) + ribbon([(.4, .25), (0, -.8)], .05) + ribbon([(-.42, .62), (-.2, .25)], .05) + ribbon([(.42, .62), (.2, .25)], .05) + ribbon([(-.75, .25), (.75, .25)], .05), 'B', 1))
def E_magnet():
    pts = [(-.45, .55), (-.45, 0)] + arc(0, 0, .45, 180, 360, 18)[1:-1] + [(.45, 0), (.45, .55)]
    return it(ribbon(pts, .3), 'Plastic_Red', 0) + it([rrect(.32, .22, .04, 4, -.45, .62), rrect(.32, .22, .04, 4, .45, .62)], 'A', 1) + it(ribbon([(-.15, .62), (.0, .4), (.15, .62)], .07), 'A', 0)
def E_tag():
    tag = [(-.78, 0), (-.42, .42), (.78, .42), (.78, -.42), (-.42, -.42)]
    return it([T2(tag, a=-18)]) + it([T2([circ(.09, 14, -.44, 0)][0], a=-18)], 'UI_Ink', 1) + tx('$', .62, .2, -.07, 'B', 1)
def E_flame(): return it([flame(.82, 0, 0)], 'Coral_Orange', 0) + it([flame(.46, .03, -.3, lean=.1)], 'Paint_Lemon', 1)
def E_cross():
    I = it(ribbon(arc(0, 0, .55, 0, 360, 40)[:-1], .14, closed=True))
    for a in (0, 90, 180, 270):
        c, s = math.cos(rad(a)), math.sin(rad(a)); I += it([capsule(.3*c, .3*s, .86*c, .86*s, .07)])
    return I + it([circ(.13, 16)], 'Plastic_Red', 1)
def E_column():
    return (it([rrect(1.05, .16, .04, 4, 0, .66)]) + it([[(-.4, .58), (.4, .58), (.32, .46), (-.32, .46)]]) + it([rrect(.6, .95, .02, 2, 0, -.02)])
            + it([rrect(.95, .14, .03, 4, 0, -.56), rrect(1.15, .13, .03, 4, 0, -.72)]) + sum([it(ribbon([(x, .38), (x, -.42)], .07), 'B', 1) for x in (-.17, 0, .17)], []))
def E_anvil():
    a = [(-.88, .38), (.62, .38), (.62, .16), (.22, .06), (.22, -.34), (.48, -.52), (-.48, -.52), (-.22, -.34), (-.22, .06), (-.5, .14), (-.88, .3)]
    return it([a]) + it([star(.05, .14, 4, -.25, .7), star(.04, .11, 4, .15, .82), star(.05, .13, 4, .5, .66)], 'Paint_Lemon', 0)
def E_hammer():
    return it(ribbon([(-.6, -.7), (.18, .2)], .17, caps=True), 'Wood', 0) + it([T2(rrect(.86, .36, .06, 4), .26, .32, 45)], 'A', 1)
def E_ticket():
    pts = [(-.75, .45), (.75, .45), (.75, .17)] + arc(.75, 0, .17, 90, 270, 12)[1:-1] + [(.75, -.17), (.75, -.45), (-.75, -.45), (-.75, -.17)] + arc(-.75, 0, .17, -90, 90, 12)[1:-1] + [(-.75, .17)]
    return it([T2(pts, a=-14)]) + tx('%', .5, 0, -.02, 'B', 1)
def E_coins():
    I = []
    for i, (z, x) in enumerate(((-.62, -.18), (-.38, -.12), (-.14, -.22), (.1, -.14))): I += it([rrect(.86, .2, .1, 4, x, z)], 'A', 0) + it(ribbon([(x-.3, z), (x+.3, z)], .04), 'B', 1)
    return I + it([arrow_up(.16, .42, .9, .32, .32)], 'B', 0) + it([[(.38, -.15), (.58, -.15), (.58, .1), (.38, .1)]], 'B', 0)
def E_wave():
    curl = [(-.8, -.3), (-.5, -.1), (-.2, .18), (.1, .42), (.4, .48), (.62, .32), (.62, .1), (.46, .02), (.34, .14)]
    W = [.1, .14, .18, .2, .2, .18, .15, .12, .08]
    return it(ribbon(curl, W)) + it(ribbon([(x, -.62+.08*math.sin(x*7)) for x in lin(-.8, .8, 16)], .12), 'B', 0)
def E_scallop():
    fan = [(0, -.62)] + [((.08+.8*(1+.08*abs(math.sin(rad(a)*9)))) * math.cos(rad(a)) * .95, -.55+(.8*(1+.08*abs(math.sin(rad(a)*9))))*math.sin(rad(a))) for a in lin(12, 168, 40)]
    I = it([fan]) + it([[(-.36, -.42), (.36, -.42), (.24, -.78), (-.24, -.78)]])
    for a in lin(30, 150, 7): I += it(ribbon([(0, -.55), (.68*math.cos(rad(a)), -.55+.68*math.sin(rad(a)))], .06), 'B', 1)
    return I
def E_key():
    I = it(ribbon(arc(-.45, 0, .28, 0, 360, 28)[:-1], .15, closed=True)) + it(ribbon([(-.18, 0), (.82, 0)], .15)) + it([[(.5, 0), (.63, 0), (.63, -.32), (.5, -.32)], [(.7, 0), (.82, 0), (.82, -.22), (.7, -.22)]])
    return [(e[0], T2(e[1], a=28), e[2], e[3]) for e in I] + it([circ(.1, 14, *T2([(-.45, 0)], a=28)[0])], 'B', 1)
def E_spiral():
    N = 80; T = 4.2*math.pi; th = [T*i/(N-1) for i in range(N)]; rr = lambda t: .05+.78*(t/T)**1.25
    pts = [(rr(t)*math.cos(-t), rr(t)*math.sin(-t)) for t in th]
    I = it(ribbon(pts, [.05+.15*(i/(N-1)) for i in range(N)], caps=True))
    for t in th[30::5]: I += it(ribbon([(rr(t)*.80*math.cos(-t), rr(t)*.80*math.sin(-t)), (rr(t)*1.12*math.cos(-t), rr(t)*1.12*math.sin(-t))], .045), 'B', 1)
    return I
def E_mushroom():
    cap = [(.82*math.cos(rad(a)), -.05+.6*math.sin(rad(a))) for a in lin(0, 180, 24)] + [(-.6, -.14), (.6, -.14)][::-1][::-1]
    return it([cap]) + it([rrect(.34, .62, .1, 4, 0, -.42)], 'Paint_White', 0) + it([circ(.11, 14, -.36, .2), circ(.14, 14, .12, .34), circ(.09, 12, .46, .1)], 'B', 1)
def E_wheel():
    I = it(ribbon(arc(0, 0, .5, 0, 360, 40)[:-1], .13, closed=True))
    for a in range(0, 360, 45):
        c, s = math.cos(rad(a)), math.sin(rad(a)); I += it([capsule(.12*c, .12*s, .8*c, .8*s, .055), circ(.1, 14, .84*c, .84*s)])
    return I + it([circ(.18, 20)], 'B', 1)
def E_crystals():
    c = [(-.2, -.72), (.2, -.72), (.22, .42), (0, .82), (-.22, .42)]
    I = it([c]) + it([T2(c, -.3, -.12, 24, .72), T2(c, .32, -.15, -22, .66)])
    return I + it(ribbon([(0, -.62), (0, .72)], .05) + ribbon([(-.22, .42), (.22, .42)], .05), 'B', 1)
def E_gear(): return it([gear2d(.82, .64, 10)]) + it([circ(.3, 24)], 'B', 1) + it([circ(.12, 16)], 'UI_Ink', 2)
def E_heart(): return it([heart(.95)]) + it(ribbon(arc(-.36, .32, .26, 160, 95, 8), .1), 'Paint_White', 1)
def E_question(): return tx('?', 1.3, 0, 0)
def E_crown():
    c = [(-.75, -.42), (-.82, .45), (-.4, .05), (0, .62), (.4, .05), (.82, .45), (.75, -.42)]
    return it([c]) + it([rrect(1.56, .24, .06, 4, 0, -.5)], 'B', 1) + it([circ(.1, 14, x, z) for x, z in ((-.82, .5), (0, .68), (.82, .5))], 'B', 1) + it([circ(.08, 12, x, -.5) for x in (-.45, 0, .45)], 'Plastic_Red', 2)
def E_anchor():
    I = it(ribbon([(0, .58), (0, -.62)], .15)) + it(ribbon(arc(0, .74, .15, -90, 270, 20)[:-1], .1, closed=True)) + it(ribbon([(-.36, .38), (.36, .38)], .13, caps=True))
    I += it(ribbon(arc(0, -.12, .56, 205, 335, 20), .15))
    for a, sgn in ((205, -1), (335, 1)):
        x, z = .56*math.cos(rad(a)), -.12+.56*math.sin(rad(a)); I += it([[(x-.14*sgn, z-.02), (x+.1*sgn, z-.06), (x-.03*sgn, z+.22)]])
    return I
def E_star(): return it([star(.36, .86, 5)])
def E_arrowup(): return it([arrow_up()])

KNACK_EMB = {'grip': E_pick, 'swing': E_swing, 'footing': E_boot, 'rat': E_tunnel, 'hardened': E_thermo, 'hide': E_shield, 'tap': E_tap, 'breaker': E_rock,
             'eye': E_eye, 'pockets': E_pouch, 'lamp': E_bulb, 'strike': E_clover, 'relic': E_vase, 'nose': E_X, 'cutter': E_gem, 'magnetic': E_magnet,
             'haggle': E_tag, 'hands': E_flame, 'hunter': E_cross, 'patron': E_column, 'blast': E_anvil, 'eye2': E_hammer, 'coupon': E_ticket, 'interest': E_coins}
SET_EMB = {'beachcomber': E_scallop, 'clayfolk': E_vase, 'smugglers': E_key, 'fossils': E_spiral, 'embers': E_flame, 'glowmoss': E_mushroom,
           'fleet': E_wheel, 'crystal': E_crystals, 'machine': E_gear, 'heart': E_heart, 'oddities': E_question, 'treasure': E_crown}
TREE = {'dig': ('UI_Dig', 'UI_DigDeep'), 'find': ('UI_Find', 'UI_FindDeep'), 'trade': ('UI_Trade', 'UI_TradeDeep')}

# ================================================================ 3D helpers
def flatten(p):
    for q in p:
        if isinstance(q, (list, tuple)): yield from flatten(q)
        elif q is not None: yield q
def emboss(items, s, y0, mats, cx=0, cz=0, d=.006, step=.0025, c=.0012, poke=0):
    """Raise 2D emblem items on a face that sits at y=y0 (front = -Y)."""
    P = []
    for e in items:
        if e[0] == 'p':
            _, pts, mk, k = e; m = mats.get(mk, mk)
            P.append(slab([(cx+x*s, cz+z*s) for x, z in pts], d, m, loc=(0, y0-d/2-k*step, 0), c=min(c, d*.4), poke=poke))
        else:
            _, t, h, x, z, mk, k = e; m = mats.get(mk, mk)
            P.append(text(t, h*s, d, m, loc=(cx+x*s, y0-k*step, cz+z*s)))
    return P
def disc_y(r, t, m, loc=(0, 0, 0), n=48, c=.003, poke=2):
    """Coin-like disc facing -Y, built from concentric rings so baked AO stays smooth on the big flat faces."""
    c = min(c, t*.45, r*.3); h = t/2; F = [(r*k, -h) for k in (.0, .2, .4, .6, .8)] + [(r-c, -h), (r, -h+c), (r, h-c), (r-c, h)] + [(r*k, h) for k in (.8, .6, .4, .2, .0)]
    F[0] = (0, -h); F[-1] = (0, h)
    return lat(F, m, loc, (90, 0, 0), max(n, 48), angle=40)
def torus_y(R_, r, m, loc=(0, 0, 0), n=48, k=10): return ring_(R_, r, m, loc, (90, 0, 0), n, k)
def cone(r, h, m, loc=(0, 0, 0), rot=(0, 0, 0), n=16, r2=0.0): return cyl('cn', r, h, m, loc, rot, 0, 1, n, r2)
def bail(top, m='Brass', R_=.013, r=.0034):
    x, y, z = top; return [torus_y(R_, r, m, (x, y, z+R_*.85), 24, 8)]
def star3d(outline, hf, hb, m, loc=(0, 0, 0), rot=(0, 0, 0)):
    V = [(x, 0, z) for x, z in outline]; n = len(V); V += [(0, -hf, 0), (0, hb, 0)]
    F = [(i, (i+1) % n, n) for i in range(n)] + [((i+1) % n, i, n+1) for i in range(n)]
    return xform(raw(V, F, m, 1), loc, rot)
def rot_all(P, rot=(0, 0, 0), loc=(0, 0, 0)):
    for o in flatten(P): xform(o, loc, rot)
    return P
def hexcol(h): return tuple(int(h[i:i+2], 16)/255 for i in (1, 3, 5))
def lum(h): r, g, b = hexcol(h); return .2126*r+.7152*g+.0722*b
def shade(h, k):
    r, g, b = hexcol(h); return '#%02X%02X%02X' % tuple(max(0, min(255, int(c*k*255))) for c in (r, g, b))
def tintmat(name, hx, metal=0., smooth=.78, em=0): PALETTE[name] = (hx, metal, smooth, em); return name

def ingot_mesh(m, L=.2, W=.09, H=.056, k=.78):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(L, W, H), verts=bm.verts)
    for v in bm.verts:
        if v.co.z > 0: v.co.x *= k; v.co.y *= k*.9
        v.co.z += H/2
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.006, segments=2, affect='EDGES', profile=.5)
    me = bpy.data.meshes.new('ing'); bm.to_mesh(me); bm.free(); return smooth(link(me, 'ing', m), 40)
def helix_shell(m, mouth=None, turns=3.0, R0=.05, r0=.042, H=.13, N=70):
    pts, rr = [], []
    for i in range(N):
        t = i/(N-1); a = t*turns*TAU; R_ = R0*(1-t)**1.15+.002; pts.append((R_*math.cos(a), R_*math.sin(a), H*t**.85)); rr.append(r0*(1-t)**1.05+.003)
    o = pipe(pts, r0, m, 14, rr, 0)
    if mouth:
        p0 = Vector(pts[0]); t0 = (Vector(pts[1])-p0).normalized()
        paint(o, mouth, lambda c, n: (c-p0).length < r0*1.1 and n.dot(-t0) > .6)
    return o
def bowl_ribbed(R_, h, m, ribs=14, amp=.06, top=False):
    prof = [(0, 0), (R_*.55, h*.08), (R_*.88, h*.4), (R_, h), (R_*.9, h*1.12), (0, h*1.25)] if not top else [(0, -h*.25), (R_*.9, -h*.12), (R_, 0), (R_*.88, h*.6), (R_*.55, h*.92), (0, h)]
    o = lat(prof, m, n=72)
    def f(v):
        a = math.atan2(v.y, v.x); k = 1+amp*abs(math.cos(a*ribs/2)); return Vector((v.x*k, v.y*k, v.z))
    return deform(o, f)
def feather(L, W, vane, band=None, tip=None, shaft='UI_Cream', bands=3):
    """Flat feather facing -Y, quill down, from z=0 to L. Returns parts."""
    Z = lin(0, 1, 22); left, right = [], []
    for i, t in enumerate(Z):
        w = W*math.sin(math.pi*min(1, t*1.05))**.65*(1-.25*t)
        notch = .55 if i in (8, 15) else 1
        right.append((w*notch*1.0, L*.18+t*L*.82)); left.append((-w*.8*(.6 if i in (11,) else 1), L*.18+t*L*.82))
    out = right+left[::-1]
    v = slab(out, .006, vane, c=.002, poke=2)
    if band: paint(v, band, lambda c, n: int((c.z-L*.18)/(L*.82)*bands*2) % 2 == 1)
    if tip: paint(v, tip, lambda c, n: c.z > L*.82)
    q = pipe([(0, -.004, 0), (0, -.004, L*.5), (0, -.004, L*.98)], .0045, shaft, 8, [.0045, .003, .0012], 4)
    P = [v, q]
    for o in P: deform(o, lambda p: Vector((p.x+.03*math.sin(math.pi*p.z/L)*(p.z/L), p.y+.012*math.sin(math.pi*p.z/L), p.z)))
    return P

# ================================================================ pipeline
DONE, FALLBACK, FAILED = [], [], []
def out_path(name): return os.path.join(ICONS, name+'.png')
def finish(name, parts, view=(32, 24), pose=(0, 0, 0), fill=.80, ao=None):
    P = [o for o in flatten(parts) if o and o.type == 'MESH']
    keep = set(P)
    for ob in list(bpy.context.scene.objects):   # helpers that built a part and then dropped it
        if ob.type in ('MESH', 'CURVE', 'FONT') and ob not in keep: bpy.data.objects.remove(ob)
    for p in P: fix_normals(p)
    o = join(P, name)
    vs = [v.co for v in o.data.vertices]; lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    bake_ao([o], dist=ao or max(.02, (hi-lo).length*.2), rays=24, strength=1.0)
    render_icon(o, out_path(name), pose, view, fill=fill)

def glyph(name, polys):
    """Flat white glyph: polys are outlines in a +-1 box. Rendered at 512 and box-filtered down to 128."""
    sc = bpy.context.scene
    for p in polys: slab(p, .01, 'UI_Glyph', c=0, poke=0)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 2.3
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; co.location = (0, -5, 0); co.rotation_euler = (rad(90), 0, 0)
    sc.render.engine = 'BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples = 16
    except Exception: pass
    sc.render.resolution_x = sc.render.resolution_y = 512; sc.render.resolution_percentage = 100; sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = out_path(name)
    bpy.ops.render.render(write_still=True)
    px = load_px(out_path(name)); small = RK._down(px, 4); small[..., :3] = 1.0; save_px(out_path(name), small)

JOBS = {}
def job(name):
    def deco(fn): JOBS[name] = fn; return fn
    return deco
def add(name, fn): JOBS[name] = fn

# ================================================================ knacks / sets
def token(face, deep, emb, rim='Brass', name=None, A='UI_Cream'):
    r, t = .1, .026; P = [disc_y(r, t, rim, c=.006), disc_y(r*.84, t+.006, face, c=.002), torus_y(r*.845, .0042, 'Gold', (0, -(t/2+.003), 0), 64, 8)]
    for i in range(16):
        a = TAU*i/16; P.append(ball(.0042, 'Gold', (r*.92*math.cos(a), -t/2, r*.92*math.sin(a)), (1, .6, 1), u=8, v=5))
    P += emboss(emb(), r*.6, -(t/2+.003), {'A': A, 'B': deep, 'C': 'UI_Ink'})
    return P
def knack_job(kid, tree):
    def fn():
        face, deep = TREE.get(tree, ('UI_Dig', 'UI_DigDeep')); emb = KNACK_EMB.get(kid)
        if emb is None: FALLBACK.append('knack_'+kid); emb = lambda: tx(kid[:1].upper(), 1.2)
        finish('knack_'+kid, token(face, deep, emb), view=(22, 14))
    return fn
def medallion(sid, hx):
    r = .1; m = tintmat('UI_Set_'+sid, hx, .0, .8); md = tintmat('UI_SetDk_'+sid, shade(hx, .72), .0, .7)
    P = [slab(scallop(r, 18, .06), .02, 'Gold', c=.005), slab(circ(r*.78, 64), .026, m, c=.002), torus_y(r*.785, .004, 'UI_Cream', (0, -.0145, 0), 64, 8)]
    for sgn in (-1, 1):
        tail = [(-.026, 0), (.026, 0), (.026, -.13), (0, -.112), (-.026, -.13)]
        P.append(slab(T2(tail, sgn*.035, -.05, sgn*14), .008, md, (0, .012, 0), c=.002))
    A = 'Paint_Navy' if lum(hx) > .62 else 'UI_Cream'
    emb = SET_EMB.get(sid)
    if emb is None: FALLBACK.append('set_'+sid); emb = lambda: tx(sid[:1].upper(), 1.2)
    P += emboss(emb(), r*.56, -.0133, {'A': A, 'B': 'Gold', 'C': 'UI_Ink'})
    return P
def set_job(sid, hx): return lambda: finish('set_'+sid, medallion(sid, hx), view=(22, 14))

# ================================================================ charms
CHARMS = {}
def charm(cid):
    def deco(fn): CHARMS[cid] = fn; return fn
    return deco
@charm('sandpiper')
def _():
    P = feather(.2, .05, 'Feather_White', band='Relic_TriloLight', tip='Relic_FossilDark', bands=3)
    P += [cyl('cap', .008, .022, 'Brass', (0, -.004, .005), n=16), *bail((0, -.004, .016))]
    return rot_all(P, (0, -24, 0)), (28, 16)
@charm('penny')
def _():
    r, h = .085, .012
    P = [lat([(0, -h/2), (r*.95, -h/2), (r, -h*.3), (r, h*.3), (r*.95, h/2), (0, h/2)], 'Copper', rot=(90, 0, 0), n=64), torus_y(r*.86, .0035, 'Bronze', (0, -h/2, 0), 64, 8)]
    P += emboss(E_clover(), r*.68, -h/2, {'A': 'Bronze', 'B': 'Copper'}, d=.005)
    P += [torus_y(.014, .0035, 'Brass', (0, 0, r+.008), 24, 8)]
    return rot_all(P, (0, 0, 14)), (28, 18)
@charm('whisker')
def _():
    P = [lat([(0, 0), (.016, .0), (.018, .012), (.012, .03), (0, .034)], 'Brass', n=24), torus_y(.012, .0028, 'Brass', (0, 0, .044), 20, 8),
         ring_(.0172, .003, 'Plastic_Red', (0, 0, .004), n=24, k=8), ball(.008, 'Pink', (0, -.012, .022), u=10, v=6)]
    for i, a in enumerate((-38, -20, -4, 12, 30)):
        c, s = math.sin(rad(a)), math.cos(rad(a)); L = .17 - abs(a)*.0007
        pts = [(c*.004, 0, 0), (c*.03, -.004*i, -.05), (c*.07+c*.02, -.004*i, -.1), (c*.12+(.01 if a > 0 else -.01), 0, -L)]
        P.append(pipe(pts, .004, 'Fur_Light', 8, [.0058, .0048, .0034, .0012], 6))
    return P, (24, 14)
@charm('frost')
def _():
    P = [ball(.075, 'Relic_FrostDeep', (0, 0, 0), (1.25, .8, .8), u=32, v=20)]
    for a in range(0, 360, 60):
        c, s = math.cos(rad(a)), math.sin(rad(a)); P.append(slab(capsule(0, 0, .045*c, .045*s, .006), .004, 'Relic_FrostLight', (0, -.058, 0), c=.001, poke=0))
        P.append(slab(capsule(.028*c, .028*s, .028*c+.012*math.cos(rad(a+45)), .028*s+.012*math.sin(rad(a+45)), .004), .004, 'Relic_FrostLight', (0, -.058, 0), c=.001, poke=0))
    for x, z, rx, ry in ((-.05, .05, -20, 10), (.06, .045, 15, -10), (.0, .06, 0, 0)):
        P.append(cone(.012, .05, 'Relic_FrostLight', (x, .01, z), (rx, ry, 0), n=6))
    return P, (28, 20)
@charm('tide')
def _(): return token('Relic_GlazeTeal', 'Paint_Sky', E_wave) + bail((0, 0, .1)), (24, 14)
@charm('quill')
def _():
    P = feather(.2, .046, 'Fur_Grey', tip='Feather_Black', bands=1, shaft='UI_Cream')
    P += [cone(.0055, .03, 'Gold', (0, -.004, -.012), (180, 0, 0), 12, .0045), ring_(.006, .0015, 'BrassDark', (0, -.004, .0), n=16, k=6)]
    return rot_all(P, (0, -32, 0)), (28, 16)
@charm('barnacle')
def _():
    P = [slab(shield(.1), .02, 'Brass', c=.005), slab(shield(.084), .024, 'Relic_GlazeBlue', (0, 0, .004), c=.002)]
    for x, z, r in ((-.028, .04, .016), (.03, .035, .013), (0, -.005, .02), (-.03, -.035, .012), (.026, -.03, .011), (.0, -.065, .009)):
        P.append(lat([(0, 0), (r, 0), (r*.62, r*.9), (r*.36, r*.95), (r*.3, r*.5), (0, r*.45)], 'Relic_Barnacle', (x, -.012, z), (90, 0, 0), 12))
    return P + bail((0, 0, .075)), (24, 16)
@charm('ember')
def _():
    P = [slab(heart(.09), .045, 'Basalt', c=.012), slab(heart(.06, 0, .004), .05, 'Relic_FireOpal', c=.008, poke=0)]
    for pts in ([(-.05, .03), (-.03, .01), (-.035, -.02)], [(.055, .02), (.035, .0), (.04, -.03)]):
        P += [slab(o, .046, 'Relic_SalamanderGlow', c=.001, poke=0) for o in ribbon(pts, .006)]
    return P + bail((0, 0, .075)), (24, 16)
@charm('moth')
def _():
    P = [ball(.014, 'Relic_SporeStem', (0, 0, .0), (1, 1, 3.2), u=16, v=12), ball(.013, 'Relic_SporeStem', (0, 0, .05))]
    for sgn in (-1, 1):
        up = [(0, .0), (.035, .06), (.09, .065), (.1, .03), (.05, -.005)]; lo = [(0, -.005), (.06, -.015), (.07, -.05), (.035, -.065), (.0, -.03)]
        for w, sp in ((up, [(.07, .04, .013)]), (lo, [(.045, -.04, .01)])):
            wo = [(sgn*x, z) for x, z in w]; P.append(slab(wo, .004, 'Relic_GlazeCream', (0, .002, .01), (0, 0, sgn*-12), c=.0015, poke=1))
            for x, z, r in sp: P.append(slab(circ(r, 16, sgn*x, z), .005, 'UI_Mint', (0, -.0005, .01), (0, 0, sgn*-12), c=.001, poke=0))
        P.append(pipe([(sgn*.004, -.004, .058), (sgn*.015, -.008, .08), (sgn*.03, -.004, .095)], .0018, 'Relic_FossilDark', 6, None, 4))
    return P, (20, 14)
@charm('rose')
def _():
    P = [torus_y(.09, .008, 'Brass', n=64), disc_y(.088, .01, 'Paint_Navy')]
    P.append(star3d(star(.018, .085, 4), .016, .004, 'Gold', (0, -.006, 0)))
    P.append(star3d(star(.012, .05, 4, a0=45), .011, .004, 'UI_Steelish', (0, -.005, 0)))
    P.append(star3d([(0, .095), (-.012, .07), (.012, .07)], .006, .004, 'Plastic_Red', (0, -.004, 0)))
    return P + bail((0, 0, .098)), (24, 16)
@charm('lodestone')
def _():
    s_ = helix_shell('Gunmetal', 'Iron', 3.0, .05, .042, .13)
    paint(s_, 'Plastic_Red', lambda c, n: c.z > .085)
    paint(s_, 'UI_Steelish', lambda c, n: .06 < c.z <= .085)
    P = [s_]; R_ = random.Random(4)
    for i in range(16):
        a = R_.uniform(-2.4, .6); rr = R_.uniform(.045, .07); x, z = .05+rr*math.cos(a)*.9, rr*math.sin(a)*.8
        P.append(cb((.022, .003, .003), 'SteelDark', (x, R_.uniform(-.03, .0), z), (R_.uniform(-30, 30), -math.degrees(a)+R_.uniform(-25, 25), 0), c=.001))
    return rot_all(P, (0, 0, -30)), (30, 22)
@charm('ticket')
def _():
    zig = lambda x0, sgn: [(x0+sgn*(.008 if i % 2 else 0), z) for i, z in enumerate(lin(.045, -.045, 9))]
    out = [(-.08, .045), (.08, .045)] + zig(.08, -1)[1:-1] + [(.08, -.045), (-.08, -.045)] + zig(-.08, 1)[::-1][1:-1]
    P = [slab(out, .004, 'Paint_Lemon', c=.001, poke=2)]
    P += [slab(o, .0046, 'Plastic_Red', c=.001, poke=0) for o in ribbon([(-.066, .033), (.066, .033), (.066, -.033), (-.066, -.033)], .004, closed=True)]
    P += emboss(E_flame(), .028, -.002, {}, cx=-.04, d=.003)
    P += [text('HOT', .026, .003, 'Plastic_Red', (.018, -.002, -.004))]
    P += [torus_y(.006, .002, 'Brass', (-.064, -.002, .03), 16, 6)]
    for o in flatten(P): deform(o, lambda p: Vector((p.x, p.y+6*p.x*p.x, p.z)))
    return rot_all(P, (0, -12, 4)), (24, 22)
@charm('monocle')
def _():
    P = [torus_y(.05, .0065, 'Gold', n=64), disc_y(.05, .004, 'Glass', c=.001)]
    pts = [(.035, .0, -.036)] + [(.04+.03*math.sin(t*2.2), .004*math.sin(t*5), -.04-.07*t) for t in lin(0, 1, 9)][1:]
    P.append(pipe(pts, .0022, 'Gold', 6, None, 4)); P.append(cb((.02, .004, .004), 'Gold', (pts[-1][0], 0, pts[-1][2]-.003), c=.0015))
    return P + bail((0, 0, .056), 'Gold'), (26, 14)
@charm('bellows')
def _():
    board = tear(.06, 0, .0); P = []
    for y in (-.016, .016): P.append(slab(T2(board, a=180), .008, 'Wood_Oak', (0, y, .02), c=.002))
    for i, y in enumerate(lin(-.011, .011, 5)): P.append(slab(T2(tear(.05 - .006*(i % 2)), a=180), .006, 'LeatherTan', (0, y, .025), c=.002, poke=0))
    P.append(cone(.012, .05, 'Brass', (0, 0, -.06), (180, 0, 0), 16, .004))
    for sgn in (-1, 1): P.append(slab(capsule(0, .07, 0, .11, .009), .01, 'Wood_Oak', (0, sgn*.016, .01), c=.003))
    P.append(slab(star(.008, .02, 5), .004, 'Brass', (0, -.021, .03), c=.001))
    return rot_all(P, (0, -20, 0)), (36, 18)
@charm('coin')
def _():
    r, h = .09, .014
    P = [lat([(0, -h/2), (r*.95, -h/2), (r, -h*.3), (r, h*.3), (r*.95, h/2), (0, h/2)], 'Gold', rot=(90, 0, 0), n=64), torus_y(r*.84, .004, 'Relic_GoldTrim', (0, -h/2, 0), 64, 8)]
    for i in range(20): a = TAU*i/20; P.append(ball(.0035, 'Relic_GoldTrim', (r*.92*math.cos(a), -h/2, r*.92*math.sin(a)), (1, .5, 1), u=8, v=4))
    P += emboss(E_anchor(), r*.58, -h/2, {'A': 'BrassDark', 'B': 'BrassDark'}, d=.004)
    return rot_all(P, (0, 0, 16)), (28, 18)
@charm('ribbon')
def _():
    P = [slab(scallop(.07, 22, .09), .016, 'Paint_Berry', c=.003), disc_y(.042, .022, 'Gold', c=.003), torus_y(.042, .003, 'Relic_GoldTrim', (0, -.011, 0), 48, 6)]
    for sgn in (-1, 1):
        tail = [(-.02, 0), (.02, 0), (.02, -.11), (0, -.095), (-.02, -.11)]; P.append(slab(T2(tail, sgn*.028, -.035, sgn*12), .007, 'Paint_Berry', (0, .01, 0), c=.002))
        P.append(slab(T2([(-.006, 0), (.006, 0), (.006, -.1), (-.006, -.1)], sgn*.028, -.035, sgn*12), .008, 'Paint_White', (0, .009, 0), c=.001, poke=0))
    P += emboss(E_star(), .03, -.011, {'A': 'Paint_Berry'}, d=.004)
    return P, (22, 14)
@charm('cog')
def _():
    P = gear(.085, 12, .02, 'Brass', hub='Relic_GlazeTeal', spokes=5)
    return P + bail((0, 0, .088)), (28, 18)
@charm('sock')
def _():
    pts = [(0, 0, .17), (0, 0, .11), (0, 0, .06), (.008, 0, .022), (.035, 0, .004), (.075, 0, .0), (.105, 0, .002)]
    rr = [.031, .03, .029, .028, .027, .025, .018]
    s = pipe(pts, .03, 'Paint_White', 18, rr, 5)
    paint(s, 'Cloth_Red', lambda c, n: c.z > .06 and int(c.z/.022) % 2 == 0)
    paint(s, 'Paint_Sky', lambda c, n: c.x > .085 or (c.z < .03 and c.x < .012))
    P = [s, ring_(.031, .007, 'Paint_White', (0, 0, .168), n=32, k=8)]
    P += [xform(o, (-.02, -.035, .15), (0, 0, 0)) for o in feather(.09, .022, 'Feather_Teal', tip='Feather_Blue', bands=1)]
    return P, (30, 16)
@charm('wind')
def _():
    P = []
    for i, (m, z0, L, R_, y) in enumerate((('Paint_Sky', .03, .11, .026, -.004), ('Paint_Mint', -.01, .14, .03, 0), ('Relic_FrostLight', -.05, .09, .022, .004))):
        st = [(-.09+L*t, y, z0) for t in lin(0, 1, 6)]; cx, cz = -.09+L, z0+R_
        sp = [(cx+R_*(1-.55*u)*math.cos(rad(-90+400*u)), y, cz+R_*(1-.55*u)*math.sin(rad(-90+400*u))) for u in lin(0, 1, 16)][1:]
        pts = st+sp; n = len(pts); P.append(pipe(pts, .006, m, 10, [.003+.006*math.sin(math.pi*min(1, k/(n-1)*1.2)) + .001 for k in range(n)], 3))
    P.append(ball(.016, 'UI_Pearl', (-.1, 0, -.01)))
    return P + bail((-.1, 0, .004)), (16, 12)
@charm('bell')
def _():
    prof = [(0, .095), (.022, .094), (.04, .085), (.05, .06), (.054, .02), (.06, -.01), (.068, -.03), (.07, -.04), (.064, -.044), (0, -.044)]
    P = [lat(prof, 'Brass', n=48), ring_(.069, .006, 'BrassDark', (0, 0, -.04), n=48, k=8), ring_(.014, .004, 'BrassDark', (0, 0, .102), (90, 0, 0), 20, 8)]
    for a in (-100, -40, 20):
        c, s = math.cos(rad(a)), math.sin(rad(a)); x, y = .056*c, .056*s
        P.append(cyl('pw', .014, .008, 'Glass', (x, y, .01), (0, 0, 0), 0, 1, 20))
        P[-1].data.transform(Matrix.Translation((x, y, .01)) @ Vector((c, s, 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Translation((-x, -y, -.01))); P[-1].data.update()
        tr = ring_(.015, .003, 'BrassDark', (0, 0, 0), (0, 0, 0), 24, 6); tr.data.transform(Matrix.Translation((x*1.04, y*1.04, .01)) @ Vector((c, s, 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4()); tr.data.update(); P.append(tr)
    for i in range(16): a = TAU*i/16; P.append(ball(.0028, 'BrassDark', (.06*math.cos(a), .06*math.sin(a), -.024)))
    return P, (28, 18)
@charm('splinter')
def _():
    o = lat([(0, -.07), (.026, -.055), (.024, .07), (0, .11)], 'Relic_Prism', n=6, angle=1)
    cols = ['Relic_RbRed', 'Relic_RbOrange', 'Relic_RbYellow', 'Relic_RbGreen', 'Relic_RbBlue', 'Relic_RbViolet']
    for k, m in enumerate(cols): paint(o, m, lambda c, n, k=k: int(((math.atan2(c.y, c.x)/TAU*6)+6.5) % 6) == k and c.z > -.04)
    P = [o, pipe([(.026*math.cos(t*TAU*2.5), .026*math.sin(t*TAU*2.5), -.06+.04*t) for t in lin(0, 1, 30)], .0025, 'Brass', 6, None, 0)]
    P += [ring_(.01, .003, 'Brass', (0, 0, -.08), (90, 0, 0), 20, 6)]
    rot_all(P, (0, 180, 0)); return P, (28, 16)
@charm('clampearl')
def _():
    bot = bowl_ribbed(.075, .03, 'UI_Shell'); paint(bot, 'Relic_Nacre', lambda c, n: n.z > .55 and c.z > .025)
    top = bowl_ribbed(.075, .03, 'UI_Shell', top=True); paint(top, 'Relic_Nacre', lambda c, n: n.z < -.55)
    xform(top, (0, 0, .03)); top.data.transform(Matrix.Translation((0, .07, .036)) @ Matrix.Rotation(rad(-62), 4, 'X') @ Matrix.Translation((0, -.07, -.036))); top.data.update()
    P = [bot, top, ball(.024, 'UI_Pearl', (0, -.005, .052))]
    return P, (26, 28)
@charm('hermit')
def _():
    s = helix_shell('Coral_Orange', 'UI_Shell', 2.8, .05, .04, .12)
    P = [s]
    for sgn in (-1, 1):
        P += [ball(.013, 'Plastic_Red', (.05+sgn*.012, -.035, .0), (1.2, 1, .8)), cone(.004, .016, 'Plastic_Red', (.05+sgn*.012+.006, -.05, .004), (80, 0, 0), 8),
              pipe([(.05+sgn*.008, -.02, .01), (.05+sgn*.014, -.03, .04)], .0022, 'Plastic_Red', 6, None, 0), ball(.0055, 'Eye_Pupil', (.05+sgn*.014, -.03, .043))]
    return rot_all(P, (0, 0, -30)), (30, 22)
@charm('whisper')
def _():
    P = emboss(E_scallop(), .085, .008, {'A': 'UI_Shell', 'B': 'UI_ShellDeep'}, d=.016, c=.004, poke=2)
    P += [ball(.016, 'UI_Mint', (0, -.02, -.035))]
    for k, R_ in enumerate((.072, .092)):
        P += [slab(o, .005, 'UI_Mint', (0, -.004, 0), c=.0012, poke=0) for o in ribbon(arc(0, -.045, R_, 55, 125, 12), .006, caps=True)]
    return P, (20, 14)

def charm_job(cid):
    def fn():
        b = CHARMS.get(cid)
        if b is None: FALLBACK.append('charm_'+cid); finish('charm_'+cid, token('Relic_GlazeTeal', 'Paint_Navy', lambda: tx(cid[:1].upper(), 1.2)) + bail((0, 0, .1))); return
        r = b(); parts, view = r[0], r[1]; pose = r[2] if len(r) > 2 else (0, 0, 0)
        finish('charm_'+cid, parts, view, pose)
    return fn

# ================================================================ projects
def lift(depth, plate):
    w, d, h = .16, .14, .22; P = []
    for x in (-w/2, w/2):
        for y in (-d/2, d/2): P.append(cb((.016, .016, h), 'Paint_Navy', (x, y, h/2), c=.003))
    for z in (0, h):
        for y in (-d/2, d/2): P.append(cb((w+.016, .016, .016), 'Paint_Navy', (0, y, z), c=.003))
        for x in (-w/2, w/2): P.append(cb((.016, d, .016), 'Paint_Navy', (x, 0, z), c=.003))
    P.append(cb((w, d, .01), 'Boardwalk', (0, 0, .006), c=.002))
    for x in lin(-w/2+.03, w/2-.03, 4): P.append(cyl('b', .0035, h, 'UI_Steelish', (x, -d/2, h/2), n=8, bv=0))
    for y in lin(-d/2+.03, d/2-.03, 3): P.append(cyl('b', .0035, h, 'UI_Steelish', (w/2, y, h/2), n=8, bv=0))
    P.append(cb((w+.04, d+.04, .014), 'Awning_Red', (0, 0, h+.014), c=.004))
    P += [torus_y(.035, .006, 'Brass', (0, 0, h+.07), 32, 8), cyl('ax', .008, .02, 'BrassDark', (0, 0, h+.07), (90, 0, 0), n=12, bv=0)]
    for a in (0, 45, 90, 135): P.append(cb((.066, .004, .004), 'Brass', (0, 0, h+.07), (0, a, 0), c=0))
    P += [cb((.012, .012, .04), 'Paint_Navy', (0, 0, h+.035), c=.002), cyl('cab', .0025, .08, 'Rope', (0, 0, h+.14), n=8, bv=0)]
    P += [cb((.13, .008, .045), plate, (0, -d/2-.01, .06), c=.003), text(f'{depth:g}m', .024, .004, 'Paint_White', (0, -d/2-.014, .06))]
    return P
def museum(wing=None):
    P = [cb((.27, .17, .016), 'Marble_Cream', (0, 0, .008), c=.002), cb((.25, .15, .016), 'Marble_Cream', (0, 0, .024), c=.002), cb((.23, .13, .01), 'Stone_Warm', (0, 0, .037), c=.002)]
    for x in (-.08, -.027, .027, .08):
        P.append(lat([(.012, 0), (.012, .1), (.016, .104), (.016, .112)], 'Marble_Cream', (x, -.048, .042), n=16))
    P += [cb((.2, .06, .11), 'Plaster', (0, .025, .097), c=.002), cb((.04, .006, .07), 'Wood_Walnut', (0, -.006, .077), c=.002)]
    P += [cb((.235, .135, .022), 'Marble_Cream', (0, 0, .165), c=.002), slab([(-.122, 0), (.122, 0), (0, .065)], .135, 'Marble_Cream', (0, 0, .176), c=.003),
          slab([(-.09, .006), (.09, .006), (0, .048)], .004, 'Paint_Sky', (0, -.0685, .176), c=.001, poke=0)]
    P += [slab([(-.13, 0), (.13, 0), (0, .07)], .145, 'Shingle', (0, .006, .186), c=.003)]
    if wing:
        sx = 1 if wing == 'E' else -1; x0 = sx*.19
        P += [cb((.12, .1, .11), 'Plaster', (x0, .02, .095), c=.002), cb((.13, .11, .016), 'Marble_Cream', (x0, .02, .156), c=.002), cb((.14, .17, .016), 'Marble_Cream', (x0, 0, .008), c=.002)]
        for x in (x0-.035, x0+.035): P.append(lat([(.01, 0), (.01, .1), (.013, .104), (.013, .11)], 'Marble_Cream', (x, -.04, .016), n=16))
        P += [cyl('pole', .003, .12, 'Brass', (x0, .02, .22), n=8, bv=0), slab([(0, 0), (.05*sx, -.012), (0, -.026)], .004, 'Paint_Sunset', (x0, .02, .275), c=.001)]
        P += [disc_y(.03, .008, 'Paint_Seafoam', (x0, -.034, .1)), text(wing, .03, .004, 'Paint_White', (x0, -.038, .1))]
    return P
def furnace(numeral):
    P = [cb((.17, .13, .17), 'Clay', (0, .01, .085), c=.008)]
    for i, z in enumerate(lin(.02, .16, 7)): P.append(cb((.172, .132, .004), 'Terracotta', (0, .01, z), c=0))
    mouth = [(-.04, 0), (.04, 0)] + arc(0, .05, .04, 0, 180, 12)[1:-1] + [(-.04, .05)]
    P += [slab(T2(mouth, s=1.25), .01, 'Basalt', (0, -.055, .03), c=.002), slab(T2(mouth, s=.95), .012, 'Lava', (0, -.056, .036), c=.002, poke=0)]
    for x in ((.045,) if numeral != 'III' else (.045, -.035)):
        P += [cb((.05, .05, .13), 'Stone_Dark', (x, .03, .22), c=.004), cb((.06, .06, .012), 'Stone_Dark', (x, .03, .285), c=.003)]
    P += [cb((.07, .008, .032), 'Brass', (-.03, -.058, .145), c=.003), text(numeral, .022, .004, 'UI_Ink', (-.03, -.062, .145))]
    an = emboss(E_anvil(), .055, .022, {'A': 'Iron_Cast', 'B': 'Iron_Cast'}, d=.045, c=.004)
    P += rot_all([o for o in an if o.data.materials[0].name.startswith('Iron')], (0, 0, 20), (-.1, -.09, .03))
    P += [cb((.05, .03, .025), 'WoodDark', (-.1, -.09, .0), c=.004)]
    return P
def board(numeral):
    P = [cb((.22, .012, .15), 'Cork', (0, 0, .13), c=.003)]
    for z in (.055, .205): P.append(cb((.236, .018, .014), 'Wood', (0, 0, z), c=.003))
    for x in (-.11, .11): P.append(cb((.014, .018, .25), 'Wood', (x, 0, .1), c=.003))
    for x, z, a, m in ((-.06, .14, -6, 'Paper'), (.035, .155, 5, 'Paint_Lemon'), (.0, .09, -3, 'Paper_Old'), (.07, .095, 8, 'Paper')):
        P.append(cb((.06, .003, .05), m, (x, -.008, z), (0, a, 0), c=.001)); P.append(ball(.006, 'Plastic_Red', (x, -.013, z+.018)))
        for k in range(3): P.append(cb((.036, .001, .003), 'Ink', (x, -.0098, z-.006-.008*k), (0, a, 0), c=0))
    P += [text('$', .024, .003, 'UI_Money', (-.06, -.0105, .136), (0, 6, 0))]
    P += [cb((.07, .01, .034), 'Brass', (0, -.006, .235), c=.003), text(numeral, .022, .004, 'UI_Ink', (0, -.011, .235))]
    return P
def burrow():
    m = ball(.13, 'Loam', (0, 0, 0), (1.3, 1, .95), u=40, v=24); cap(m, 0.0)
    P = [m]
    R_ = random.Random(3)
    for i in range(16):
        a = R_.uniform(0, TAU); r = R_.uniform(.0, .1); x, y = r*math.cos(a)*1.2, r*math.sin(a)
        z = .1235*math.sqrt(max(0, 1-(x/.169)**2-(y/.13)**2)); P.append(ball(R_.uniform(.02, .032), 'Leaf', (x, y, z-.004), (1, 1, .55), u=12, v=7))
    P += [disc_y(.045, .03, 'Leaf_Dark', (0, -.112, .048)), torus_y(.047, .008, 'Stone_Warm', (0, -.126, .048), 40, 8), ball(.006, 'Brass', (.024, -.129, .048))]
    for z in lin(.02, .076, 4): P.append(cb((.084, .003, .003), 'Leaf', (0, -.1275, z), c=0))
    P += [cyl('post', .005, .1, 'WoodDark', (.11, -.08, .05), n=8, bv=0), cb((.022, .022, .03), 'Brass', (.11, -.08, .108), c=.004), ball(.01, 'Glow_Warm', (.11, -.08, .108))]
    P += [disc_y(.02, .012, 'Glass', (-.1, -.088, .05)), torus_y(.021, .004, 'WoodDark', (-.1, -.095, .05), 24, 6)]
    return P
def charm_case():
    P = [cb((.19, .13, .03), 'Wood_Walnut', (0, 0, .015), c=.005), cb((.17, .11, .012), 'Velvet_Red', (0, 0, .036), c=.004)]
    P += [cyl('cn', .016, .005, 'Gold', (-.04, -.01, .046), (70, 0, 10), n=20, bv=.001), ball(.012, 'Gem_Red', (.03, .0, .052)), ball(.01, 'UI_Pearl', (.0, .03, .05))]
    P += [cb((.17, .11, .07), 'Glass', (0, 0, .077), c=.003)]
    for x in (-.085, .085):
        for y in (-.055, .055): P.append(cb((.006, .006, .07), 'Brass', (x, y, .077), c=.001))
    P += [cb((.176, .116, .006), 'Brass', (0, 0, .113), c=.002), ball(.008, 'Brass', (0, 0, .12))]
    return P
def charm_cabinet():
    P = [cb((.15, .09, .23), 'Wood_Walnut', (0, .0, .125), c=.004), cb((.17, .1, .02), 'Wood_Walnut', (0, 0, .25), c=.005)]
    for x in (-.06, .06):
        for y in (-.035, .035): P.append(ball(.01, 'Wood_Walnut', (x, y, .01)))
    for z in (.08, .135, .19): P.append(cb((.12, .06, .005), 'Wood_Oak', (0, -.01, z), c=.001))
    for z, cols in ((.09, ('Gem_Red', 'Gold', 'Gem_Blue')), (.145, ('UI_Pearl', 'Gem_Green', 'Gold')), (.2, ('Gem_Blue', 'Gem_Red', 'UI_Amber'))):
        for x, m in zip((-.035, 0, .035), cols): P.append(ball(.01, m, (x, -.02, z+.008)))
    P += [cb((.12, .004, .16), 'Glass', (0, -.046, .145), c=.001)]
    P += [cb((.004, .006, .16), 'Brass', (0, -.048, .145), c=0), cb((.13, .012, .04), 'Wood_Oak', (0, -.045, .04), c=.003), ball(.006, 'Brass', (0, -.053, .04))]
    return P
def charm_vault():
    P = [cb((.2, .15, .2), 'Gunmetal', (0, 0, .11), c=.012)]
    for x in (-.08, .08): P.append(cb((.03, .03, .012), 'Iron', (x, 0, .006), c=.003))
    P += [cyl('d', .072, .02, 'UI_Steelish', (0, -.08, .11), (90, 0, 0), .004, 2, 48), torus_y(.074, .006, 'Chrome', (0, -.088, .11), 48, 8)]
    P += [cyl('h', .012, .02, 'Brass', (0, -.094, .11), (90, 0, 0), .003, 1, 20)]
    for a in (0, 120, 240):
        c, s = math.cos(rad(a)), math.sin(rad(a)); P.append(cb((.004, .006, .05), 'Brass', (.025*c*1, -.1, .11+.025*s), (0, -a+90, 0), c=.001))
        P.append(ball(.007, 'Brass', (.05*c, -.1, .11+.05*s)))
    P += [cyl('dial', .014, .008, 'Brass', (.07, -.078, .18), (90, 0, 0), .002, 1, 24), ball(.008, 'Gem_Red', (-.075, -.078, .185))]
    return P
def stall():
    P = [cb((.24, .1, .08), 'Wood_Oak', (0, 0, .04), c=.004), cb((.245, .006, .05), 'Paint_Seafoam', (0, -.052, .045), c=.002)]
    for x in (-.11, .11): P.append(cyl('p', .006, .18, 'WoodDark', (x, .04, .17), n=10, bv=0))
    cols = ('Awning_Red', 'Paint_White')
    for i in range(6):
        P.append(cb((.042, .14, .008), cols[i % 2], (-.105+.042*i, -.01, .26), (18, 0, 0), c=.002))
        P.append(slab(arc(0, 0, .021, 180, 360, 10), .006, cols[i % 2], (-.105+.042*i, -.08, .24), c=.001, poke=0))
    for x, m in ((-.07, 'Gem_Red'), (-.045, 'Gem_Red'), (-.058, 'Gem_Red'), (.0, 'Gold'), (.02, 'Gold'), (.01, 'Gold'), (.065, 'Gem_Blue'), (.085, 'Gem_Blue')):
        P.append(ball(.013, m, (x, -.01+(.01 if x in (-.058, .01) else 0), .092+(.012 if x in (-.058, .01) else 0))))
    P += [cb((.05, .005, .035), 'Ink', (.09, -.04, .11), (0, 8, 0), c=.002), text('$', .02, .003, 'Paint_White', (.09, -.044, .11), (0, 8, 0))]
    return P

PROJECTS = {'market': stall, 'charm_1': charm_case, 'charm_2': charm_cabinet, 'charm_3': charm_vault,
            'forge_2': lambda: furnace('II'), 'forge_3': lambda: furnace('III'), 'forge': lambda: furnace('I'), 'board_2': lambda: board('II'),
            'museum_east': lambda: museum('E'), 'museum_west': lambda: museum('W'), 'museum': lambda: museum(), 'burrow': burrow}
LIFT_PLATE = ['Paint_Seafoam', 'Paint_Sunset', 'Paint_Sky', 'Paint_Berry', 'Relic_GlazeTeal', 'Paint_Navy']
def project_job(pid, depth):
    def fn():
        if pid.startswith('lift_'):
            n = int(pid.split('_')[1]); finish('project_'+pid, lift(depth, LIFT_PLATE[(n-1) % len(LIFT_PLATE)]), (30, 20)); return
        b = PROJECTS.get(pid)
        if b is None: FALLBACK.append('project_'+pid); finish('project_'+pid, token('Paint_Sky', 'Paint_Navy', lambda: tx(pid[:1].upper(), 1.2)), (22, 14)); return
        finish('project_'+pid, b(), (30, 20))
    return fn

# ================================================================ recipes
RECIPES = {}
def recipe(rid):
    def deco(fn): RECIPES[rid] = fn; return fn
    return deco
@recipe('bangle')
def _():
    P = [ring_(.075, .014, 'Copper', (0, 0, 0), (0, 0, 0), 64, 14, (1, 1, .75))]
    for i in range(18): a = TAU*i/18; P.append(ball(.0045, 'Relic_CopperAged' if i % 2 else 'Bronze', (.075*math.cos(a)*1.0, .075*math.sin(a), .0105)))
    return rot_all(P, (62, 0, 0)), (28, 18)
@recipe('whistle')
def _():
    P = [cyl('b', .014, .19, 'UI_Tin', (0, 0, 0), (0, 90, 0), .002, 1, 24), cb((.035, .03, .018), 'UI_Tin', (-.1, 0, -.002), c=.006)]
    P += [cb((.018, .006, .012), 'Iron', (-.07, 0, .011), c=.002), cyl('lip', .0145, .006, 'UI_Steelish', (-.083, 0, 0), (0, 90, 0), .001, 1, 24)]
    for x in lin(-.03, .075, 6): P.append(cyl('h', .0045, .006, 'Iron', (x, 0, .012), n=12, bv=0))
    P += [torus_y(.009, .0025, 'Brass', (-.115, 0, .0), 16, 6), pipe([(-.12, 0, 0), (-.15, -.01, -.03), (-.14, -.02, -.07), (-.1, -.01, -.09)], .003, 'Plastic_Red', 6, None, 4)]
    return rot_all(P, (0, -38, 0)), (24, 24)
@recipe('lantern')
def _():
    P = [lat([(0, 0), (.05, 0), (.052, .012), (.04, .016)], 'UI_Tin', n=6, angle=1), lat([(0, .118), (.05, .118), (.03, .14), (.012, .15), (0, .152)], 'UI_Tin', n=6, angle=1)]
    P += [lat([(0, .016), (.04, .016), (.042, .118), (0, .118)], 'Relic_BottleGlass', n=6, angle=1)]
    for i in range(6): a = TAU*i/6; P.append(cb((.006, .006, .104), 'UI_Tin', (.042*math.cos(a), .042*math.sin(a), .067), (0, 0, math.degrees(a)), c=.001))
    P += [ring_(.022, .004, 'UI_Tin', (0, 0, .17), (90, 0, 0), 24, 6), ball(.014, 'Glow_Warm', (0, 0, .06), (1, 1, 1.4))]
    return P, (28, 18)
@recipe('pendant')
def _():
    P = [ball(.045, 'UI_Amber', (0, 0, -.03), (1, .7, 1.35), u=32, v=20), lat([(0, .022), (.02, .02), (.016, .03), (.006, .036), (0, .036)], 'Copper', (0, 0, .0), n=24)]
    P += [ring_(.009, .0028, 'Copper', (0, 0, .045), (90, 0, 0), 16, 6), ring_(.075, .0025, 'Copper', (0, 0, .125), (90, 0, 0), 64, 6, (1, 1, 1))]
    P += [ball(.006, 'Relic_FireOpalCore', (.0, -.03, -.03))]
    return P, (22, 12)
@recipe('anchor')
def _():
    P = emboss(E_anchor(), .1, .012, {'A': 'Iron_Cast', 'B': 'Iron_Cast'}, d=.024, c=.005, poke=1)
    P += [pipe([(-.03, -.01, .07), (-.06, -.02, .02), (-.07, -.025, -.04), (-.03, -.025, -.06), (.02, -.02, -.03)], .0045, 'Rope', 8, None, 4)]
    return P, (26, 14)
@recipe('tidering')
def _():
    P = [ring_(.05, .009, 'UI_Silver', (0, 0, 0), (90, 0, 0), 64, 12)]
    for a in (-30, 30, 150, 210): P.append(cone(.003, .022, 'UI_Silver', (.014*math.cos(rad(a)), .014*math.sin(rad(a)), .062), (0, 0, 0), 8, .002))
    P += [lat([(0, .052), (.016, .054), (.014, .062), (0, .06)], 'UI_Silver', n=20), ball(.02, 'UI_Pearl', (0, 0, .078))]
    for a in range(-60, 61, 20): P.append(ball(.003, 'Relic_TideGlow', (.05*math.sin(rad(a))*1.0, -.0095, .05*math.cos(rad(a))*-1)))
    return P, (28, 16)
@recipe('coralpin')
def _():
    P = emboss(E_crown(), .09, .01, {'A': 'UI_Coralite', 'B': 'Gold', 'Plastic_Red': 'UI_Pearl'}, d=.02, c=.004, poke=1)
    P += [cyl('pin', .0025, .2, 'Gold', (.0, .016, -.01), (0, 70, 0), n=8, bv=0), ball(.008, 'UI_Pearl', (-.094, .016, .024))]
    return P, (24, 14)
@recipe('locket')
def _():
    P = [slab(heart(.075), .03, 'Gold', c=.01), slab(heart(.06), .032, 'Relic_GoldTrim', c=.006, poke=0)]
    P += [gem(.016, .008, .014, 'Gem_Red', (0, -.016, -.002), (90, 0, 0), 8)]
    P += [ring_(.009, .003, 'Gold', (0, 0, .076), (90, 0, 0), 16, 6), pipe([(-.07, 0, .14), (-.03, 0, .1), (0, 0, .085), (.03, 0, .1), (.07, 0, .14)], .0022, 'Gold', 6, None, 6)]
    return P, (22, 14)
@recipe('dagger')
def _():
    blade = loft([(0, .016, .004), (.04, .019, .0045), (.1, .015, .004), (.15, .007, .003), (.175, 0, 0)], 'UI_Obsidian', 12, 2.2, 1)
    paint(blade, 'UI_ObsidianSheen', lambda c, n: abs(n.y) > .8 and c.x > 0)
    P = [blade, cb((.07, .016, .012), 'Iron_Cast', (0, 0, -.004), c=.004), cyl('g', .009, .07, 'Leather', (0, 0, -.045), n=16, bv=.002)]
    for z in lin(-.07, -.02, 5): P.append(ring_(.0095, .002, 'Iron_Cast', (0, 0, z), n=16, k=6))
    P += [ball(.013, 'Iron_Cast', (0, 0, -.086)), ball(.006, 'Gem_Red', (0, -.009, -.004))]
    return rot_all(P, (0, 40, 0)), (26, 14)
@recipe('circlet')
def _():
    P = [ring_(.08, .006, 'UI_Silver', (0, 0, 0), (0, 0, 0), 72, 10)]
    for a, s in ((-90, 1.0), (-60, .7), (-120, .7)):
        c, si = math.cos(rad(a)), math.sin(rad(a)); x, y = .08*c, .08*si
        leaf = slab(tear(.03*s), .006, 'UI_Silver', c=.002, poke=0); leaf.data.transform(Matrix.Translation((x, y, .022*s)) @ Matrix.Rotation(rad(a+90), 4, 'Z')); leaf.data.update(); P.append(leaf)
        P.append(ball(.011*s, 'UI_Mint', (x*1.02, y*1.02, .012*s), (1, .7, 1.3)))
    return rot_all(P, (14, 0, 0)), (24, 26)
@recipe('brooch')
def _():
    P = [slab(circ(.06, 48, sx=1, sz=1.3), .014, 'UI_Platinum', c=.004)]
    for i in range(22): a = TAU*i/22; P.append(ball(.004, 'UI_Platinum', (.064*math.cos(a), -.004, .083*math.sin(a))))
    P += [ball(.045, 'UI_Moonstone', (0, -.006, 0), (1, .45, 1.3), u=32, v=18)]
    for a in (30, 150, 270):
        leaf = slab(tear(.018), .004, 'Gold', c=.001, poke=0); leaf.data.transform(Matrix.Translation((.072*math.cos(rad(a)), -.004, .094*math.sin(rad(a)))) @ Matrix.Rotation(rad(-(a-90)), 4, 'Y')); leaf.data.update(); P.append(leaf)
    return P, (22, 12)
@recipe('medal')
def _():
    P = [slab(circ(.06, 48), .012, 'Gold', (0, 0, -.03), c=.004), torus_y(.054, .0035, 'Relic_GoldTrim', (0, -.006, -.03), 48, 6)]
    P += emboss(E_star(), .04, -.006, {'A': 'Relic_GoldTrim'}, cz=-.03, d=.004)
    for sgn, m in ((-1, 'Awning_Blue'), (1, 'Awning_Red')):
        P.append(slab([(0, .03), (sgn*.05, .12), (sgn*.012, .12), (sgn*-.02, .03)], .006, m, (0, .006, -.0), c=.0015))
    P += [cb((.05, .01, .012), 'Gold', (0, 0, .033), c=.003)]
    return P, (22, 12)
@recipe('scepter')
def _():
    P = [cyl('rod', .007, .22, 'UI_Platinum', (0, 0, 0), n=16, bv=.002)]
    for z in (-.1, -.03, .06): P.append(ring_(.0085, .003, 'Gold', (0, 0, z), n=20, k=6))
    P += [ball(.012, 'Gold', (0, 0, -.113)), lat([(0, .11), (.018, .118), (.022, .13), (0, .126)], 'Gold', n=20)]
    for a in range(0, 360, 60): P.append(cone(.003, .03, 'Gold', (.016*math.cos(rad(a)), .016*math.sin(rad(a)), .14), (math.sin(rad(a))*18, -math.cos(rad(a))*18, 0), 6, .002))
    P += [gem(.024, .012, .028, 'Gem_Blue', (0, 0, .155), (0, 0, 0), 8)]
    return rot_all(P, (0, 32, 0)), (28, 12)
@recipe('chalice')
def _():
    prof = [(0, 0), (.04, 0), (.042, .006), (.02, .014), (.008, .03), (.008, .07), (.014, .078), (.03, .09), (.044, .115), (.05, .145), (.046, .147), (.0, .13)]
    P = [lat(prof, 'UI_Silver', n=48), ring_(.05, .0035, 'Gold', (0, 0, .145), n=48, k=6), ring_(.0105, .003, 'Gold', (0, 0, .05), n=20, k=6)]
    for a in (-90, -30, -150, 90):
        c, s = math.cos(rad(a)), math.sin(rad(a))
        g = gem(.009, .005, .008, 'UI_Amethyst', (0, 0, 0), (0, 0, 0), 8); g.data.transform(Matrix.Translation((.046*c, .046*s, .118)) @ Vector((c, s, -.2)).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()); g.data.update(); P.append(g)
    return P, (28, 18)
@recipe('mail')
def _():
    shirt = [(-.03, .08), (-.07, .07), (-.1, .03), (-.08, .0), (-.055, .02), (-.055, -.08), (.055, -.08), (.055, .02), (.08, .0), (.1, .03), (.07, .07), (.03, .08), (0, .065)]
    P = [slab(shirt, .02, 'UI_Mythril', c=.005)]
    for z in lin(-.065, .05, 6):
        for x in lin(-.045, .045, 5):
            P.append(ring_(.0075, .0018, 'UI_Silver', (x, -.011, z), (90, 0, 0), 14, 5))
    P += bail((0, 0, .066), 'UI_Silver')
    return P, (22, 14)
@recipe('clockheart')
def _():
    P = [slab(heart(.09), .04, 'Relic_BrassAged', c=.01)]
    P += gear(.04, 10, .008, 'Gold', (0, -.022, .008), hub='Relic_CopperAged', hole=False)
    P += [ball(.012, 'Relic_CogGlow', (0, -.03, .008)), cyl('k', .004, .03, 'BrassDark', (.09, 0, .0), (0, 90, 0), n=10, bv=0)]
    P += [slab(o, .004, 'BrassDark', (.11, 0, 0), (0, 90, 0), c=.001, poke=0) for o in [circ(.012, 16, 0, .012), circ(.012, 16, 0, -.012)]]
    return P, (30, 16)
@recipe('starcompass')
def _():
    P = [lat([(0, -.012), (.07, -.012), (.075, -.006), (.075, .008), (.068, .012), (0, .012)], 'UI_Starmetal', (0, 0, 0), (90, 0, 0), 48)]
    P += [disc_y(.062, .026, 'Paint_Navy', c=.001), torus_y(.064, .004, 'Gold', (0, -.013, 0), 48, 6)]
    P += [star3d(star(.012, .055, 8), .012, .002, 'UI_StarSpeck', (0, -.013, 0)), star3d(star(.01, .028, 4, a0=45), .014, .002, 'Gold', (0, -.013, 0))]
    P += [gem(.012, .006, .01, 'Gem_Blue', (0, 0, .085), (0, 0, 0), 8), ring_(.012, .0035, 'Gold', (0, 0, .076), (90, 0, 0), 20, 6)]
    for i in range(10): a = TAU*i/10; P.append(ball(.0025, 'UI_StarSpeck', (.071*math.cos(a), -.008, .071*math.sin(a))))
    return P, (24, 16)
@recipe('seacrown')
def _():
    R_ = .07; P = [lat([(R_, 0), (R_+.008, 0), (R_+.008, .035), (R_, .035), (R_, 0)], 'Gold', n=64)]
    for i in range(8):
        a = TAU*i/8 - TAU/4; c, s = math.cos(a), math.sin(a)
        P.append(cone(.012, .05, 'Gold', ((R_+.004)*c, (R_+.004)*s, .057), (0, 0, 0), 4, 0)); P.append(ball(.008, 'UI_Pearl', ((R_+.004)*c, (R_+.004)*s, .084)))
        P.append(ball(.009, 'UI_Heartstone' if i % 2 else 'Gem_Blue', ((R_+.009)*c, (R_+.009)*s, .018), (1, 1, .9)))
    P += [gem(.018, .008, .02, 'Relic_Prism', (0, -(R_+.012), .04), (90, 0, 0), 8)]
    return rot_all(P, (8, 0, 0)), (24, 22)

def recipe_job(rid):
    def fn():
        b = RECIPES.get(rid)
        if b is None: FALLBACK.append('recipe_'+rid); finish('recipe_'+rid, token('Relic_BrassAged', 'BrassDark', lambda: tx(rid[:1].upper(), 1.2)), (22, 14)); return
        P, view = b(); finish('recipe_'+rid, P, view)
    return fn

# ================================================================ ingots
def ingot_job(oid, hx, metal=True):
    def fn():
        name = 'ingot_'+oid if oid else 'ingot'
        m = tintmat('UI_Ingot_'+(oid or 'generic'), hx, 1. if metal else 0., .8)
        P = [ingot_mesh(m)]
        P.append(cb((.1, .04, .004), m, (0, 0, .057), c=.0015))
        P.append(slab(star(.006, .015, 5), .004, m, (0, 0, .059), (90, 0, 0), c=.001, poke=0))
        if oid == 'starmetal':
            R_ = random.Random(2)
            for i in range(9):
                x = R_.uniform(-.08, .08); z = R_.uniform(.01, .045); P.append(slab(star(.003, .008, 5), .003, 'UI_StarSpeck', (x, -.045+.0134*z/.056-.0005, z), (-13, 0, 0), c=0, poke=0))
        finish(name, P, (32, 28))
    return fn

# ================================================================ misc
def M_hot():
    tag = [(-.1, 0), (-.06, .05), (.1, .05), (.1, -.05), (-.06, -.05)]
    P = [slab(tag, .012, 'Plastic_Red', c=.003), torus_y(.008, .0025, 'Brass', (-.066, -.006, 0), 20, 6)]
    P += emboss(E_flame(), .044, -.006, {}, cx=.024, d=.004)
    P += [pipe([(-.066, 0, .006), (-.09, -.01, .04), (-.12, 0, .05), (-.14, .01, .03)], .0025, 'UI_Cream', 6, None, 5)]
    return rot_all(P, (0, -14, 0)), (24, 14)
def M_hurt():
    rh = [(16*math.sin(t)**3/17, (13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t)+2.5)/17) for t in lin(0, math.pi, 22)]   # dip -> right lobe -> tip
    zig = [(0, -.853), (.07, -.6), (-.07, -.35), (.08, -.05), (-.04, .2), (0, .441)]                                                     # tip -> dip
    right = rh + zig[1:-1]; left = [(-x, z) for x, z in rh] + zig[1:-1]
    P = [slab(T2(left, -.012, -.004, 8, .1), .045, 'Enamel_Coral', c=.01), slab(T2(right, .012, .004, -8, .1), .045, 'Enamel_Coral', c=.01)]
    P += [slab(o, .047, 'Paint_White', c=.002, poke=0) for o in ribbon(arc(-.05, .03, .03, 170, 100, 8), .008)]
    return P, (22, 12)
def M_levelup():
    P = [star3d(star(.042, .1, 5), .03, .02, 'UI_Star')]
    P += emboss(it([arrow_up(.3, .72, 1.3, .58)], 'Paint_White'), .05, -.01, {}, d=.026)
    for x, z, s in ((-.1, .08, .02), (.1, .09, .016), (.11, -.06, .012)): P.append(star3d(star(s*.35, s, 4), .006, .004, 'UI_StarSpeck', (x, 0, z)))
    return P, (20, 12)
def M_xp():
    return [star3d(star(.042, .1, 5), .032, .022, 'UI_Star'), star3d(star(.012, .028, 4, a0=45), .008, .002, 'UI_StarSpeck', (-.03, -.026, .03))], (24, 14)
def M_lot9():
    P = [cb((.016, .016, .2), 'WoodDark', (0, .005, .07), c=.003), cb((.2, .016, .09), 'Wood_Oak', (0, -.006, .14), (0, -4, 0), c=.006)]
    for x in (-.085, .085): P.append(ball(.0045, 'UI_Steelish', (x, -.015, .17)))
    P += [text('LOT 9', .042, .005, 'Paint_Navy', (0, -.014, .136), (0, -4, 0))]
    m = ball(.08, 'Sand', (0, 0, -.03), (1.3, 1, .5), u=32, v=16); cap(m, -.03); P.append(m)
    for x, y in ((-.06, -.02), (.05, -.03), (.08, .02)):
        for k in range(3): P.append(cone(.005, .04, 'Leaf', (x+.006*(k-1), y, -.012), ((k-1)*14, (k-1)*18, 0), 6))
    return P, (26, 16)
def M_bounty():
    P = [cb((.15, .004, .19), 'Paper_Old', (0, 0, 0), (0, 4, 0), c=.001)]
    P += [text('WANTED', .024, .003, 'UI_Ink', (0, -.002, .065), (0, 4, 0)), text('$', .07, .004, 'Plastic_Red', (0, -.002, -.0), (0, 4, 0))]
    for k in range(3): P.append(cb((.1-.02*k, .001, .005), 'UI_Ink', (0, -.0025, -.05-.014*k), (0, 4, 0), c=0))
    P += [ball(.012, 'Plastic_Red', (.004, -.012, .088)), cone(.0025, .012, 'UI_Steelish', (.004, -.005, .088), (90, 0, 0), 8)]
    return P, (22, 14)
def M_museum(): return museum(), (30, 20)
def M_relic_dig():
    blade = [(-.045, .0), (.045, 0), (.05, -.07), (0, -.11), (-.05, -.07)]
    P = [slab(blade, .01, 'UI_Steelish', (0, 0, -.06), c=.003), cb((.02, .014, .03), 'UI_Steelish', (0, 0, -.052), c=.003)]
    P += [cyl('h', .008, .16, 'Wood', (0, 0, .03), n=16, bv=.002), cb((.06, .012, .012), 'UI_Dig', (0, 0, .118), c=.004)]
    P += [cb((.012, .012, .04), 'UI_Dig', (x, 0, .1), c=.004) for x in (-.024, .024)]
    return rot_all(P, (0, 30, 0)), (28, 14)
def M_relic_find():
    P = [torus_y(.05, .01, 'Brass', n=48, k=12), disc_y(.05, .006, 'Glass', c=.001)]
    P += [cyl('h', .011, .09, 'UI_Find', (.035+.032, 0, -.035-.032), (0, -45, 0), .003, 1, 16), cyl('c', .013, .015, 'Brass', (.04+.0, 0, -.04), (0, -45, 0), .003, 1, 16)]
    return rot_all(P, (0, 0, 0)), (24, 14)
def M_relic_trade():
    P = [lat([(0, 0), (.05, 0), (.045, .01), (.012, .016), (.009, .11), (0, .11)], 'Brass', n=32), cb((.2, .012, .01), 'Brass', (0, 0, .115), (0, 0, 0), c=.003)]
    P += [ball(.012, 'UI_Trade', (0, 0, .125)), cone(.008, .02, 'BrassDark', (0, -.008, .1), (0, 0, 0), 8)]
    for x, z in ((-.09, .03), (.09, .045)):
        P.append(lat([(0, -.008), (.04, -.002), (.044, .006), (.0, .0)], 'Brass', (x, 0, z), n=32))
        for a in (0, 120, 240): P.append(cyl('s', .0012, .115-z, 'BrassDark', (x+.03*math.cos(rad(a))*.5, .03*math.sin(rad(a))*.5, (z+.115)/2), n=4, bv=0))
    for k in range(3): P.append(cyl('coin', .016, .005, 'Gold', (-.09+.003*k, 0, .03+.002+.0055*k), n=24, bv=.001))
    P.append(cb((.06, .05, .01), 'UI_Trade', (0, 0, .005), c=.003))
    return P, (24, 12)
def M_bad():
    r, t = .1, .026
    P = [disc_y(r, t, 'Plastic_Red', c=.008), torus_y(r*.82, .006, 'Paint_White', (0, -t/2, 0), 64, 8)]
    P += [slab(capsule(-.04, -.04, .04, .04, .013), .008, 'Paint_White', (0, -t/2-.002, 0), c=.002), slab(capsule(-.04, .04, .04, -.04, .013), .008, 'Paint_White', (0, -t/2-.002, 0), c=.002)]
    return P, (20, 12)
def M_tide_pearl():
    P = [bowl_ribbed(.08, .03, 'UI_Shell')]; paint(P[0], 'Relic_Nacre', lambda c, n: n.z > .55 and c.z > .025)
    P += [ball(.035, 'Heart_Pearl', (0, 0, .062), u=40, v=24), ring_(.05, .003, 'Relic_TideGlow', (0, 0, .062), (70, 0, 20), 48, 6), ring_(.044, .0025, 'Relic_TideGlow', (0, 0, .062), (70, 0, -50), 48, 6)]
    return P, (26, 24)
def M_gate():
    ri, ro, h = .07, .1, .02
    P = [rot_all([lat([(ri, -h), (ro, -h), (ro, h), (ri, h), (ri, -h)], 'Rock_Beach', n=64)], (90, 0, 0))[0]]
    for i in range(6):
        a0 = 60*i; blade = [(0, 0)] + arc(0, 0, ri*1.02, a0, a0+72, 10) + [(ri*.4*math.cos(rad(a0+120)), ri*.4*math.sin(rad(a0+120)))]
        P.append(slab(blade, .01, 'Stone_Warm' if i % 2 else 'Sand_Wet', (0, -.004+.0015*i, 0), c=.0015, poke=1))
    P += [disc_y(.016, .016, 'Relic_TideGlow', c=.003)]
    for i in range(8):
        a = TAU*i/8; P.append(slab(capsule(0, 0, 0, .012, .004), .004, 'Relic_TideGlow', (.085*math.cos(a), -h-.001, .085*math.sin(a)), (0, -math.degrees(a)+90, 0), c=.001, poke=0))
    return P, (24, 14)
def M_bounty_sell():
    P = [ball(.07, 'Canvas', (0, 0, -.02), (1, .9, .95), u=32, v=20), lat([(.035, .035), (.02, .055), (.03, .075), (.04, .085), (0, .09)], 'Canvas', n=24)]
    P += [ring_(.022, .006, 'Rope', (0, 0, .052), n=24, k=8), text('$', .06, .006, 'UI_Money', (0, -.062, -.02))]
    for x, z in ((.06, -.07), (.085, -.075), (.072, -.062)): P.append(cyl('c', .02, .006, 'Gold', (x, -.02, z), (8, 0, 0), .001, 1, 24))
    return P, (26, 16)
def M_bounty_depth():
    P = [cb((.03, .012, .2), 'Wood_Oak', (-.04, 0, 0), c=.003)]
    for k, z in enumerate(lin(-.09, .09, 10)): P.append(cb((.018 if k % 2 else .028, .004, .004), 'UI_Ink', (-.04+(.0 if k % 2 else .005), -.007, z), c=0))
    P += emboss(it([T2(arrow_up(.36, .9, 1.5, .62), a=180)], 'Paint_Sunset'), .085, .008, {}, cx=.035, d=.018, c=.004)
    return P, (24, 12)

def M_anchor_pin():   # the Heartstone's great nails (deep_pin.py), squat enough to read at 30 px
    prof = [(.0, -.135), (.012, -.11), (.024, -.06), (.03, .0), (.034, .055)]
    P = [lat(prof, 'UI_PinIron', n=8), lat([(.03, .045), (.06, .062), (.076, .08), (.074, .1), (.048, .112), (0, .114)], 'UI_PinIron', n=12)]
    P += [cyl('collar', .036, .018, 'UI_Steelish', (0, 0, -.012), n=8, bv=.003), cyl('collar2', .04, .014, 'UI_Steelish', (0, 0, .046), n=8, bv=.003)]
    P += [ring_(.027, .0095, 'UI_Steelish', (0, 0, .136), (90, 0, 0), 28, 8)]
    for z in (-.05, .02):
        for x, w, h, a in ((-.008, .008, .034, 0), (.009, .008, .026, 28)): P.append(cb((w, .008, h), 'Deep_Glow_Mint', (x, -.03, z), (0, a, 0), c=.001))
    return rot_all(P, (0, 26, 0)), (24, 14)

MISC = {'anchor_pin': M_anchor_pin, 'hot': M_hot, 'hurt': M_hurt, 'levelup': M_levelup, 'xp': M_xp, 'lot9': M_lot9, 'bounty': M_bounty, 'museum': M_museum,
        'relic_dig': M_relic_dig, 'relic_find': M_relic_find, 'relic_trade': M_relic_trade, 'bad': M_bad, 'tide_pearl': M_tide_pearl, 'gate': M_gate,
        'bounty_sell': M_bounty_sell, 'bounty_depth': M_bounty_depth}
# copies of existing renders that already show the thing (names the code asks for)
COPIES = {'journal_page': 'journal', 'pack': 'gear_pack', 'bounty_chests': 'chest_pirate', 'bounty_lamps': 'item_lamp', 'bounty_banks': 'gull_bank',
          'bounty_relic': 'relic_buried', 'bounty_gate': 'gate'}

# ================================================================ touch glyphs
def G_dig():
    d = Vector((.707, .707)); p = Vector((-.707, .707)); H = Vector((.34, .34)); S = lin(-1, 1, 15)
    head = [tuple(H+p*s*.86-d*(.34*s*s)) for s in S]; W = [.04+.26*(1-abs(s))**.6 for s in S]
    return ribbon([(-.78, -.78), (.4, .4)], .2, caps=True) + ribbon(head, W)
def G_jump(): return [arrow_up(.32, .9, 1.3, .62, .2)] + ribbon([(-.75, -.78), (.75, -.78)], .16, caps=True)
def G_use():
    P = [rrect(.92, .78, .3, 8, .02, -.42)]
    for x, top in ((-.32, .38), (-.1, .62), (.12, .6), (.34, .36)): P.append(capsule(x, -.3, x, top, .11))
    P.append(capsule(-.42, -.45, -.72, -.08, .11)); return P
def G_alt(): return [star(.16, .72, 4, -.12, .08, 90), star(.07, .3, 4, .55, .55, 90), star(.06, .24, 4, .5, -.55, 90)]
def G_crouch():
    ch = lambda z: ribbon([(-.62, z+.26), (0, z-.2), (.62, z+.26)], .2, caps=True)
    return ch(.34) + ch(-.14) + ribbon([(-.75, -.78), (.75, -.78)], .16, caps=True)
def G_shop():
    P = ribbon([(-.06, .5), (-.75, .62), (-.82, -.55), (-.06, -.45)], .13, caps=True) + ribbon([(.06, .5), (.75, .62), (.82, -.55), (.06, -.45)], .13, caps=True)
    P += ribbon([(0, .55), (0, -.62)], .12, caps=True)
    for z in (.25, .0, -.25): P += ribbon([(-.58, z+.05), (-.22, z)], .07, caps=True) + ribbon([(.22, z), (.58, z+.05)], .07, caps=True)
    return P
def G_pause(): return [rrect(.42, 1.4, .12, 6, -.36, 0), rrect(.42, 1.4, .12, 6, .36, 0)]
TOUCH = {'touch_dig': G_dig, 'touch_jump': G_jump, 'touch_use': G_use, 'touch_alt': G_alt, 'touch_crouch': G_crouch, 'touch_shop': G_shop, 'touch_pause': G_pause}

# ================================================================ discover names from Content.cs and build the job list
def content():
    s = open(CONTENT, encoding='utf-8').read()
    def block(name):
        i = s.index(name); j = s.index('};', i); return s[i:j]
    charms = re.findall(r'Ch\("(\w+)"', block('CharmDef[] Charms'))
    knacks = re.findall(r'K\("(\w+)",\s*"(\w+)"', block('KnackDef[] Knacks'))
    sets = re.findall(r'Set\("(\w+)",[^#]*"(#[0-9A-Fa-f]{6})"', block('SetDef[] Sets'))
    projects = re.findall(r'P\("(\w+)",\s*"[^"]*",\s*"[^"]*",\s*[\d.]+f?,\s*([\d.]+)', block('ProjectDef[] Projects'))
    rb = block('RecipeDef[] Recipes'); recipes = re.findall(r'Rc\("(\w+)"', rb) + re.findall(r'new RecipeDef \{ id = "(\w+)"', rb)
    ores = re.findall(r'O\("(\w+)",[^\n]*?"(#[0-9A-Fa-f]{6})"([^\n]*)\)', block('OreDef[] Ores'))
    metals = [(i, h) for i, h, rest in ores if 'metal: true' in rest]
    return charms, knacks, sets, projects, recipes, metals

def build_jobs():
    charms, knacks, sets, projects, recipes, metals = content()
    for c in charms: add('charm_'+c, charm_job(c))
    for k, tree in knacks: add('knack_'+k, knack_job(k, tree))
    for sid, hx in sets: add('set_'+sid, set_job(sid, hx))
    for pid, depth in projects: add('project_'+pid, project_job(pid, float(depth)))
    for r in recipes: add('recipe_'+r, recipe_job(r))
    add('ingot', ingot_job(None, '#C3C8D2'))
    for oid, hx in metals: add('ingot_'+oid, ingot_job(oid, hx))
    add('ore_starmetal', ore_starmetal)
    for n, f in MISC.items(): add(n, (lambda n=n, f=f: finish(n, *f())))
    for n, f in TOUCH.items(): add(n, (lambda n=n, f=f: glyph(n, f())))
    for n, src in COPIES.items(): add(n, (lambda n=n, src=src: shutil.copyfile(out_path(src), out_path(n))))

def ore_starmetal():
    """The ore model script already knows how to draw it: re-run just its icon (no FBX/preview)."""
    env = dict(os.environ, ONLY='starmetal', DRAFT='1', NOPREV='1')
    subprocess.run([bpy.app.binary_path, '-b', '--factory-startup', '-P', os.path.join(HERE, 'item_ores.py')], env=env, check=True)

def sheet():
    names = list(JOBS)
    files = [out_path(n) for n in names if os.path.exists(out_path(n))]
    os.makedirs(os.path.dirname(SHEET_OUT), exist_ok=True)
    subprocess.run(['python3', os.path.join(HERE, 'item_sheet.py'), SHEET_OUT, '12', *files], check=True)
    print('SHEET', SHEET_OUT, len(files))

def main():
    build_jobs()
    if os.environ.get('LIST'): print('JOBS', ' '.join(JOBS)); return
    if os.environ.get('SHEET'):   # post step after sharded runs: the copies (bounty_gate needs gate) and the contact sheet
        for n in COPIES: JOBS[n]()
        sheet(); return
    names = [n for n in JOBS if ONLY is None or n in ONLY]
    names = [n for n in names if n not in COPIES] + [n for n in names if n in COPIES]   # copies last (bounty_gate needs gate)
    sh = os.environ.get('SHARD')
    if sh:
        i, k = map(int, sh.split('/')); names = [n for j, n in enumerate([n for n in names if n not in COPIES]) if j % k == i]   # copies: SHEET=1 afterwards
    os.makedirs(ICONS, exist_ok=True)
    for n in names:
        reset(); random.seed(hash(n) & 0xffff)
        try: JOBS[n](); DONE.append(n); print('ICON', n)
        except Exception as e:
            import traceback; traceback.print_exc(); FAILED.append((n, str(e)))
    print('DONE', len(DONE), ' '.join(DONE))
    if FALLBACK: print('FALLBACK', ' '.join(FALLBACK))
    if FAILED: print('FAILED', FAILED)

if main_for(__file__): main()
