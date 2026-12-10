"""Relics, set 11 — Oddities (any depth): toys and trinkets that have no business being down here."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

@relic('toy_digger', view=(34, 18))
def toy_digger():
    """A chunky yellow toy excavator: rubber tracks, cab with a window, two-part arm and a toothy red bucket."""
    P = []
    for s in (-1, 1):
        P += [cb((.15, .035, .045), 'Rubber', (0, s*.05, .024), c=.018, seg=3)]
        for x in (-.05, 0, .05): P.append(cyl('wh', .016, .038, 'Plastic_Red', (x, s*.05, .024), (90, 0, 0), bv=.003, n=12))
    P += [cb((.13, .08, .02), 'Plastic_Black', (0, 0, .05), c=.005), cyl('tt', .045, .012, 'Plastic_Black', (0, 0, .064), bv=.003, n=16)]
    P += [cb((.11, .09, .05), 'Relic_DiggerYellow', (.01, 0, .094), c=.012, seg=2), cb((.055, .07, .06), 'Relic_DiggerYellow', (.035, 0, .145), c=.012, seg=2)]
    P += [cb((.004, .05, .035), 'Relic_Lens', (.0075, 0, .148), c=.002), cb((.035, .004, .03), 'Relic_Lens', (.04, -.036, .148), c=.002)]
    P += [cyl('ex', .006, .04, 'Steel', (.06, .03, .13), bv=.001, n=8), cb((.03, .01, .02), 'Plastic_Black', (.068, 0, .09), c=.003)]
    # arm and bucket reaching forward (-X)
    P += [cb((.1, .03, .028), 'Relic_DiggerYellow', (-.07, -.01, .13), (0, -32, 0), c=.01), cb((.08, .026, .024), 'Relic_DiggerYellow', (-.125, -.01, .1), (0, 50, 0), c=.009)]
    for p in ((-.03, -.01, .105), (-.112, -.01, .157), (-.15, -.01, .07)): P.append(cyl('pin', .009, .04, 'Steel', p, (90, 0, 0), bv=.002, n=10))
    bk = slab([(0, 0), (.04, 0), (.05, .03), (.03, .045), (0, .04)], .05, 'Plastic_Red', c=.006)
    P += [xform(bk, (-.18, -.01, .03), (0, 20, 0))]
    for k in range(4): P.append(cyl('th', .005, .015, 'Steel', (-.183, -.03+.013*k, .022), (0, 40, 0), bv=0, n=6, r2=.001))
    P += [ball(.008, 'Plastic_Red', (.035, 0, .18), u=8, v=5)]
    return P

@relic('windup_crab', view=(26, 30))
def windup_crab():
    """A red tin wind-up crab: printed shell, googly eyes on stalks, big pincers, skittery legs and a silver key."""
    shell = lat([(0, .06), (.03, .058), (.055, .05), (.07, .035), (.074, .02), (.07, .012), (0, .012)], 'Relic_TinRed', n=28, scale=(1, .75, 1), angle=50)
    paint(shell, 'Paint_Lemon', lambda c, n: abs(c.z - .045) < .004 and c.length > .03)
    P = [shell, lat([(0, .012), (.068, .012), (.064, .004), (0, .002)], 'Relic_TinSilver', n=28, scale=(1, .75, 1))]
    for x, y in ((-.025, -.015), (.025, -.015), (0, .02), (-.035, .015), (.035, .015)): P.append(ball(.006, 'Paint_Lemon', (x, y, .06-.012*abs(x)/.035), (1, 1, .4), u=8, v=4))
    for s in (-1, 1):
        P += [cyl('es', .004, .03, 'Relic_TinSilver', (s*.02, -.04, .065), bv=0, n=6), ball(.011, 'Eye_White', (s*.02, -.042, .085), u=10, v=6), ball(.006, 'Eye_Pupil', (s*.02+.002*s, -.051, .087), u=8, v=5)]
        # claws
        P += [pipe([(s*.06, -.03, .03), (s*.09, -.06, .04), (s*.085, -.09, .05)], .007, 'Relic_TinRed', 7, sm=2)]
        cl = [ball(.02, 'Relic_TinRed', (0, 0, 0), (1, .7, .9), u=12, v=7), cyl('p1', .008, .03, 'Relic_TinRed', (-.006, -.02, .006), (80, 0, 0), bv=.002, n=8, r2=.002), cyl('p2', .007, .026, 'Relic_TinRed', (.008, -.018, -.006), (100, 0, 0), bv=.002, n=8, r2=.002)]
        P += turn(cl, (s*.085, -.1, .052), (0, 0, s*-20))
        for k in range(3):
            y0 = -.01 + .022*k; P.append(pipe([(s*.06, y0, .018), (s*.095, y0+.005, .03), (s*.115, y0+.01, .0)], .0045, 'Relic_TinRed', 6, sm=2))
    P += [cyl('ks', .004, .03, 'Relic_TinSilver', (0, .05, .062), (-60, 0, 0), bv=0, n=6), xform(slab(capsule(-.016, 0, .016, 0, .009, 6), .005, 'Relic_TinSilver', c=.0015), (0, .066, .075), (-60, 0, 0))]
    return P

@relic('yoyo', view=(22, 18))
def yoyo():
    """A glossy green yo-yo with a racing stripe, mid-spin, its string looping up to a finger knot."""
    half = [(0, 0), (.035, .0), (.052, .006), (.058, .016), (.058, .024), (.05, .028), (0, .03)]
    P = []
    for s in (-1, 1):
        h = lat(half, 'Relic_YoyoGreen', n=28, angle=50); paint(h, 'Plastic_White', lambda c, n: abs(c.length - .056) < .004 and abs(n.z) < .6)
        P.append(xform(h, (0, 0, .004*s), (0 if s > 0 else 180, 0, 0)))
        P += [xform(disc(.026, .004, 'Plastic_White', n=20, c=.001), (0, 0, s*.0325), (90, 0, 0)), xform(slab(star(.008, .016, 5), .004, 'Plastic_Red', c=.001), (0, 0, s*.035), (90 if s > 0 else -90, 0, 0))]
    P = turn(P, rot=(90, 0, 0))
    P += [cyl('ax', .008, .012, 'Steel', (0, 0, 0), (90, 0, 0), bv=0, n=10)]
    P += [pipe([(0, 0, .009), (.006, 0, .05), (-.008, 0, .09), (0, 0, .12)], .002, 'Paper', 5, sm=3), ring_(.011, .0024, 'Paper', (0, 0, .131), (90, 0, 0), n=14, k=4)]
    return turn(P, rot=(0, 0, 25))

@relic('snow_globe', view=(26, 12), glass=('#E8FAFF', .18))
def snow_globe():
    """A snow globe on a turned wooden base: inside, a tiny red-and-white lighthouse on a snowy rock, flakes drifting."""
    P = [lat([(0, 0), (.07, 0), (.074, .006), (.07, .03), (.06, .045), (.055, .05), (0, .05)], 'Wood_Walnut', n=28), ring_(.068, .003, 'Relic_GoldTrim', (0, 0, .03), n=28, k=4)]
    P += [xform(slab(rrect(.05, .016, .004, 3), .004, 'Relic_GoldTrim', c=.001), (0, -.066, .02), (-12, 0, 0))]
    P += [ball(.06, 'Glass', (0, 0, .1), u=24, v=14)]
    isl = organic([('ell', (0, 0, .055), (.04, .035, .016)), ('ell', (.015, -.01, .062), (.02, .02, .014))], 'Relic_Snow', res=.003, tris=300, sm=3)
    P += [isl, lat([(0, .056), (.034, .056), (.034, .05), (0, .05)], 'Rock_Dark', n=16)]
    lh = lat([(0, 0), (.011, 0), (.009, .05), (0, .05)], 'Plastic_Red', (0, 0, .062), n=12)
    paint(lh, 'Plastic_White', lambda c, n: int((c.z-.062)/.0125) % 2 == 1)
    P += [lh, lat([(0, .112), (.0095, .112), (.0095, .118), (0, .118)], 'Iron', n=10), cyl('lm', .007, .012, 'Glow_Warm', (0, 0, .124), bv=0, n=10), lat([(0, .13), (.011, .13), (0, .142)], 'Plastic_Red', n=10)]
    P += [cb((.005, .002, .008), 'Relic_Lens', (0, -.0095, .09), c=.001)]
    rnd = random.Random(2)
    for i in range(16):
        a = rnd.uniform(0, 2*math.pi); r = rnd.uniform(.015, .048); z = rnd.uniform(.075, .145)
        if math.hypot(r, z-.1) < .055: P.append(ball(.0032, 'Relic_Snow', (r*math.cos(a), r*math.sin(a), z), u=6, v=4))
    return P

@relic('tin_robot', view=(30, 12))
def tin_robot():
    """A classic tin toy robot: boxy and riveted, glowing eyes, chest dials, an antenna bobble and a wind-up key."""
    P = [cb((.08, .055, .09), 'Relic_TinBlue', (0, 0, .1), c=.01, seg=2), cb((.06, .05, .05), 'Relic_TinSilver', (0, 0, .175), c=.01, seg=2)]
    P += [cb((.05, .004, .028), 'Screen_Dark', (0, -.026, .177), c=.004)]
    for s in (-1, 1): P += [ball(.007, 'Relic_EyeGlow', (s*.013, -.029, .18), (1, .6, 1), u=10, v=6), cyl('er', .009, .012, 'Relic_TinRed', (s*.033, 0, .177), (0, 90, 0), bv=.002, n=10)]
    P += [cb((.02, .003, .004), 'Relic_TinRed', (0, -.0275, .165), c=.001)]
    P += [cyl('an', .0025, .04, 'Relic_TinSilver', (0, 0, .215), bv=0, n=6), ball(.008, 'Relic_TinRed', (0, 0, .238), u=10, v=6)]
    # chest panel: dials and buttons
    P += [cb((.056, .004, .05), 'Relic_TinSilver', (0, -.028, .105), c=.004)]
    for x, m in ((-.014, 'Relic_GaugeFace'), (.014, 'Relic_GaugeFace')):
        P += [xform(disc(.01, .004, m, n=14, c=.001), (x, -.031, .115)), xform(cb((.0015, .002, .008), 'Plastic_Red', c=0), (x, -.0335, .117), (0, 35 if x < 0 else -50, 0))]
    for x, m in ((-.016, 'Plastic_Red'), (0, 'Paint_Lemon'), (.016, 'Leaf')): P.append(ball(.0045, m, (x, -.031, .09), (1, .6, 1), u=8, v=5))
    for i in range(6):
        P.append(ball(.0028, 'Relic_TinSilver', (-.035+.014*i, -.028, .14), u=6, v=4))
    # arms, claws, legs, feet
    for s in (-1, 1):
        P += [ball(.012, 'Relic_TinSilver', (s*.045, 0, .13), u=10, v=6), cyl('ar', .009, .06, 'Relic_TinRed', (s*.052, -.006, .098), (12, s*-10, 0), bv=.002, n=10)]
        P += [ring_(.011, .004, 'Relic_TinSilver', (s*.057, -.012, .06), (90, 0, 0), n=12, k=5)]
        P += [cb((.026, .03, .045), 'Relic_TinSilver', (s*.02, 0, .035), c=.006), cb((.032, .05, .016), 'Relic_TinRed', (s*.02, -.006, .008), c=.006)]
    P += [cyl('ks', .004, .025, 'Relic_TinSilver', (0, .04, .11), (90, 0, 0), bv=0, n=6), xform(slab(capsule(-.018, 0, .018, 0, .01, 6), .005, 'Relic_TinSilver', c=.0015), (0, .055, .11))]
    return P

if main_for(__file__): run('oddities')
