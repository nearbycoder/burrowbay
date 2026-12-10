"""Crystal Hollow set pieces (stratum 8): crystal clusters and a walk-in geode half-shell.
Crystals use Crystal_Violet / Crystal_Blue (faintly emissive) with a few Deep_Glow_Crystal hearts."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from deep_kit import *

def cluster(rng, specs, rock, glow_every=4):
    """specs: list of (height, radius, direction, offset). Crystals grow out of a buried root just below the origin."""
    P = []
    for k, (h, r, d, off) in enumerate(specs):
        m = 'Deep_Glow_Crystal' if (glow_every and k % glow_every == glow_every - 1) else rng.choice(('Crystal_Violet', 'Crystal_Violet', 'Crystal_Blue'))
        P.append(crystal('x', r, h, m, tip=rng.uniform(.22, .34), loc=off, dirv=d, spin=rng.uniform(0, 1)))
    if rock: P.append(rock)
    return P

def fan(rng, n, hmax, rmax, spread, center=(0, 0, -.25), shrink=.8):
    out = []
    for k in range(n):
        t = k/max(1, n - 1); a = rng.uniform(0, 6.3); tilt = spread*(t**.7) + rng.uniform(-.08, .08)
        d = (math.sin(tilt)*math.cos(a), math.sin(tilt)*math.sin(a), math.cos(tilt))
        h = hmax*(1 - shrink*t)*rng.uniform(.85, 1.1); r = rmax*(1 - .6*t)*rng.uniform(.85, 1.1)
        off = (center[0] + d[0]*r*.8 + rng.uniform(-.1, .1)*rmax, center[1] + d[1]*r*.8 + rng.uniform(-.1, .1)*rmax, center[2])
        out.append((h, r, d, off))
    return out

if want('crystal_cluster_a'):
    reset(); rng = random.Random(1)
    P = cluster(rng, fan(rng, 15, 4.2, .5, 1.15), rock_blob('base', (2.8, 2.5, 1.0), 'Deep_CrystalRock', 2, 2, 12, nz=.2, cut=-.2, loc=(0, 0, -.1)))
    for k in range(10):   # loose shards around the foot
        a = rng.uniform(0, 6.3); d = rng.uniform(1.3, 2.0)
        P.append(crystal('s', rng.uniform(.05, .1), rng.uniform(.2, .45), rng.choice(('Crystal_Violet', 'Crystal_Blue')), loc=(d*math.cos(a), d*math.sin(a), -.05),
                         dirv=(math.cos(a)*.7, math.sin(a)*.7, 1), spin=a))
    o = join(P, 'crystal_cluster_a'); to_base([o], z0=0); finish('crystal_cluster_a', [o], ao=(.7, 24), ground=0)

if want('crystal_cluster_b'):
    reset(); rng = random.Random(2)
    P = cluster(rng, fan(rng, 10, 2.1, .28, 1.25), rock_blob('base', (1.5, 1.4, .55), 'Deep_CrystalRock', 4, 2, 12, nz=.2, cut=-.2, loc=(0, 0, -.06)), 5)
    for p in P[:-1]:
        if p.material_slots[0].material.name == 'Crystal_Violet' and rng.random() < .6: p.material_slots[0].material = mat('Crystal_Blue')
    o = join(P, 'crystal_cluster_b'); to_base([o], z0=0); finish('crystal_cluster_b', [o], ao=(.5, 24), ground=0)

if want('crystal_cluster_c'):
    reset(); rng = random.Random(3)
    specs = fan(rng, 8, 1.0, .14, 1.35, center=(0, 0, .1), shrink=.6)
    rock = rock_blob('base', (1.0, .8, .5), 'Deep_CrystalRock', 6, 2, 12, nz=.2, cut=-.4, loc=(0, 0, .08))
    o = join(cluster(rng, specs, rock, 4), 'crystal_cluster_c'); to_base([o], z0=0); finish('crystal_cluster_c', [o], ao=(.3, 24), ground=0)

if want('geode_shell'):
    reset(); rng = random.Random(4); Ro, Ri = 3.1, 2.55
    a0, a1 = math.radians(-40), math.radians(220)      # open wedge faces -Y (front, -90 deg)
    NA, NE = 40, 14
    def ro(a, e): return Ro*(1 + .07*fbm3((math.cos(a)*1.4*math.cos(e), math.sin(a)*1.4*math.cos(e), e*1.4), 3, 1))
    def ri(a, e): return Ri*(1 + .03*fbm3((math.cos(a)*2*math.cos(e), math.sin(a)*2*math.cos(e), e*2), 2, 2))
    def P3(a, e, r): return Vector((r*math.cos(a)*math.cos(e), r*math.sin(a)*math.cos(e), r*math.sin(e)*.92)) if e < 1.5707 else Vector((0, 0, r*.92))
    A = [a0 + (a1 - a0)*i/NA for i in range(NA + 1)]; E = [math.radians(90)*j/NE for j in range(NE + 1)]
    def surf(rf, m, flip):
        V = [P3(a, e, rf(a, e)) for e in E for a in A]; F = []
        for j in range(NE):
            for i in range(NA):
                q = (j*(NA + 1) + i, j*(NA + 1) + i + 1, (j + 1)*(NA + 1) + i + 1, (j + 1)*(NA + 1) + i)
                F.append(q[::-1] if flip else q)
        o = raw(V, F, m, 'surf', 60); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(o.data); bm.free()
        return smooth(o, 60)
    outer = surf(ro, 'Deep_CrystalRock', False); inner = surf(ri, 'Deep_Agate_C', True)
    face_mats(outer, ['Deep_CrystalRock', 'Deep_CrystalRockLight'], lambda c, n: 1 if fbm3(c*.6, 2, 5) > .2 else 0)
    # cut faces along both open edges: agate banding from rind to crystal lining
    bands = [(0, .12, 'Deep_CrystalRockLight'), (.12, .32, 'Deep_Agate_A'), (.32, .55, 'Deep_Agate_B'), (.55, .8, 'Deep_Agate_A'), (.8, 1.0, 'Deep_Agate_C')]
    P = [outer, inner]
    for a, sgn in ((a0, 1), (a1, -1)):
        for t0, t1, m in bands:
            V = []; F = []
            for j, e in enumerate(E):
                r_o, r_i = ro(a, e), ri(a, e); V += [P3(a, e, r_o + (r_i - r_o)*t0), P3(a, e, r_o + (r_i - r_o)*t1)]
            for j in range(NE): F.append((2*j, 2*j + 2, 2*j + 3, 2*j + 1) if sgn > 0 else (2*j, 2*j + 1, 2*j + 3, 2*j + 2))
            P.append(raw(V, F, m, 'band', 20))
    # bottom ring (where the shell meets the floor) so it reads solid from inside
    V = []; F = []
    for i, a in enumerate(A): V += [P3(a, 0, ro(a, 0)), P3(a, 0, ri(a, 0))]
    for i in range(NA): F.append((2*i, 2*i + 1, 2*i + 3, 2*i + 2))
    P.append(raw(V, F, 'Deep_CrystalRock', 'foot', 20))
    # crystal lining pointing at the centre
    for k in range(320):
        a = rng.uniform(a0 + .06, a1 - .06); e = math.asin(rng.uniform(0, .97))*.95; p = P3(a, e, ri(a, e)*1.02)
        d = (Vector((0, 0, 1.0)) - p).normalized()*.6 + (-p.normalized())*.4 + Vector((rng.gauss(0, .15), rng.gauss(0, .15), rng.gauss(0, .15)))
        h = rng.uniform(.22, .7)*(1.2 - e/1.6); r = h*rng.uniform(.16, .24)
        m = 'Deep_Glow_Crystal' if rng.random() < .08 else rng.choice(('Crystal_Violet', 'Crystal_Violet', 'Crystal_Blue'))
        P.append(crystal('c', r, h, m, tip=.3, loc=tuple(p), dirv=tuple(d), spin=rng.uniform(0, 1)))
    # big crystals on the floor of the geode + rubble at the mouth
    for k in range(7):
        a = rng.uniform(a0 + .2, a1 - .2); d = rng.uniform(1.4, 2.2); base = (d*math.cos(a), d*math.sin(a), 0)
        P.append(crystal('f', rng.uniform(.12, .22), rng.uniform(.6, 1.3), rng.choice(('Crystal_Violet', 'Crystal_Blue')), tip=.3, loc=base,
                         dirv=(-math.cos(a)*.5, -math.sin(a)*.5, 1), spin=a))
    for k in range(6):
        a = math.radians(rng.uniform(-130, -50)); d = rng.uniform(2.6, 3.6)
        P.append(rock_hull('rub', (rng.uniform(.4, .9), rng.uniform(.4, .8), rng.uniform(.3, .5)), 'Deep_CrystalRock', 30 + k, loc=(d*math.cos(a), d*math.sin(a), .1)))
    o = join(P, 'geode_shell'); to_base([o], z0=0); finish('geode_shell', [o], ao=(1.0, 20), ground=0, cam_dir=(.6, -2.4, .9))
