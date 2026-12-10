"""Relics, set 1 — Beachcomber (Sugar Sand, 0-40 m): the stuff every beach eats. Bright, plasticky, lightly sanded."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

@relic('message_bottle')
def message_bottle():
    """Clear sea-glass bottle (BB/Glass in Unity) with the rolled, ribboned note visible inside and a cork."""
    prof = [(0, .004), (.036, 0), (.046, .006), (.048, .02), (.048, .15), (.044, .175), (.030, .20), (.017, .215), (.016, .25), (.020, .255), (.020, .262), (.015, .265), (.012, .26), (0, .26)]
    P = [lat(prof, 'Glass', n=24)]
    # the note: a scroll lying inside, tied with a red ribbon, and a curl of paper
    P += [cyl('sc', .026, .12, 'Relic_PaperAged', (0, .004, .088), bv=.004, n=14), ring_(.0268, .0035, 'Relic_WaxRed', (0, .004, .088), n=14, k=6)]
    P += [slab([(-.0, -.06), (.03, -.06), (.03, .058), (0, .058)], .002, 'Relic_PaperAged', (.0, -.024, .088), (0, 0, -30), c=0)]
    P += [ball(.006, 'Relic_WaxRed', (0, -.024, .088), (1, .6, 1), u=8, v=5)]
    # cork, string and wax seal
    P += [lat([(0, .245), (.0125, .245), (.0135, .29), (.011, .295), (0, .295)], 'Cork', n=12), lat([(.0145, .248), (.021, .25), (.021, .256), (.0145, .258)], 'Relic_WaxRed', n=14)]
    P += [pipe([(-.019, 0, .25), (-.024, -.006, .238), (-.03, -.01, .222)], .0022, 'Rope', 5)]
    # barnacles and a bit of seaweed outside
    for x, z in ((.034, .04), (.042, .12), (-.03, .07)):
        a = math.atan2(.032, x); bb = lat([(0, 0), (.008, 0), (.007, .004), (.004, .006), (0, .005)], 'Relic_Barnacle', n=8)
        P.append(xform(bb, (.047*math.cos(a), .047*math.sin(a), z), (0, 90, math.degrees(a))))
    P += [pipe([(.046, .012, .02), (.05, .0, .07), (.047, .012, .12), (.052, .016, .16)], .004, 'Relic_Seaweed', 6, radii=[.002, .005, .004, .001])]
    return turn(P, (0, 0, -.13), (0, 72, 18))

@relic('duck_admiral')
def duck_admiral():
    body = organic([('ell', (0, .01, .055), (.085, .10, .062)), ('ell', (0, .075, .085), (.05, .05, .05)), ('cap', (0, .08, .08), (0, .11, .13), .03, .012),
                    ('ell', (0, -.035, .14), (.058, .056, .058)), ('ell', (0, -.06, .03), (.07, .05, .03))], 'Relic_DuckYellow', res=.0045, tris=900)
    cap(body, .004)
    P = [body]
    # beak: two flattened lobes
    P += [ball(.032, 'Beak', (0, -.095, .132), (1.05, .9, .42)), ball(.026, 'Beak', (0, -.088, .118), (.95, .8, .30))]
    for s in (-1, 1):
        P += [ball(.012, 'Eye_Pupil', (s*.033, -.078, .16), (1, .6, 1.2), u=12, v=8), ball(.004, 'Eye_White', (s*.035, -.0855, .166), u=6, v=4)]
        # little wing
        P.append(ball(.04, 'Relic_DuckYellow', (s*.078, .02, .065), (.35, 1, .6), (12, 0, 0), u=12, v=8))
    # bicorne worn athwart: a half-disc brim with gold piping and a cockade
    hat = [slab([(x, z) for x, z in [(.11*math.cos(math.radians(a)), .062*math.sin(math.radians(a))) for a in range(0, 181, 12)]] + [(-.08, -.006), (.08, -.006)], .052, 'Relic_HatNavy', c=.012)]
    hat += [pipe([(.11*math.cos(math.radians(a)), y, .062*math.sin(math.radians(a))) for a in range(4, 177, 16)], .0045, 'Relic_GoldTrim', 6) for y in (-.026, .026)]
    hat += [lat([(0, 0), (.02, 0), (.022, .004), (.015, .008), (0, .009)], 'Plastic_White', (0, -.03, .03), (90, 0, 0), n=14),
            lat([(0, 0), (.011, 0), (.012, .004), (0, .006)], 'Plastic_Red', (0, -.036, .03), (90, 0, 0), n=12),
            ball(.008, 'Relic_GoldTrim', (.1, 0, .004)), ball(.008, 'Relic_GoldTrim', (-.1, 0, .004))]
    P += turn(hat, (0, -.03, .188), (-8, 0, 0))
    return P

@relic('lost_flipflop', pose=(52, 0, 0), view=(28, 30))
def lost_flipflop():
    def foot(k):
        pts = []
        for i in range(32):
            t = 2*math.pi*i/32; x = math.cos(t); y = math.sin(t)
            w = .045 + .012*math.sin(t) + (.01 if y > .3 else 0)*y   # wider at the toes
            pts.append((w*x*(1+.25*max(0, y)), .14*y - .01*x*y))
        return [(x*k, z*k) for x, z in pts]
    sole = slab(foot(1), .012, 'Relic_FlipflopSole', c=.004); top = slab(foot(.97), .008, 'Relic_FlipflopPink', c=.003)
    P = turn([sole], rot=(90, 0, 0)) + turn([top], (0, 0, .009), (90, 0, 0))
    # stripes on the sole edge
    paint(P[0], 'Plastic_White', lambda c, n: abs(n.z) < .7 and int((c.y+.2)*40) % 2 == 0)
    # straps: toe post to both sides, with a daisy on the join
    post = (0, .085, .013)
    for s in (-1, 1):
        P.append(pipe([post, (s*.02, .07, .035), (s*.045, .03, .032), (s*.055, -.005, .014)], .007, 'Relic_FlipflopPink', 8, radii=[.006, .008, .008, .006]))
    P += [cyl('tp', .004, .02, 'Relic_FlipflopPink', (0, .085, .02), bv=0, n=8)]
    for i in range(5):
        a = 2*math.pi*i/5; P.append(ball(.0095, 'Plastic_White', (.011*math.cos(a), .083+.011*math.sin(a), .045), (1, 1, .45), u=10, v=6))
    P.append(ball(.007, 'Paint_Lemon', (0, .083, .048), (1, 1, .7), u=10, v=6))
    # a little sand stuck on
    for i in range(5): P.append(ball(.002, 'Sand', (R(-.04, .04), R(-.1, .05), .0135), u=6, v=4))
    return turn(P, rot=(0, 0, -18))

@relic('sand_pail')
def sand_pail():
    prof = [(0, 0), (.07, 0), (.074, .004), (.092, .15), (.1, .152), (.102, .158), (.098, .162), (.088, .158), (.084, .02), (0, .02)]
    P = [lat(prof, 'Relic_PailBlue', n=28)]
    P += [lat([(0, .11), (.085, .11), (.075, .135), (.04, .145), (0, .148)], 'Sand', n=20)]
    P[-1] = rough(P[-1], .004, 40)
    # handle
    P += [pipe([(-.094, 0, .14)] + [(-.1*math.cos(math.radians(a)), -.03*math.sin(math.radians(a)), .14+.09*math.sin(math.radians(a))) for a in range(15, 166, 15)] + [(.094, 0, .14)], .0045, 'Plastic_Red', 8)]
    for s in (-1, 1): P.append(ball(.01, 'Plastic_Red', (s*.094, 0, .14), (.6, 1, 1), u=10, v=6))
    # starfish decal on the side
    st = slab(star(.012, .03, 5), .006, 'Paint_Lemon', c=.002); wrap_z(st, lambda z: .081+.008*(z/.15), (0, 0))
    P += turn([st], (0, 0, .08))
    # tiny red spade stuck in the sand
    sp = [slab([(-.022, 0), (.022, 0), (.024, .04), (0, .055), (-.024, .04)], .006, 'Paint_Lemon', c=.002), cyl('h', .006, .12, 'Paint_Lemon', (0, 0, .1), bv=.002, n=8), ball(.012, 'Paint_Lemon', (0, 0, .165), (1.4, .8, .8), u=10, v=6)]
    P += turn(sp, (.02, .03, .1), (-20, 25, 0))
    return P

@relic('retro_shades', pose=(0, 0, 0), view=(28, 18))
def retro_shades():
    P = []
    def lens_outline(s):
        # chunky star-ish 70s shape: a rounded square that leans outward at the top
        pts = []
        for i in range(28):
            t = 2*math.pi*i/28; x, z = math.cos(t), math.sin(t)
            k = 1/((abs(x)**3+abs(z)**3)**(1/3)); r = .042*k*.92
            pts.append((s*(.058+r*x + .008*z*s*x), .0 + r*z*.86 + (.006 if z > 0 and x*s > 0 else 0)))
        return pts
    for s in (-1, 1):
        L = lens_outline(s)
        P.append(slab(L, .006, 'Relic_Lens', c=.002))
        P.append(pipe([(x, 0, z) for x, z in L], .0085, 'Relic_ShadesFrame', 8, sm=0, closed=True))
        # glint on lens
        for k, (w, dx) in enumerate(((.007, 0), (.0035, .013))):
            x0 = s*.058-.022+dx; P.append(slab([(x0, .008), (x0+w, .008), (x0+w+.012, .026), (x0+.012, .026)], .0015, 'Relic_LensGlint', (0, -.0035, 0), c=0))
        # arms going back, hooked at the end
        P.append(pipe([(s*.1, .002, .012), (s*.106, .03, .014), (s*.108, .11, .012), (s*.104, .14, -.012)], .0055, 'Relic_ShadesFrame', 8))
        P.append(ball(.007, 'Paint_Lemon', (s*.1, -.004, .022), u=10, v=6))
    P.append(pipe([(-.022, 0, .012), (0, -.002, .018), (.022, 0, .012)], .0065, 'Relic_ShadesFrame', 8))
    return P

if main_for(__file__): run('beachcomber')
