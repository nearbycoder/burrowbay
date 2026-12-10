"""Stack contact sheets (half size) into one image for quick review: blender -b -P relic_sheets.py -- out.png set1 set2 ..."""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index('--')+1:]; out, sets = a[0], a[1:]
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'previews', 'Relics')
def L(p):
    i = bpy.data.images.load(p); w, h = i.size; x = np.empty(w*h*4, np.float32); i.pixels.foreach_get(x); return x.reshape(h, w, 4)
S = [L(os.path.join(D, f'_{s}.png')) for s in sets][::-1]; s = np.concatenate(S, 0); h, w = s.shape[:2]; s = s.reshape(h//2, 2, w//2, 2, 4).mean((1, 3))
img = bpy.data.images.new('o', w//2, h//2); img.pixels.foreach_set(s.ravel()); img.filepath_raw = out; img.file_format = 'PNG'; img.save()
