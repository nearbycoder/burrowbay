"""Nana's journal page and the generic buried-relic pickup.
  journal_page  -> Models/Relics/journal_page.fbx, Icons/journal.png
  relic_buried  -> Models/Relics/relic_buried.fbx (+ Icons/relic_buried.png, a handy UI stand-in)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

@relic('journal_page', export_name='journal_page', icon_name='journal', sil=False, view=(18, 16), ao=.012)
def journal_page():
    """A torn, folded, water-stained notebook page: ruled lines, a pencilled spiral-shell sketch and an arrow pointing down."""
    W, H = .12, .24; rnd = random.Random(9)
    def panel(x0, x1, torn_top):
        top = []
        for i in range(9):
            x = x0 + (x1-x0)*i/8; top.append((x, H/2 + (rnd.uniform(-.008, .004) if torn_top else 0)))
        return [(x0, -H/2), (x1, -H/2)] + top[::-1][:-1] + [(x0, H/2)] if False else [(x0, -H/2), (x1, -H/2)] + list(reversed(top))
    L = slab(panel(-W, 0, True), .002, 'Relic_PaperAged', c=.0005, poke=3)
    Rt = slab(panel(0, W, True), .002, 'Relic_PaperAged', c=.0005, poke=3)
    P = [L, Rt]
    # ruled lines and a margin line
    for i in range(11):
        z = -H/2 + .03 + i*.018
        P.append(cb((W*2-.02, .0006, .0012), 'Relic_InkFaint', (0, -.0013, z), c=0))
    P.append(cb((.0012, .0006, H-.02), 'Relic_WaxRed', (-W+.022, -.0014, 0), c=0))
    # sketch: a spiral shell, a little crab, an arrow down with "1000"
    sp = [(-.05 + .03*math.cos(t)*math.exp(-.17*t), -.0018, .045 + .03*math.sin(t)*math.exp(-.17*t)) for t in [k*.35 for k in range(36)]]
    P.append(pipe(sp, .0013, 'Ink', 4, sm=0))
    P.append(pipe([(-.08, -.0018, .045), (-.05, -.0018, .085), (-.02, -.0018, .06)], .0013, 'Ink', 4, sm=2))
    crab = [(.05+.02*math.cos(t), -.0018, -.02+.012*math.sin(t)) for t in [k*.5 for k in range(13)]]
    P.append(pipe(crab, .0013, 'Ink', 4, sm=0))
    for s in (-1, 1):
        P.append(pipe([(.05+s*.018, -.0018, -.012), (.05+s*.03, -.0018, .006), (.05+s*.022, -.0018, .014)], .0013, 'Ink', 4, sm=0))
        for k in range(3): P.append(pipe([(.05+s*.018, -.0018, -.024-.003*k), (.05+s*.034, -.0018, -.03-.006*k)], .0012, 'Ink', 4, sm=0))
    P.append(pipe([(.05, -.0018, .1), (.05, -.0018, .04)], .0016, 'Plastic_Red', 4, sm=0))
    P.append(slab([(.04, .045), (.06, .045), (.05, .032)], .0006, 'Plastic_Red', (0, -.0016, 0), c=0))
    t = text('Nana', .014, .0006, 'Ink', (-.05, -.0013, -.07), bv=.0001); P.append(t)
    # water stains
    for cx, cz, r in ((-.03, -.04, .03), (.07, .07, .02)):
        st = [(cx + r*(1+rnd.uniform(-.25, .15))*math.cos(2*math.pi*i/14), cz + r*(1+rnd.uniform(-.25, .15))*math.sin(2*math.pi*i/14)) for i in range(14)]
        P.append(slab(st, .0003, 'Relic_Stain', (0, -.0013, 0), c=0, poke=0))
    # fold the right panel toward the viewer along the crease; dog-ear the bottom corner of the left panel
    for o in P:
        for v in o.data.vertices:
            if v.co.x > 0:
                a = math.radians(-24); x, y = v.co.x, v.co.y; v.co.x = x*math.cos(a) - y*math.sin(a); v.co.y = x*math.sin(a) + y*math.cos(a)
        o.data.update()
    P.append(slab([(-W, -H/2), (-W+.03, -H/2), (-W, -H/2+.03)], .0021, 'Relic_PaperFold', (0, -.002, 0), c=0, poke=0))
    return P

@relic('relic_buried', export_name='relic_buried', icon_name='relic_buried', sil=False, view=(26, 26))
def relic_buried():
    """'Something's buried here': a twine-tied cloth bundle poking out of a sand mound, wrapped in a soft golden halo."""
    b = organic([('ell', (0, 0, .09), (.09, .07, .075)), ('ell', (.04, .02, .12), (.05, .045, .05)), ('ell', (-.035, -.02, .07), (.055, .05, .05)),
                 ('cap', (0, 0, .15), (0, 0, .2), .03, .018), ('ell', (0, 0, .2), (.035, .03, .022))], 'Relic_Wrap', res=.005, tris=900)
    speckle(b, 'Relic_WrapDark', .25, 22, 3)
    P = [b]
    # twine: a band round the middle and round the neck, plus a bow
    P += [ring_(.092, .0045, 'Rope', (0, 0, .085), (8, 4, 0), n=28, k=5, scale=(1, .8, 1)), ring_(.033, .005, 'Rope', (0, 0, .158), n=16, k=5)]
    for s in (-1, 1): P.append(ring_(.018, .004, 'Rope', (s*.022, -.025, .16), (70, s*30, 0), n=14, k=5))
    P += [pipe([(0, -.03, .155), (.01, -.04, .12), (.006, -.045, .1)], .0035, 'Rope', 5, sm=2), pipe([(0, -.03, .155), (-.014, -.04, .125), (-.018, -.044, .11)], .0035, 'Rope', 5, sm=2)]
    # sand mound burying the bottom
    sand = organic([('ell', (0, 0, .0), (.17, .15, .05)), ('ell', (.08, .05, .01), (.07, .06, .04))], 'Sand', res=.008, tris=500, sm=3); cap(sand, 0)
    P.append(sand); P += crust(sand, 'Shell_Pink', 4, .009, 2, where=lambda c, n: n.z > .6, flat=.4)
    # glowing halo ring on the sand and a few sparkles
    P.append(ring_(.2, .007, 'Relic_Halo', (0, 0, .012), n=40, k=6, scale=(1, 1, .5)))
    for i, (x, y, z) in enumerate(((-.1, -.06, .23), (.12, -.02, .2), (.06, -.08, .28), (-.14, .05, .15))):
        r = .018 if i % 2 == 0 else .012; P.append(xform(slab(star(r*.28, r, 4), .003, 'Relic_Halo', c=0), (x, y, z)))
    return P

if main_for(__file__): run('misc')
