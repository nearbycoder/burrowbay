"""Relics, set 2 — Clayfolk (Driftclay, 40-100 m): fired-clay keepsakes of the island's first settlers.
Terracotta with teal/cream slip paint, chipped and a little lumpy."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

def zig(c, amp=.008, per=10, z0=0):
    a = math.atan2(c.y, c.x); t = (a/(2*math.pi)*per) % 1; return z0 + amp*(4*abs(t-.5)-1)

@relic('clay_whistle', view=(30, 34))
def clay_whistle():
    """A round ocarina with a stubby mouthpiece, four finger holes and a painted zigzag band."""
    body = organic([('ell', (0, 0, 0), (.085, .062, .056)), ('cap', (.06, 0, .004), (.118, 0, .012), .028, .019)], 'Clay', res=.0035, tris=1100)
    rough(body, .0012, 60, 3)
    P = [body]
    def band(z, r, m, zz=0, per=9):
        k = math.sqrt(max(0, 1-(z/.056)**2)); pts = []
        for i in range(36):
            a = 2*math.pi*i/36; t = (i/36*per) % 1; dz = zz*(4*abs(t-.5)-1); kk = math.sqrt(max(0, 1-((z+dz)/.056)**2))
            pts.append((.0855*kk*math.cos(a), .0625*kk*math.sin(a), z+dz))
        pts = [p for p in pts if p[0] < .07]
        return pipe(onto(pts, body, 0), r, m, 5, sm=0, closed=False)
    P += [band(.012, .0024, 'Relic_GlazeTeal'), band(-.018, .0024, 'Relic_GlazeTeal')]
    dots = [(.08*math.cos(2*math.pi*(i+.5)/16), .06*math.sin(2*math.pi*(i+.5)/16), -.003) for i in range(16) if math.cos(2*math.pi*(i+.5)/16) < .8]
    P += [ball(.0052, 'Relic_GlazeCream', p, u=6, v=4) for p in onto(dots, body, .0)]
    top = lambda x, y: .056*math.sqrt(max(0, 1-(x/.085)**2-(y/.062)**2))
    for x, y, r in ((-.045, -.02, .0085), (-.012, -.028, .0075), (.022, -.022, .0068), (-.02, .022, .0075)):
        P.append(ball(r, 'Soil', (x, y, top(x, y)-.001), (1, 1, .35), u=10, v=4))
        P.append(ring_(r+.001, .0022, 'Relic_ClayRed', (x, y, top(x, y)-.0005), n=10, k=4))
    # windway slot and the voicing hole on top
    P += [cb((.016, .012, .004), 'Soil', (.12, 0, .028), c=.002), cb((.016, .008, .006), 'Soil', (.072, 0, .045), (0, -25, 0), c=.002)]
    # a cord loop through a lug on the back
    P += [ring_(.012, .0045, 'Relic_ClayRed', (-.07, .03, .03), (90, 0, 30), n=14, k=6), pipe([(-.07, .044, .042), (-.09, .07, .05), (-.11, .07, .02), (-.1, .05, .0)], .0028, 'Rope', 6)]
    return P

@relic('painted_bead', view=(24, 18))
def painted_bead():
    """A big round slip-painted bead hanging on a knotted cord loop with little companion beads."""
    prof = [(.011, -.05)] + [(.011+.055*math.sin(math.pi*i/12), -.05*math.cos(math.pi*i/12)) for i in range(1, 12)] + [(.011, .05), (.011, -.05)]
    b = lat(prof, 'Relic_GlazeTeal', n=28, angle=60); rough(b, .0008, 50, 5)
    paint(b, 'Relic_GlazeCream', lambda c, n: abs(c.z) < .016)
    paint(b, 'Relic_ClayRed', lambda c, n: abs(c.z) > .038)
    P = [b]
    zz = [(.07*math.cos(2*math.pi*i/20), .07*math.sin(2*math.pi*i/20), .011*(1 if i % 2 else -1)) for i in range(20)]
    P += [pipe(onto(zz, b, .002), .0042, 'Relic_ClayRed', 5, sm=0, closed=True)]
    dots = [(.07*math.cos(2*math.pi*(i+.5)/10), .07*math.sin(2*math.pi*(i+.5)/10), .027) for i in range(10)] + [(.07*math.cos(2*math.pi*i/10), .07*math.sin(2*math.pi*i/10), -.027) for i in range(10)]
    P += [ball(.0058, 'Paint_Lemon', p, u=6, v=4) for p in onto(dots, b, .0)]
    # cord loop through the hole, knotted above, with two small beads
    loop = [(0, 0, -.07), (0, 0, -.045), (0, 0, .05), (0, 0, .075)] + [(.05*math.sin(math.pi*i/8), .0, .075+.075*(1-math.cos(math.pi*i/8))) for i in range(1, 8)] + [(0, 0, .225)]
    left = [(-x, y, z) for x, y, z in loop[4:]]
    P += [pipe(loop[:4], .0042, 'Rope', 7, sm=0), pipe([(0, 0, .072)] + loop[4:], .0042, 'Rope', 7, sm=3), pipe([(0, 0, .072)] + left, .0042, 'Rope', 7, sm=3)]
    P += [ball(.009, 'Rope', (0, 0, .072), u=8, v=5), ball(.009, 'Rope', (0, 0, -.073), u=8, v=5)]
    P += [pipe([(0, 0, -.075), (.008, -.004, -.1), (.004, -.008, -.12)], .0035, 'Rope', 6), pipe([(0, 0, -.075), (-.01, .002, -.098), (-.014, -.004, -.115)], .0035, 'Rope', 6)]
    for x, z, m, r in ((.036, .1, 'Relic_ClayRed', .013), (-.036, .1, 'Relic_GlazeBlue', .013), (.05, .14, 'Relic_GlazeCream', .01), (-.05, .14, 'Relic_GlazeCream', .01)):
        P.append(ball(r, m, (x, 0, z), u=12, v=7))
    return P

@relic('handprint_tile', pose=(-18, 0, 0), view=(24, 22))
def handprint_tile():
    """A square clay tile with a small handprint pressed in, a dotted border and a chipped corner."""
    W = .2
    out = [(-W/2, -W/2), (W/2, -W/2), (W/2, W/2-.03), (W/2-.012, W/2-.018), (W/2-.028, W/2-.014), (W/2-.04, W/2), (-W/2, W/2)]
    t = slab(out, .024, 'Clay', c=.005)
    P = [t]
    # the hand: palm plus five fingers, slightly sunk into the face
    hand = [slab(capsule(-.012, -.03, .012, -.03, .036, 8), .004, 'Relic_ClayRed', c=.001)]
    for x0, z0, x1, z1, r in ((-.045, -.03, -.078, .002, .011), (-.026, .0, -.036, .056, .0105), (-.004, .006, -.003, .066, .011), (.017, .002, .026, .06, .0105), (.034, -.01, .05, .036, .0095)):
        hand.append(slab(capsule(x0, z0, x1, z1, r, 5), .004, 'Relic_ClayRed', c=.001))
    P += turn(hand, (0, -.0115, -.008))
    # finger-pad hollows
    for x, z in ((-.078, .002), (-.036, .056), (-.003, .066), (.026, .06), (.05, .036)):
        P.append(ball(.0075, 'Relic_FossilDark', (x, -.0128, z-.008), (1, .2, 1), u=10, v=6))
    # dotted teal border and cream sun in the corner
    for i in range(14):
        s = i/14*4; side = int(s); f = s-side; d = W/2-.014
        x, z = [(-d+2*d*f, -d), (d, -d+2*d*f), (d-2*d*f, d), (-d, d-2*d*f)][side]
        if x > .06 and z > .06: continue
        P.append(ball(.0055, 'Relic_GlazeTeal', (x, -.012, z), (1, .45, 1), u=10, v=6))
    P += [slab(star(.009, .016, 8), .003, 'Relic_GlazeCream', (-.068, -.0125, -.066), c=.0008), ball(.008, 'Relic_GlazeCream', (-.068, -.0135, -.066), (1, .4, 1), u=10, v=6)]

    return P

@relic('clay_gull', view=(40, 16))
def clay_gull():
    """A little glazed gull figurine on a round plinth: folded grey wings with black tips, big yellow beak with the red spot."""
    body = organic([('ell', (0, .015, .07), (.036, .068, .034), (-14, 0, 0)), ('ell', (0, -.055, .118), (.03, .033, .031)), ('cap', (0, -.035, .088), (0, -.05, .11), .027, .025),
                    ('cap', (0, .06, .075), (0, .115, .092), .02, .006)], 'Relic_GlazeCream', res=.0035, tris=1200)
    P = [body]
    for s in (-1, 1):
        w = organic([('ell', (s*.03, .025, .082), (.011, .058, .026), (-16, s*-10, 0)), ('cap', (s*.028, .06, .088), (s*.022, .118, .1), .016, .005)], 'Fur_Grey', res=.003, tris=420, sm=3)
        paint(w, 'Ink', lambda c, n: c.y > .085); P.append(w)
        P += [ball(.0058, 'Ink', (s*.025, -.072, .128), (1, 1, 1.1), u=10, v=6), ball(.002, 'Paint_White', (s*.0275, -.077, .131), u=6, v=4)]
    P += [cyl('bk', .011, .042, 'Beak', (0, -.098, .112), (98, 0, 0), bv=.002, n=12, r2=.004), ball(.0045, 'Plastic_Red', (0, -.11, .106), u=8, v=5)]
    for s in (-1, 1):
        P += [cyl('lg', .0045, .03, 'Beak', (s*.014, .0, .043), bv=0, n=8), slab([(-.013, 0), (.013, 0), (0, -.02)], .005, 'Beak', (s*.014, -.008, .027), (90, 0, 0), c=.001)]
    P += [lat([(0, 0), (.07, 0), (.074, .004), (.074, .018), (.068, .025), (0, .025)], 'Clay', n=28)]
    paint(P[-1], 'Relic_GlazeTeal', lambda c, n: .007 < c.z < .016 and c.length > .06)
    rough(P[-1], .0008, 50, 7)
    return P

@relic('fisher_charm', view=(22, 14))
def fisher_charm():
    """A clay fish talisman on a cord loop, scales scratched in and painted, with a blue bead and a cockle shell."""
    out = []
    for i in range(24):
        t = 2*math.pi*i/24; out.append((.075*math.cos(t), .042*math.sin(t)*(1-.25*math.cos(t))))
    out = [p for p in out if p[0] > -.07] + [(-.07, -.004)]
    tail = [(-.06, 0), (-.11, .045), (-.098, 0), (-.11, -.045)]
    f = slab(out, .022, 'Relic_ClayPale', c=.007); P = [f, slab(tail, .016, 'Relic_ClayRed', c=.005)]
    # scales: zigzag lines scratched in and filled with teal slip
    for i in range(3):
        x = -.04+i*.022; h = .034*math.sqrt(max(0, 1-(x/.08)**2))
        P.append(pipe([(x + (.006 if j % 2 else 0), -.011, -h+2*h*j/6) for j in range(7)], .0022, 'Relic_GlazeTeal', 5, sm=0))
    P += [pipe([(.032, -.011, .03), (.026, -.011, .0), (.032, -.011, -.03)], .003, 'Relic_ClayRed', 5)]
    P += [ball(.011, 'Relic_GlazeCream', (.05, -.009, .01), (1, .4, 1), u=12, v=6), ball(.006, 'Ink', (.051, -.013, .01), (1, .4, 1), u=10, v=6)]
    # mouth
    P += [pipe([(.072, -.011, -.006), (.064, -.012, -.01), (.058, -.011, -.008)], .0016, 'Ink', 5)]
    # hanging cord with bead + shell
    P += [ring_(.008, .0035, 'Relic_ClayRed', (.0, 0, .036), (0, 0, 0), n=12, k=6)]
    P[-1].data.transform(Matrix.Rotation(math.radians(90), 4, 'Y')); P[-1].data.transform(Matrix.Translation((0, 0, .0)))
    P += [pipe([(-.004, 0, .04), (-.018, 0, .068), (-.008, 0, .095), (0, 0, .1), (.008, 0, .095), (.018, 0, .068), (.004, 0, .04)], .0028, 'Rope', 6)]
    P += [ball(.012, 'Relic_GlazeBlue', (-.016, -.002, .066), u=12, v=8)]
    sh = lat([(0, 0), (.014, .0), (.013, .004), (.007, .008), (0, .009)], 'Shell_Pink', n=14, scale=(1, .9, 1))
    paint(sh, 'Coral_Orange', lambda c, n: int((math.atan2(c.y, c.x)+math.pi)/(2*math.pi)*14) % 2 == 0 and c.z > .003)
    P += turn([sh], (.018, -.004, .062), (90, 0, 20))
    return turn(P, rot=(0, 0, 0))

if main_for(__file__): run('clayfolk')
