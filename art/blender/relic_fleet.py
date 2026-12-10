"""Relics, set 7 — Sunken Fleet (480-600 m): pieces of wrecked galleons, waterlogged, barnacled, still proud."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

@relic('captain_hat', view=(30, 26))
def captain_hat():
    """A burgundy tricorne: brim cocked up into three points, gold braid, a cockade and a sweeping white plume."""
    Rc, L0, z0 = .062, .085, .012
    crown = lat([(0, .068), (.03, .066), (.05, .06), (.06, .045), (.064, .02), (.064, 0), (0, 0)], 'Relic_Tricorne', n=36, scale=(1, 1.08, 1), angle=60)
    prof = [(k/6, 0) for k in range(7)] + [(1, .006), (1.02, .003)] + [(k/6, .007) for k in range(6, -1, -1)]
    bm = bmesh.new(); N = 48; rings = []
    for i in range(N):
        a = 2*math.pi*i/N; c = max(0, math.cos(3*(a+math.pi/2)))**3   # corners at front and back-left/back-right
        L = L0*(.6+.45*c); phi = math.radians(84 - 60*c)
        ring = []
        for d, zt in prof:
            dd = d*L; r = Rc + dd*math.cos(phi) - zt*math.sin(phi); z = z0 + dd*math.sin(phi) + zt*math.cos(phi)
            ring.append(bm.verts.new((r*math.cos(a), r*math.sin(a)*1.08, z)))
        rings.append(ring)
    K = len(prof)
    for i in range(N):
        A, B = rings[i], rings[(i+1) % N]
        for j in range(K-1): bm.faces.new((A[j], B[j], B[j+1], A[j+1]))
        bm.faces.new((A[K-1], B[K-1], B[0], A[0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('br'); bm.to_mesh(me); bm.free()
    brim = smooth(link(me, 'br', 'Relic_Tricorne'), 70)
    # gold braid along the brim edge
    edge = []
    for i in range(N):
        a = 2*math.pi*i/N; c = max(0, math.cos(3*(a+math.pi/2)))**3; L = L0*(.6+.45*c)*1.01; phi = math.radians(84-60*c)
        r = Rc + L*math.cos(phi); z = z0 + L*math.sin(phi); edge.append((r*math.cos(a), r*math.sin(a)*1.08, z))
    P = [crown, brim, pipe(edge, .0042, 'Relic_GoldTrim', 6, sm=0, closed=True)]
    # cockade on the left side, plume sweeping back
    a = math.radians(200); cx, cy = (Rc+.03)*math.cos(a), (Rc+.03)*math.sin(a)*1.08
    P += [xform(lat([(0, 0), (.022, 0), (.024, .004), (.016, .008), (0, .009)], 'Cloth_Navy', n=16), (cx, cy, .06), (0, -70, 20)),
          xform(lat([(0, 0), (.011, 0), (.012, .004), (0, .006)], 'Relic_GoldTrim', n=12), (cx-.006, cy, .062), (0, -70, 20))]
    plume = [(cx, cy+.01, .06), (cx-.02, cy+.05, .1), (cx+.01, cy+.1, .12), (cx+.05, cy+.13, .1)]
    P.append(pipe(plume, .012, 'Feather_White', 10, radii=[.004, .016, .014, .003], sm=3))
    P[-1].data.transform(Matrix.Translation((0, 0, 0)))
    for k in range(5):
        t = .2+.15*k; p = Vector(plume[1]).lerp(Vector(plume[2]), t)
        P.append(ball(.01, 'Feather_White', p + Vector((.008, -.004, .006)), (1.4, .5, .6), (0, 20, 30), u=8, v=5))
    P += crust(crown, 'Relic_Barnacle', 5, .006, 3, where=lambda c, n: n.z > .4, flat=.6)
    return P

@relic('wheel_spoke', view=(18, 18))
def wheel_spoke():
    """A broken quarter of a ship's wheel: brass-capped hub, three turned spokes, a curved rim fragment, snapped ends."""
    P = [cyl('hub', .04, .045, 'Hull_Wood', (0, 0, 0), (90, 0, 0), bv=.006, n=20), cyl('cap', .028, .012, 'Relic_BrassAged', (0, -.026, 0), (90, 0, 0), bv=.003, n=18),
         ball(.012, 'Relic_GoldTrim', (0, -.032, 0), (1, .5, 1), u=10, v=6), ring_(.041, .004, 'Relic_BrassAged', (0, 0, 0), (90, 0, 0), n=20, k=5)]
    RIM = .19
    for i, a in enumerate((50, 90, 130)):
        prof = [(.012, 0), (.015, .01), (.013, .03), (.016, .045), (.012, .06), (.012, RIM-.02), (.013, RIM+.01), (.017, RIM+.03), (.02, RIM+.05), (.015, RIM+.075), (.009, RIM+.085), (0, RIM+.088)]
        sp = lat([(0, 0)] + prof, 'Wood' if i % 2 else 'Wood_Oak', n=10, angle=55)
        P.append(xform(sp, (0, 0, 0), (0, 90-a, 0)))
    # the rim arc with a snapped end
    arc = [(RIM*math.cos(math.radians(a)), 0, RIM*math.sin(math.radians(a))) for a in range(35, 150, 8)]
    P.append(pipe(arc, .018, 'Hull_Wood', 8, sm=2))
    P += [cb((.03, .04, .012), 'Relic_BrassAged', (RIM*math.cos(math.radians(a)), 0, RIM*math.sin(math.radians(a))), (0, 90-a, 0), c=.003) for a in (70, 110)]
    # a short broken stub of a fourth spoke and splinters
    P.append(xform(lat([(0, 0), (.012, 0), (.014, .03), (.013, .06), (.008, .07), (.011, .075), (0, .078)], 'Wood', n=10), (0, 0, 0), (0, 180, 0)))
    for k in range(3): P.append(xform(cyl('spl', .004, .03, 'Wood', bv=0, n=5, r2=.0005), (RIM*math.cos(math.radians(150))+.004*k, 0, RIM*math.sin(math.radians(150))+.012), (0, -60+20*k, 0)))
    P += crust(P[-5], 'Relic_Barnacle', 5, .007, 2, flat=.6) + crust(P[0], 'Relic_Seaweed', 3, .008, 5, flat=.4)
    return P

