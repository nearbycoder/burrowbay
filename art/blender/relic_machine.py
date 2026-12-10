"""Relics, set 9 — Old Machine (720-850 m): whoever built the great gears left small marvels behind.
Brass, copper and verdigris, with a warm glow where something still ticks."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

@relic('clockwork_bird', view=(36, 14))
def clockwork_bird():
    """A brass songbird on a gear perch: riveted body, copper feather-plate wings, ruby eye and a wind-up key in its back."""
    body = organic([('ell', (0, .0, .1), (.032, .055, .036), (-18, 0, 0)), ('ell', (0, -.05, .135), (.028, .028, .027)), ('cap', (0, .04, .09), (0, .1, .075), .018, .006)], 'Relic_BrassAged', res=.003, tris=560)
    P = [body]
    # beak, eyes
    P += [cyl('bk', .008, .026, 'Relic_CopperAged', (0, -.084, .133), (95, 0, 0), bv=.001, n=8, r2=.0015)]
    for s in (-1, 1): P += [gem(.0075, .004, .003, 'Relic_Ruby', (s*.024, -.06, .143), (0, s*90, 0), n=8), ring_(.009, .0018, 'Relic_GoldTrim', (s*.022, -.06, .143), (0, 90, 0), n=12, k=4)]
    # wings: three overlapping feather plates each side
    for s in (-1, 1):
        for k in range(3):
            L = .075 - .014*k; f = slab([(0, -.012), (L*.75, -.012), (L, 0), (L*.75, .012), (0, .012)], .004, 'Relic_CopperAged' if k % 2 == 0 else 'Relic_BrassAged', c=.001)
            xform(f, rot=(0, 0, 90)); xform(f, (s*.034, -.02, .11-.012*k), (-12-6*k, s*-14, 0)); P.append(f)
            
    # tail fan
    for k in range(4):
        a = -27+18*k; t = slab([(-.007, 0), (.007, 0), (.009, .05), (0, .056), (-.009, .05)], .004, 'Relic_CopperAged' if k % 2 else 'Relic_BrassAged', c=.001)
        xform(t, rot=(0, a, 0)); xform(t, (0, .09, .075), (-70, 0, 0)); P.append(t)
    # wind-up key in the back
    P += [cyl('ks', .004, .03, 'Steel', (0, .02, .145), (-20, 0, 0), bv=0, n=8)]
    kb = slab(capsule(-.016, 0, .016, 0, .009, 6), .005, 'Steel', c=.0015); P.append(xform(kb, (0, .026, .168), (0, 0, 90)))
    # legs on a gear perch
    for s in (-1, 1): P += [cyl('lg', .003, .04, 'Iron', (s*.012, .0, .055), bv=0, n=6), pipe([(s*.012, -.014, .035), (s*.012, .0, .035), (s*.012, .01, .033)], .0028, 'Iron', 5, sm=0)]
    P += gear(.05, 12, .02, 'Relic_Patina', (0, 0, .02), (-90, 0, 0), spokes=4)
    return P

@relic('cog_heart', view=(26, 12))
def cog_heart():
    """A copper heart with a window onto a glowing core, little brass gears turning across its face and two pipe 'arteries'."""
    hrt = []
    for i in range(40):
        t = 2*math.pi*i/40; x = 16*math.sin(t)**3; z = 13*math.cos(t) - 5*math.cos(2*t) - 2*math.cos(3*t) - math.cos(4*t)
        hrt.append((x*.0058, z*.0058))
    P = [slab(hrt, .056, 'Relic_CopperAged', c=.014, poke=2)]
    P += [slab([(x*.5, z*.5+.004) for x, z in hrt], .064, 'Relic_CogGlow', c=.004, poke=1), slab([(x*.58, z*.58+.004) for x, z in hrt], .06, 'Relic_GoldTrim', c=.003, poke=0)]
    for x, z, r, n, m in ((-.058, .035, .026, 10, 'Relic_BrassAged'), (.055, .042, .02, 8, 'Relic_GoldTrim'), (.03, -.045, .016, 8, 'Relic_BrassAged')):
        P += gear(r, n, .006, m, (x, -.031, z), hub='Relic_CopperAged', hole=False)
    for i in range(0, 40, 4):
        x, z = hrt[i]; P.append(ball(.004, 'Relic_BrassAged', (x*.86, -.026, z*.86), u=6, v=4))
    P += [pipe([(-.025, 0, .055), (-.03, 0, .085), (-.012, 0, .1)], .011, 'Relic_BrassAged', 8, sm=2), pipe([(.03, .0, .055), (.036, 0, .08)], .009, 'Relic_CopperAged', 8, sm=0),
          ring_(.012, .003, 'Relic_GoldTrim', (-.012, 0, .1), (0, 90, 0), n=12, k=4), cyl('cp', .011, .006, 'Relic_GoldTrim', (.036, 0, .083), bv=.001, n=10)]
    return P

@relic('pressure_gauge', view=(28, 14), glass=('#F2FCFF', .16))
def pressure_gauge():
    """A brass pressure gauge: cream dial with a red danger arc, needle nudging the red, pipe stub and a little valve wheel."""
    P = [lat([(0, 0), (.07, 0), (.074, .006), (.074, .03), (.068, .036), (0, .036)], 'Relic_BrassAged', (0, 0, 0), (90, 0, 0), n=28)]
    P += [disc(.062, .004, 'Relic_GaugeFace', (0, -.036, 0), n=28, c=0), ring_(.066, .006, 'Relic_GoldTrim', (0, -.036, 0), (90, 0, 0), n=28, k=6)]
    for i in range(11):
        a = math.radians(225 - 27*i); r = .05; big = i % 2 == 0
        P.append(xform(cb((.0022, .002, .011 if big else .006), 'Ink', c=0), (r*math.cos(a), -.039, r*math.sin(a)), (0, 90-math.degrees(a), 0)))
    arc = [(.042*math.cos(math.radians(a)), -.039, .042*math.sin(math.radians(a))) for a in range(-45, 10, 6)]
    P.append(pipe(arc, .0035, 'Plastic_Red', 5, sm=0))
    P += [xform(slab([(-.003, -.008), (.003, -.008), (.0012, .046), (-.0012, .046)], .002, 'Plastic_Red', c=0), (0, -.041, 0), (0, 60, 0)), ball(.006, 'Iron', (0, -.042, 0), (1, .6, 1), u=8, v=5)]
    t = text('PSI', .008, .001, 'Ink', bv=.0002); P.append(xform(t, (0, -.0385, -.022)))
    # glass dome (real glass in game)
    P += [xform(ball(.063, 'Glass', (0, 0, 0), (1, .25, 1), u=20, v=8), (0, -.039, 0))]
    # stub pipe, hex nut, valve wheel
    P += [cyl('pp', .013, .05, 'Relic_BrassAged', (0, -.018, -.095), bv=.002, n=12), cyl('nut', .02, .014, 'Relic_BrassAged', (0, -.018, -.078), bv=.002, n=6)]
    P += [cyl('vv', .008, .03, 'Relic_BrassAged', (.025, -.018, -.11), (0, 90, 0), bv=.001, n=8), ring_(.016, .0032, 'Plastic_Red', (.042, -.018, -.11), (0, 90, 0), n=16, k=5)]
    for k in range(4): P.append(xform(cyl('sp', .0022, .03, 'Plastic_Red', bv=0, n=5), (.042, -.018, -.11), (45*k, 0, 0)))
    P += crust(P[0], 'Relic_Verdigris', 8, .006, 2, flat=.35)
    return P

@relic('gear_key', view=(20, 16))
def gear_key():
    """A long verdigris key whose bow is a gear: tiny gear teeth, a brass hub, a fluted shaft and a stepped bit."""
    P = gear(.045, 12, .012, 'Relic_Patina', (0, 0, 0), hub='Relic_BrassAged', hole=False, spokes=5)
    P += [slab(circ(.01, 10), .02, 'Relic_GoldTrim', c=.003)]
    P += [cyl('sh', .008, .17, 'Relic_Patina', (.12, 0, 0), (0, 90, 0), bv=.002, n=10)]
    for x in (.045, .06, .19): P.append(cyl('cl', .011, .008, 'Relic_BrassAged', (x, 0, 0), (0, 90, 0), bv=.002, n=10))
    P += [cb((.016, .008, .03), 'Relic_Patina', (.18, 0, -.02), c=.002), cb((.01, .008, .02), 'Relic_Patina', (.196, 0, -.016), c=.002), cb((.008, .008, .036), 'Relic_Patina', (.168, 0, -.022), c=.002)]
    P += crust(P[0], 'Relic_BrassAged', 5, .004, 3, flat=.4)
    return turn(P, rot=(0, 30, 0))

@relic('automaton_hand', view=(24, 12))
def automaton_hand():
    """A copper automaton hand, raised in a friendly wave: riveted palm, jointed fingers with brass knuckles, gear at the wrist."""
    P = [cb((.085, .03, .09), 'Relic_CopperAged', (0, 0, .07), c=.012, seg=2)]
    for x in (-.03, -.01, .01, .03): P.append(ball(.0035, 'Relic_BrassAged', (x, -.016, .03), u=6, v=4))
    fingers = [(-.03, .042, 14, -10), (-.01, .05, 4, -4), (.011, .047, -4, -8), (.031, .038, -13, -16)]
    for x, L, a, curl in fingers:
        segs = [L*.55, L*.45]; z = .115; P_f = []
        for k, l in enumerate(segs):
            P_f += [ball(.0098, 'Relic_BrassAged', (0, 0, z), u=8, v=5), cyl('fg', .0088, l-.006, 'Relic_CopperAged', (0, 0, z+l/2), bv=.002, n=8)]
            z += l
        P_f += [ball(.0088, 'Relic_CopperAged', (0, 0, z), (1, 1, 1.2), u=8, v=5)]
        turn(P_f, (0, 0, -.115)); turn(P_f, rot=(curl, -a, 0)); P += turn(P_f, (x, 0, .115))
    th = [ball(.011, 'Relic_BrassAged', (0, 0, 0), u=8, v=5), cyl('t1', .0095, .032, 'Relic_CopperAged', (0, 0, .017), bv=.002, n=8), ball(.0095, 'Relic_BrassAged', (0, 0, .035), u=8, v=5), cyl('t2', .009, .022, 'Relic_CopperAged', (0, 0, .047), bv=.002, n=8), ball(.009, 'Relic_CopperAged', (0, 0, .06), (1, 1, 1.2), u=8, v=5)]
    P += turn(th, (.046, -.008, .055), (-10, 58, 0))
    P += [cyl('wr', .032, .045, 'Relic_BrassAged', (0, 0, .005), bv=.004, n=16, r2=.036)]
    P += gear(.03, 10, .008, 'Relic_GoldTrim', (0, -.02, .0), (0, 0, 0), hub='Relic_CopperAged', hole=True)
    for i in range(8):
        a = 2*math.pi*i/8; P.append(ball(.0035, 'Relic_GoldTrim', (.034*math.cos(a), .034*math.sin(a), .025), u=6, v=4))
    P += [slab(star(.006, .014, 5), .004, 'Relic_CogGlow', (0, -.017, .075), c=.001)]
    return P

if main_for(__file__): run('machine')
