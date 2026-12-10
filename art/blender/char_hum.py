"""Grandmother Burrow's dialogue portrait (hum_neutral.png): a huge, glowing, pearly eye half-open in dark pink living
rock, with faint glowing veins running out from the socket. Portrait only (no model is exported).
blender -b --factory-startup -P char_hum.py      (VIEW=port: quick 512 test)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_kit import *

PALETTE.update({'Char_Rock': ('#8E3A5E', .0, .30, 0), 'Char_RockDark': ('#3E1028', .0, .30, 0), 'Char_HumPearl': ('#F6E9F1', .0, .62, .12), 'Char_HumPupil': ('#2B0B24', .0, .92, 0), 'Char_HumSpark': ('#FFFFFF', .0, .7, 8),
                'Char_HumLimbus': ('#8E3A6A', .0, .80, .4)})
C = A3((0, -.15, .02)); R = .205

def bumps(p, a=.010):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    return a*(np.sin(13*x+1.3)*np.sin(11*y+.4)*np.sin(12*z+.7)+.6*np.sin(29*x+2*z+.3)*np.sin(25*y-.9)*np.sin(27*z+1.1)+.15*np.sin(41*x+.5)*np.sin(37*z+2.1)*np.sin(33*y))

def rock():
    lumps = [((0, .05, .00), (.48, .34, .44)), ((.30, -.02, .22), (.20, .18, .18)), ((-.32, .00, .18), (.22, .18, .20)), ((.26, -.04, -.26), (.22, .18, .17)),
             ((-.28, -.02, -.24), (.20, .18, .18)), ((0, -.10, .30), (.26, .16, .12)), ((0, -.10, -.27), (.24, .15, .11)), ((.42, .06, -.02), (.16, .20, .22)), ((-.42, .06, .02), (.15, .20, .21))]
    f = U(.08, *[ell(c, r) for c, r in lumps])
    shell = lambda p: np.abs(nrm(p-C)-(R+.034))-.036
    lid_up = both(shell, lambda p: -(p[:, 2]-C[2]-.040+.075*((p[:, 0]-C[0])/R)**2), .03)
    lid_lo = both(shell, lambda p: p[:, 2]-C[2]+.120-.06*((p[:, 0]-C[0])/R)**2, .03)
    front = lambda p: p[:, 1]-C[1]-.10
    lids = both(U(.0, lid_up, lid_lo), front, .02)
    f = cut(f, ell(tuple(C), (R+.014, R+.014, R+.014)), .03)        # the socket
    f = U(.035, f, lids)
    cracks = U(0, *[chain(pts, [.010, .007, .004], 5) for pts in (
        [(.22, -.30, .18), (.33, -.26, .30), (.44, -.18, .34)], [(-.24, -.30, .12), (-.38, -.24, .22), (-.48, -.12, .20)],
        [(.20, -.30, -.18), (.30, -.25, -.32), (.40, -.16, -.38)], [(-.18, -.31, -.20), (-.30, -.24, -.34), (-.36, -.14, -.44)], [(.05, -.26, .30), (.02, -.22, .40), (-.06, -.16, .46)])])
    f = cut(f, cracks, .012)
    return lambda p: f(p)+bumps(p)

def veins():
    """Glowing veins lying on the rock surface, radiating from the socket."""
    rk = rock(); P = []; rng = np.random.default_rng(7)
    for i in range(9):
        a = i/9*2*math.pi+rng.uniform(-.2, .2); pts = []
        for t in np.linspace(0, 1, 9):
            r = R+.075+t*.20; w = .06*math.sin(t*5+i)
            q = C+A3((math.cos(a+w)*r*1.15, 0, math.sin(a+w)*r*.95)); q[1] = -.6; pts.append(q)
        hit_pts = [tuple(v) for v in hit(rk, pts, (0, 1, 0), .002)]
        P.append(tube('vein', hit_pts, .006, 'Char_HumGlow', 6, radii=[.007*(1-.8*k/8) for k in range(9)], smooth_pts=2))
    return P

def eye():
    M = frame(Vector(C), (0, -1, 0)) @ Matrix.Rotation(math.radians(-8), 4, 'X') @ Matrix.Rotation(math.radians(10), 4, 'Y')
    sph = lambda a0, a1, k=1.0, n=10: [(R*k*math.sin(math.radians(t)), R*k*math.cos(math.radians(t))) for t in np.linspace(a0, a1, n)]
    P = [put(lathe('sclera', [(0, R)] + sph(2, 178, 1.0, 40)[1:] + [(0, -R)], 'Char_HumPearl', n=64, angle=80), M)]
    P.append(put(lathe('limbus', sph(44, 37, 1.004, 4), 'Char_HumLimbus', n=64, angle=80), M))
    P.append(put(lathe('iris', sph(37, 14, 1.006, 12), 'Char_HumIris', n=64, angle=80), M))
    P.append(put(lathe('glow', sph(14, 0, 1.007, 6), 'Char_HumGlow', n=64, angle=80), M))
    pu = lathe('pupil', sph(0, 17, 1.009, 7)[::-1], 'Char_HumPupil', n=48, angle=80); pu.data.transform(Matrix.Diagonal((.40, 1.35, 1, 1))); P.append(put(pu, M))
    for (x, z, r) in ((-.040, .045, .016), (.030, -.030, .007)):
        q = Vector((x, z, math.sqrt(max(R*R-x*x-z*z, 0))*1.012)); P.append(put(lathe('spark', [(0, .0012), (r, 0)], 'Char_HumSpark', n=20), M @ Matrix.Translation(q) @ q.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()))
    return P

def pearls(rk):
    pts = [C+A3((math.cos(a)*(R+.085)*1.1, -.5, math.sin(a)*(R+.07))) for a in (.5, 1.2, 2.3, 2.9, 3.6, 4.4, 5.3, 6.0)]
    return [lathe('pearl', [(r*math.sin(t), r*math.cos(t)) for t in np.linspace(0, math.pi, 12)], 'Char_HumPearl', loc=tuple(q), n=24, angle=80)
            for q, r in zip(hit(rk, pts, (0, 1, 0), .004), (.016, .011, .020, .012, .015, .010, .018, .013))]

if __name__ == '__main__':
    V = os.environ.get('VIEW', ''); reset()
    rk = rock(); dark = lambda p: -rk(p+A3((0, -.012, 0)))-.006+0*p[:, 0]       # recesses (cracks, socket) go dark
    o = sculpt('rock', rk, (-.68, -.48, -.62), (.68, .48, .62), .0055, 'Char_Rock', 60000,
               paint=[(lambda p: np.maximum(R+.022-nrm(p-C)-.0*p[:, 0], -1) if True else 0, 'Char_RockDark')])
    parts = [o]+veins()+eye()+pearls(rk)
    bake_ao(parts, .16, 20)
    l = bpy.data.lights.new('glow', 'POINT'); l.energy = 18; l.color = (1, .55, .8); l.shadow_soft_size = .1; lo = bpy.data.objects.new('glow', l); bpy.context.scene.collection.objects.link(lo); lo.location = tuple(C+A3((0, -.28, .0)))
    tweak_materials(); look = tuple(C+A3((0, 0, -.01))); cam = orbit(look, 2.75, -16, 6)
    studio(os.path.join(UI, 'hum_neutral.png'), cam, look, 85, (512, 512) if V else (1024, 1024), 32 if V else 128, key=.8, bg=('#2A0F24', '#5A2448'))