@relic('golden_cutlass', view=(22, 16))
def golden_cutlass():
    """A gilded cutlass: broad curved blade, shell guard and knuckle-bow, sharkskin grip and a ruby pommel."""
    out = []
    for i in range(13):
        t = i/12; x = .02 + .3*t; c = .05*t*t   # curve of the back edge
        out.append((x, .012 + c))
    for i in range(12, -1, -1):
        t = i/12; x = .02 + .3*t; c = .05*t*t; w = .042*(1-t**3) + .006
        out.append((x+(.03*t**6), .012 + c - w))
    blade = slab(out, .008, 'Relic_GildBlade', c=.003, poke=2)
    P = [blade, pipe([(.03, -.0043, .003), (.2, -.0035, .015), (.29, -.003, .045)], .0018, 'Relic_GoldTrim', 4, sm=2)]
    # shell guard, knuckle bow, grip, pommel
    P += [xform(lat([(0, 0), (.03, .0), (.038, .008), (.034, .012), (0, .01)], 'Relic_GoldTrim', n=14, scale=(1, .6, 1)), (.012, 0, -.004), (0, 90, 0))]
    P += [pipe([(.012, 0, -.03), (-.02, -.004, -.05), (-.07, 0, -.045), (-.105, 0, -.01)], .005, 'Relic_GoldTrim', 7, sm=3)]
    P += [cyl('gr', .011, .085, 'Relic_LedgerRed', (-.045, 0, -.003), (0, 90, 0), bv=.003, n=10)]
    for k in range(6): P.append(xform(ring_(.0115, .0018, 'Relic_GoldTrim', n=10, k=3), (-.08+.014*k, 0, -.003), (0, 90, 0)))
    P += [ball(.016, 'Relic_GoldTrim', (-.1, 0, -.004), u=12, v=7), gem(.009, .005, .004, 'Relic_Ruby', (-.1, -.014, -.004), (90, 0, 0), n=8)]
    return turn(P, rot=(0, -28, 0))

