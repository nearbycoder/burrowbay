"""Relics, set 6 — Glowmoss (Glowmoss Caverns, 370-480 m): luminous cave life and the miners who came looking.
Cool blue-greens, soft mint/lime emission."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

def shroom(x, y, z, h, r, tilt=(0, 0), cap_m='Relic_Glowcap', stem_m='Relic_GlowcapStem', spots=True):
    P = [pipe([(0, 0, 0), (tilt[0]*.4, tilt[1]*.4, h*.5), (tilt[0], tilt[1], h)], r*.28, stem_m, 7, radii=[r*.34, r*.26, r*.24], sm=2),
         lat([(0, h+r*.55), (r*.45, h+r*.5), (r*.85, h+r*.3), (r, h+r*.08), (r*.9, h), (r*.3, h-.002), (0, h-.002)], cap_m, (tilt[0], tilt[1], 0), n=12, angle=60)]
    if spots:
        for i in range(3):
            a = 2*math.pi*i/3+.4; P.append(ball(r*.16, 'Relic_GlowcapStem', (tilt[0]+r*.55*math.cos(a), tilt[1]+r*.55*math.sin(a), h+r*.42), (1, 1, .5), u=6, v=3))
    return turn(P, (x, y, z))

@relic('glowcap_jar', view=(28, 16))
def glowcap_jar():
    """A mason jar (real glass in game) with a little glowing mushroom garden inside and a brass lid with wire bail."""
    prof = [(0, 0), (.055, 0), (.062, .006), (.064, .02), (.064, .14), (.058, .158), (.046, .17), (.046, .185), (0, .185)]
    P = [lat(prof, 'Glass', n=24)]
    P += [lat([(0, .004), (.058, .004), (.059, .03), (.05, .036), (0, .038)], 'Soil', n=20)]
    P[-1] = rough(P[-1], .002, 60, 3)
    P += crust(P[-1], 'Moss_Glow', 6, .01, 4, where=lambda c, n: n.z > .5, flat=.6, u=8, v=4)
    P += shroom(-.012, .005, .03, .08, .026) + shroom(.024, -.012, .03, .05, .019, (.01, -.004)) + shroom(-.026, -.022, .03, .035, .013, (-.006, -.006)) + shroom(.02, .024, .03, .028, .012, (.004, .006), spots=False)
    # lid: screw band, flat cap, wire bail and clamp
    P += [lat([(.044, .176), (.05, .176), (.052, .18), (.052, .196), (.048, .2), (.04, .2), (.04, .19)], 'Relic_BrassAged', n=24), disc(.046, .006, 'Relic_BrassAged', (0, 0, .2), (-90, 0, 0), n=24, c=.002)]
    P += [pipe([(-.064, 0, .15), (-.062, 0, .19), (-.03, 0, .215), (.03, 0, .215), (.062, 0, .19), (.064, 0, .15)], .0022, 'Steel', 6, sm=2)]
    P += [ring_(.066, .003, 'Steel', (0, 0, .15), n=24, k=4)]
    # a paper label tied on with string
    lab = slab(rrect(.05, .03, .004, 2), .002, 'Relic_PaperAged', c=.0005); wrap_z(lab, .066); P += [xform(lab, (0, 0, .09))]
    t = text('GLOW', .011, .0012, 'Ink', bv=.0002); wrap_z(t, .0672); P += [xform(t, (0, 0, .09))]
    return P

@relic('lanternfish', view=(34, 12))
def lanternfish():
    """A chubby deep-cave lanternfish: big eye, toothy grin, glowing lure bobbing over its head and photophore freckles."""
    body = organic([('ell', (0, 0, 0), (.06, .045, .05)), ('cap', (.04, 0, 0), (.1, 0, .004), .036, .012), ('ell', (-.04, 0, -.008), (.035, .04, .04))], 'Relic_FishBlue', res=.0035, tris=1100)
    for v in body.data.vertices:
        if v.co.x < -.05 and v.co.z < .0: v.co.z += .006   # mouth gape
    body.data.update()
    paint(body, 'Relic_FishBelly', lambda c, n: c.z < -.016)
    P = [body]
    # tail and fins
    P += [slab([(0, 0), (.05, .04), (.042, 0), (.05, -.04)], .008, 'Relic_FishBlue', (.098, 0, .004), c=.002)]
    P[-1].data.transform(Matrix.Translation((0, 0, 0)))
    for s in (-1, 1):
        f = slab([(0, 0), (.03, .012), (.034, -.006), (.014, -.016)], .005, 'Relic_FishBlue', c=.0015); P.append(xform(f, (-.005, s*.044, -.012), (0, 0, s*-20)))
    P += [slab([(-.03, 0), (.02, 0), (.035, .03), (-.01, .022)], .006, 'Relic_FishBlue', (.0, 0, .04), c=.002)]
    # eye
    for s in (-1, 1):
        P += [ball(.018, 'Eye_White', (-.045, s*.03, .018), (1, .6, 1), u=12, v=7), ball(.011, 'Eye_Pupil', (-.05, s*.041, .02), (1, .5, 1), u=10, v=6), ball(.003, 'Eye_White', (-.054, s*.046, .026), u=6, v=4)]
    # teeth along the grin
    for i in range(5):
        for s in (-1, 1):
            a = -.6+.3*i; P.append(cyl('tt', .0035, .009, 'Tooth', (-.09+.012*abs(i-2), s*(.012+.006*i), -.012), (180, 0, 0), bv=0, n=5, r2=.0003))
    # lure
    P += [pipe([(-.03, 0, .045), (-.04, 0, .085), (-.075, 0, .1), (-.1, 0, .085)], .0025, 'Relic_FishBlue', 6, radii=[.003, .0025, .002, .0018], sm=3), ball(.012, 'Relic_Glowcap', (-.102, 0, .075), u=12, v=7)]
    # photophores
    for i in range(7): P.append(ball(.0045, 'Moss_Glow', (-.035+.018*i, -.042+.004*abs(i-3), -.022+.001*i), u=6, v=4))
    for i in range(7): P.append(ball(.0045, 'Moss_Glow', (-.035+.018*i, .042-.004*abs(i-3), -.022+.001*i), u=6, v=4))
    return turn(P, rot=(0, 0, 0))

@relic('spore_crown', view=(24, 24))
def spore_crown():
    """A crown grown, not made: a woven band of violet mycelium with glowing mushroom spires for points."""
    P = []
    R0 = .072
    for k in range(3):   # three twisted strands make the band
        pts = [((R0+.007*math.cos(a*3+k*2.1))*math.cos(a), (R0+.007*math.cos(a*3+k*2.1))*math.sin(a), .012+.009*math.sin(a*3+k*2.1)) for a in [2*math.pi*i/28 for i in range(28)]]
        P.append(pipe(pts, .0075, 'Relic_Mycelium', 5, sm=0, closed=True))
    heights = [.062, .034, .048, .034, .062, .034, .048, .034]
    for i, h in enumerate(heights):
        a = 2*math.pi*i/8 - math.pi/2; x, y = R0*math.cos(a), R0*math.sin(a)
        r = .026 if h > .055 else (.021 if h > .04 else .017)
        P += shroom(x, y, .016, h, r, (x*.15, y*.15), cap_m='Relic_SporeGlow', stem_m='Relic_SporeStem', spots=h > .055)
    # front jewel: a big glowing cap and floating spores
    for i in range(7):
        a = 2*math.pi*i/7; P.append(ball(.005, 'Relic_SporeGlow', (.1*math.cos(a), .1*math.sin(a), .1+.03*math.sin(a*2)), u=6, v=4))
    P += crust(P[0], 'Moss_Glow', 12, .006, 3, flat=.6, u=8, v=4)
    return P

@relic('cave_pearl', view=(26, 26))
def cave_pearl():
    """A moon-pale cave pearl in its rimstone cup, ringed by glowmoss, with two baby pearls."""
    cup = lat([(0, 0), (.06, 0), (.085, .015), (.1, .035), (.096, .048), (.088, .05), (.078, .04), (.05, .03), (0, .028)], 'Relic_CaveStone', n=28, angle=60)
    rough(cup, .003, 40, 2)
    P = [cup, lat([(0, .029), (.074, .031), (.078, .036), (0, .036)], 'Relic_CaveWater', n=24)]
    for z in (.012, .025): P.append(ring_(.094 if z > .02 else .08, .003, 'Relic_CaveStoneLight', (0, 0, z), n=28, k=4))
    P += [ball(.048, 'Relic_CavePearl', (0, 0, .075), u=24, v=14), ball(.012, 'Relic_CavePearl', (.05, -.03, .043), u=12, v=7), ball(.009, 'Relic_CavePearl', (-.04, -.042, .04), u=10, v=6)]
    P += crust(cup, 'Moss_Glow', 16, .012, 7, where=lambda c, n: n.z > .3 and c.length > .075, flat=.45, u=9, v=5)
    return P

@relic('miner_helmet', view=(36, 18))
def miner_helmet():
    """An old miner's hard hat: dented yellow dome with a ridge, brass headlamp still glowing, a leather chin strap."""
    dome = lat([(0, .11), (.03, .108), (.06, .1), (.08, .08), (.09, .05), (.092, .02), (.094, .004), (0, .004)], 'Relic_HelmetYellow', n=28, scale=(1, 1.12, 1), angle=60)
    for v in dome.data.vertices:   # a couple of dents
        for c, r, d in ((Vector((.06, .04, .08)), .03, .008), (Vector((-.05, .07, .06)), .025, .006)):
            dd = (v.co - c).length
            if dd < r: v.co -= v.normal*d*(1-dd/r)**2
    dome.data.update()
    P = [dome]
    P += [lat([(.085, 0), (.12, -.004), (.125, .0), (.12, .006), (.09, .012)], 'Relic_HelmetYellow', n=28, scale=(1, 1.12, 1), angle=60)]
    P += [pipe([(0, -.1, .02)] + [(0, .107*math.cos(a)*-1.12/1.12, .02+.088*math.sin(a)) for a in [math.pi*k/8 for k in range(1, 8)]] + [(0, .1, .02)], .007, 'Relic_HelmetYellow', 6, sm=2)]
    P[-1].data.transform(Matrix.Diagonal((1, 1.06, 1.04, 1)))
    # headlamp on a bracket at the front
    P += [cb((.03, .012, .03), 'Relic_BrassAged', (0, -.1, .06), (-12, 0, 0), c=.004),
          lat([(0, -.002), (.024, 0), (.027, .02), (.03, .028), (.022, .03), (0, .03)], 'Relic_BrassAged', (0, -.106, .07), (90, 0, 0), n=16),
          disc(.021, .006, 'Glow_Warm', (0, -.137, .07), (0, 0, 0), n=16, c=.002), ring_(.024, .003, 'Relic_BrassAged', (0, -.137, .07), (90, 0, 0), n=16, k=5)]
    # chin strap
    for s in (-1, 1): P += [pipe([(s*.09, 0, .02), (s*.088, -.01, -.02), (s*.05, -.03, -.05), (0, -.04, -.06)], .005, 'Leather', 5, sm=2)]
    P += [slab(rrect(.016, .014, .003, 2), .004, 'Relic_BrassAged', (0, -.042, -.06), c=.001)]
    return P

if main_for(__file__): run('glowmoss')
