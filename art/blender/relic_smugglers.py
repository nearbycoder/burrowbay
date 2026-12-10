"""Relics, set 3 — Smugglers (Smuggler's Loam, 100-180 m): a smuggling crew's kit, buried in a hurry.
Aged brass with verdigris, salt-cured leather, stoneware."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

@relic('brass_compass', view=(20, 40))
def brass_compass():
    """Pocket compass, lid flipped open on its hinge, red needle pointing north, a bail ring and green patina."""
    case = lat([(0, 0), (.062, 0), (.068, .004), (.07, .014), (.068, .024), (.064, .028), (.058, .028), (.058, .022), (0, .022)], 'Relic_BrassAged', n=24, angle=50)
    P = [case, disc(.058, .002, 'Relic_GaugeFace', (0, 0, .022), (-90, 0, 0), n=24, c=0)]
    # compass rose: 8-point star, ring of ticks, letters
    P += [slab(star(.007, .045, 4, a0=90), .0016, 'Relic_PaperAged', (0, 0, .0235), (-90, 0, 0), c=.0004), slab(star(.005, .03, 4, a0=135), .0018, 'Relic_GoldTrim', (0, 0, .0237), (-90, 0, 0), c=.0004)]
    for i in range(16):
        a = 2*math.pi*i/16; r = .052
        P.append(cb((.0016, .006 if i % 4 == 0 else .0035, .0012), 'Ink', (r*math.cos(a), r*math.sin(a), .0232), (0, 0, math.degrees(a)+90), c=0))
    nt = text('N', .011, .0012, 'Plastic_Red', (0, 0, 0), bv=.0002); xform(nt, (0, -.0, 0), (-90, 0, 0)); xform(nt, (0, .0365, .0242)); P.append(nt)
    # needle (red north, white south), pivot jewel
    P += [slab([(0, .048), (.009, 0), (0, -.004), (-.009, 0)], .004, 'Plastic_Red', (0, 0, .03), (-90, 0, 0), c=.0008),
          slab([(0, -.048), (.009, 0), (0, .004), (-.009, 0)], .004, 'Relic_HatNavy', (0, 0, .03), (-90, 0, 0), c=.0008), ball(.0055, 'Relic_GoldTrim', (0, 0, .032), u=10, v=6)]
    # glass bezel ring
    P += [ring_(.059, .0028, 'Relic_BrassAged', (0, 0, .028), n=32, k=6)]
    # hinge at the back and the open lid standing up, engraved with a crown-and-anchor-ish star
    P += crust(case, 'Relic_Verdigris', 14, .005, 3, where=lambda c, n: n.z < .5)
    P += [cyl('hg', .005, .03, 'Relic_BrassAged', (0, .067, .026), (0, 90, 0), bv=.001, n=10)]
    lid = [lat([(0, .0), (.062, 0), (.068, .004), (.07, .014), (.066, .02), (0, .016)], 'Relic_BrassAged', n=24, angle=50),
           slab(star(.012, .03, 5), .002, 'Relic_GoldTrim', (0, 0, -.001), (90, 0, 0), c=.0005), ring_(.045, .0018, 'Relic_GoldTrim', (0, 0, -.0005), n=28, k=4)]
    lid += crust(lid[0], 'Relic_Verdigris', 10, .005, 5, where=lambda c, n: n.z > .2)
    turn(lid, (0, -.07, 0)); turn(lid, rot=(-108, 0, 0)); P += turn(lid, (0, .067, .028))
    # bail ring at the front
    P += [cyl('st', .006, .012, 'Relic_BrassAged', (0, -.074, .014), (90, 0, 0), bv=.001, n=10), ring_(.014, .0035, 'Relic_BrassAged', (0, -.092, .014), (0, 0, 0), n=18, k=6)]
    return P

@relic('spyglass', view=(30, 22))
def spyglass():
    """Three-draw brass spyglass with a leather-wrapped barrel, pulled out a little and lying at a jaunty angle."""
    P = []
    secs = [(-.2, -.06, .034, 'Relic_BrassAged'), (-.07, .07, .027, 'Relic_BrassAged'), (.06, .16, .021, 'Relic_BrassAged'), (.15, .21, .016, 'Relic_BrassAged')]
    for x0, x1, r, m in secs:
        P.append(cyl('s', r, x1-x0, m, ((x0+x1)/2, 0, 0), (0, 90, 0), bv=.002, n=18))
        P.append(cyl('lip', r+.004, .012, 'Relic_GoldTrim', (x1-.006, 0, 0), (0, 90, 0), bv=.0015, n=16))
    # leather wrap with stitching on the big barrel
    P += [cyl('lw', .0365, .1, 'LeatherTan', (-.13, 0, 0), (0, 90, 0), bv=.003, n=20)]
    for i in range(4): P.append(ring_(.037, .0014, 'Relic_PaperAged', (-.165+i*.024, 0, 0), (0, 90, 0), n=16, k=3))
    # objective end: flared hood + glass
    P += [lat([(.036, 0), (.042, .0), (.044, .02), (.04, .024), (.034, .022)], 'Relic_GoldTrim', (-.2, 0, 0), (0, -90, 0), n=20), disc(.033, .004, 'Relic_Lens', (-.218, 0, 0), (0, 0, 90), n=20, c=.001)]
    P += [slab([(-.012, .006), (.0, .02), (.006, .016), (-.006, .002)], .0015, 'Relic_LensGlint', (-.2205, 0, 0), (0, 0, 90), c=0)]
    # eyepiece
    P += [cyl('ep', .012, .02, 'Relic_BrassAged', (.22, 0, 0), (0, 90, 0), bv=.002, n=16), disc(.008, .002, 'Ink', (.231, 0, 0), (0, 0, 90), n=14, c=0)]
    # verdigris and a lanyard
    P += crust(P[2], 'Relic_Verdigris', 8, .005, 2) + crust(P[4], 'Relic_Verdigris', 6, .004, 4)
    return turn(P, rot=(0, 18, -28))

@relic('rum_jug', view=(26, 18))
def rum_jug():
    """Two-tone stoneware jug: cream belly, treacle-brown shoulders, cork with wax and XXX on the front."""
    prof = [(0, 0), (.07, 0), (.078, .006), (.085, .03), (.088, .07), (.084, .11), (.074, .14), (.055, .165), (.032, .182), (.022, .195), (.021, .215), (.027, .22), (.027, .232), (.02, .236), (0, .236)]
    J = lat(prof, 'Relic_Stoneware', n=28, angle=50)
    paint(J, 'Relic_StonewareDark', lambda c, n: c.z > .118)
    speckle(J, 'Loam', .05, 50, 2)
    P = [J]
    P += [lat([(0, .22), (.019, .22), (.02, .26), (.017, .265), (0, .265)], 'Cork', n=14), lat([(0, .257), (.021, .255), (.024, .262), (.02, .27), (0, .272)], 'Relic_WaxRed', n=14)]
    # handle from neck to shoulder
    P += [pipe([(.018, 0, .205), (.05, 0, .218), (.078, 0, .198), (.092, 0, .155), (.083, 0, .118)], .01, 'Relic_StonewareDark', 10, radii=[.008, .01, .01, .01, .008], sm=3)]
    # XXX stamped on the belly
    t = text('XXX', .042, .004, 'Relic_StonewareDark', (0, 0, .07)); rad = lambda z: .0875
    wrap_z(t, rad); P.append(t)
    # loop of rope round the neck with a tag
    P += [ring_(.025, .004, 'Rope', (0, 0, .2), n=16, k=6), pipe([(0, -.025, .2), (-.01, -.04, .17), (-.012, -.045, .15)], .0025, 'Rope', 5), ball(.005, 'Rope', (-.012, -.045, .148), u=8, v=5)]
    return P

@relic('smuggler_ledger', pose=(0, 0, 0), view=(28, 30))
def smuggler_ledger():
    """A fat oxblood-leather ledger: brass corners, a strap with a buckle, a ribbon marker and an embossed gold star."""
    W, H, T = .2, .26, .055
    P = [cb((W, .008, H), 'Relic_LedgerRed', (0, -T/2+.004, 0), c=.003), cb((W, .008, H), 'Relic_LedgerRed', (0, T/2-.004, 0), c=.003)]
    P += [cb((W-.012, T-.012, H-.012), 'Relic_PaperAged', (.004, 0, 0), c=.002)]
    for i in range(5): P.append(cb((.0005, T-.014, H-.016), 'Paper_Old', (W/2-.002, -.018+i*.009, 0), c=0))
    # rounded spine
    P += [cyl('sp', T/2, H, 'Relic_LedgerRed', (-W/2, 0, 0), bv=.002, n=16)]
    for z in (-.08, .0, .08): P.append(ring_(T/2+.001, .0025, 'Relic_GoldTrim', (-W/2, 0, z), n=16, k=5))
    # brass corners on the fore-edge side of the front cover
    for sz in (-1, 1):
        P.append(slab([(0, 0), (-.035, 0), (0, -.035*sz)], .004, 'Relic_BrassAged', (W/2-.001, -T/2-.0005, sz*(H/2-.001)), c=.0008))
    # embossed gold compass star + border
    P += [slab(star(.009, .035, 4), .002, 'Relic_GoldTrim', (.0, -T/2-.0005, .04), c=.0005), ring_(.03, .0015, 'Relic_GoldTrim', (0, -T/2-.0005, .04), (90, 0, 0), n=24, k=4)]
    P += [pipe([(-W/2+.012, -T/2-.001, z), (W/2-.012, -T/2-.001, z)], .0012, 'Relic_GoldTrim', 4, sm=0) for z in (-H/2+.014, H/2-.014)]
    # strap round the middle: front tongue, over the fore-edge, across the back, brass buckle
    zs = -.065
    P += [cb((.072, .004, .026), 'Leather', (W/2-.034, -T/2-.004, zs), c=.0015), cb((.005, T+.012, .026), 'Leather', (W/2+.002, 0, zs), c=.0015), cb((W, .004, .026), 'Leather', (0, T/2+.004, zs), c=.0015)]
    P += [slab(rrect(.034, .036, .006, 3), .004, 'Relic_BrassAged', (.06, -T/2-.007, zs), c=.001), cb((.026, .004, .02), 'Leather', (.06, -T/2-.007, zs), c=.001), cb((.003, .004, .03), 'Relic_BrassAged', (.054, -T/2-.011, zs), c=.0008)]
    # ribbon marker
    P += [pipe([(.05, 0, -H/2+.004), (.055, -.004, -H/2-.03), (.05, -.006, -H/2-.05)], .004, 'Relic_WaxRed', 4, sm=3)]
    return turn(P, rot=(-12, 0, -14))

@relic('lockpick_roll', view=(16, 22))
def lockpick_roll():
    """A tan leather tool roll laid open: stitched pockets with a fan of picks, the rolled-up end and its tie cord."""
    W, H = .26, .14
    base = slab(rrect(W, H, .012, 3), .006, 'LeatherTan', c=.002); P = [base]
    # rolled end on the right
    P += [cyl('rl', .022, H, 'LeatherTan', (W/2+.012, .012, 0), bv=.004, n=16), ring_(.0225, .0018, 'Relic_PaperAged', (W/2+.012, .012, .05), n=16, k=4)]
    # pocket band across the bottom with stitches
    P += [slab(rrect(W-.02, .06, .006, 3), .004, 'Leather', (-.01, -.004, -.035), c=.0015)]
    for i in range(7):
        x = -.11+i*.032; P.append(cb((.0015, .002, .058), 'Relic_PaperAged', (x, -.0065, -.035), c=0))
    # picks fanned out of the pockets: steel shafts, different tips, wooden handles
    tips = ['hook', 'diamond', 'rake', 'ball', 'half', 'hook', 'wave']
    for i, tp in enumerate(tips):
        x = -.094+i*.032; ang = (i-3)*3
        tool = [cyl('h', .0058, .055, ['Wood', 'Wood_Walnut', 'Relic_BrassAged'][i % 3], (0, 0, -.03), bv=.0015, n=8), cyl('sh', .0022, .07, 'Steel', (0, 0, .03), bv=0, n=6)]
        z = .066
        if tp == 'hook': tool.append(pipe([(0, 0, z), (0, 0, z+.006), (.006, 0, z+.012), (.008, 0, z+.006)], .0022, 'Steel', 6, sm=2))
        elif tp == 'diamond': tool.append(slab([(0, z-.004), (.007, z+.006), (0, z+.016), (-.003, z+.006)], .003, 'Steel', c=.0005))
        elif tp == 'rake': tool.append(pipe([(0, 0, z-.002)] + [((.004 if k % 2 else 0), 0, z+.004*k) for k in range(1, 6)], .0018, 'Steel', 5, sm=0))
        elif tp == 'ball': tool.append(ball(.0048, 'Steel', (0, 0, z+.002), u=8, v=5))
        elif tp == 'half': tool.append(slab([(0, z-.004), (.006, z+.004), (0, z+.008)], .003, 'Steel', c=.0005))
        else: tool.append(pipe([(0, 0, z-.002), (.004, 0, z+.004), (-.002, 0, z+.009), (.003, 0, z+.014)], .0018, 'Steel', 5, sm=2))
        P += turn(tool, (x, -.006, -.03), (0, ang, 0))
    # tie cord trailing off the roll
    P += [pipe([(W/2+.012, -.012, .01), (W/2-.01, -.03, .0), (W/2-.05, -.03, -.03), (W/2-.04, -.025, -.06)], .0025, 'Relic_StonewareDark', 6, sm=3)]
    return P

if main_for(__file__): run('smugglers')