@relic('figurehead', view=(34, 10))
def figurehead():
    """A carved, painted figurehead bust broken from a bow: serene face, carved waves of copper hair, a teal shell-clasped robe."""
    head = organic([('ell', (0, 0, .15), (.042, .046, .052)), ('cap', (0, .0, .1), (0, .01, .125), .022, .02),
                    ('ell', (0, .01, .06), (.085, .05, .04)), ('ell', (0, .02, .03), (.075, .045, .035))], 'Relic_FigureSkin', res=.003, tris=900)
    paint(head, 'Relic_FigurePaint', lambda c, n: c.z < .075)
    P = [head]
    # hair: carved locks flowing back and down past the shoulders
    rnd = random.Random(5)
    for i in range(9):
        th = math.radians(-15 + 210*i/8); cx, cy = math.cos(th), math.sin(th)
        st = Vector((.04*cx, .03*cy+.01, .19)); out = Vector((cx, max(cy, 0)*.8+.2, 0)).normalized()
        P.append(pipe([st, st + out*.02 + Vector((0, 0, -.03)), st + out*.035 + Vector((0, .01, -.09)), st + out*.03 + Vector((.008*math.sin(i*2), .02, -.14))], .013, 'Relic_FigureHair', 7, radii=[.012, .016, .013, .006], sm=2))
    P += [ball(.046, 'Relic_FigureHair', (0, .006, .172), (1.02, 1.02, .92), u=14, v=8), pipe([(-.042, -.012, .168), (-.03, -.038, .188), (0, -.046, .194), (.03, -.038, .188), (.042, -.012, .168)], .011, 'Relic_FigureHair', 7, radii=[.008, .012, .013, .012, .008], sm=2)]
    # face: closed, smiling eyes, little nose, mouth, cheeks
    for s in (-1, 1):
        P += [pipe([(s*.024, -.04, .158), (s*.016, -.044, .153), (s*.008, -.042, .157)], .0016, 'Wood_Walnut', 4, sm=2), ball(.007, 'Relic_FigureCheek', (s*.026, -.035, .136), (1, .4, .7), u=8, v=4)]
    P += [ball(.0045, 'Relic_FigureSkin', (0, -.046, .143), (1, 1, 1.2), u=8, v=5), pipe([(-.008, -.042, .125), (0, -.044, .122), (.008, -.042, .125)], .0018, 'Relic_WaxRed', 4, sm=2)]
    # shell clasp and robe trim
    sh = lat([(0, 0), (.016, 0), (.015, .004), (.008, .008), (0, .009)], 'Relic_GoldTrim', n=10); paint(sh, 'Relic_BrassAged', lambda c, n: int((math.atan2(c.y, c.x)+math.pi)/(2*math.pi)*10) % 2 == 0)
    P += [xform(sh, (0, -.05, .07), (90, 0, 0))]
    P += [pipe([(-.075, -.03, .085), (-.03, -.05, .078), (.03, -.05, .078), (.075, -.03, .085)], .004, 'Relic_GoldTrim', 5, sm=2)]
    # carved scroll base it broke off from
    P += [xform(cb((.18, .09, .03), 'Relic_Driftwood', c=.01), (0, .02, .0))]
    for s in (-1, 1): P.append(ring_(.022, .01, 'Relic_Driftwood', (s*.09, .02, .01), (0, 90, 0), n=14, k=6))
    P += crust(P[-3], 'Relic_Barnacle', 6, .007, 4, flat=.6)
    return P

@relic('marigold_bell', view=(24, 14))
def marigold_bell():
    """The ship's bell of the Marigold: bronze, name cast round the waist, crown yoke, clapper and a knotted bell rope."""
    prof = [(0, .2), (.03, .2), (.048, .19), (.056, .17), (.058, .12), (.064, .07), (.078, .035), (.088, .015), (.092, .004), (.088, 0), (.078, .006), (.06, .03), (.05, .07), (.046, .12), (.04, .17), (0, .18)]
    P = [lat(prof, 'Bronze', n=24, angle=50)]
    for z, r in ((.165, .0575), (.105, .061), (.022, .09)): P.append(ring_(r, .003, 'Relic_GoldTrim', (0, 0, z), n=24, k=3))
    # MARIGOLD round the waist (the bell flares; text follows a fixed radius band)
    t = text('MARIGOLD', .024, .0025, 'Relic_GoldTrim', bv=0, sp=1.08); wrap_z(t, .0602)
    P.append(xform(t, (0, 0, .135)))
    t2 = text('1712', .012, .002, 'Relic_GoldTrim', bv=.0003); wrap_z(t2, .069); P.append(xform(t2, (0, 0, .062)))
    # crown / yoke
    P += [cb((.05, .022, .014), 'Bronze', (0, 0, .206), c=.005), ring_(.018, .006, 'Bronze', (0, 0, .228), (90, 0, 0), n=16, k=6)]
    # clapper hanging below, bell rope with a turk's-head knot
    P += [cyl('cl', .004, .05, 'Iron_Cast', (0, 0, .01), bv=0, n=6), ball(.014, 'Iron_Cast', (0, 0, -.02), u=10, v=6)]
    P += [pipe([(0, 0, -.03), (.004, -.004, -.07), (-.004, -.002, -.1)], .005, 'Rope', 7, sm=2), ball(.012, 'Rope', (-.004, -.002, -.105), (1, 1, 1.2), u=10, v=6)]
    for k in range(3): P.append(pipe([(-.004+.004*k, -.002, -.115), (-.008+.008*k, -.004, -.14)], .003, 'Rope', 5, sm=0))
    P += crust(P[0], 'Relic_Verdigris', 6, .008, 6, flat=.35)
    return P

if main_for(__file__): run('fleet')
