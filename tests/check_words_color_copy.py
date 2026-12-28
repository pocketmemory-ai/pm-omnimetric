"""1) A part whose points are shared with other parts keeps its point colors with every trimesh version (copy() lost them before 5.2.6: a false 'color differs').
2) The line on what the check can miss starts with 'A pass' only for a pass."""
import os, sys, tempfile
import numpy as np, trimesh
from trimesh.visual.texture import TextureVisuals
from omnimetric import load, scope
bad = 0
D = tempfile.mkdtemp(prefix='colcopy_')
b = trimesh.creation.icosphere(subdivisions=3); V = np.vstack([b.vertices, b.vertices + [5, 0, 0], b.vertices + [10, 0, 0]])
C = np.repeat([[200, 40, 40, 255], [40, 200, 40, 255], [40, 40, 200, 255]], len(b.vertices), axis=0).astype(np.uint8)
m = trimesh.Trimesh(V, b.faces + len(b.vertices), process=False)
m.visual = TextureVisuals(uv=np.zeros((len(V), 2)), material=trimesh.visual.material.PBRMaterial(baseColorFactor=[255, 255, 255, 255]))
m.visual.vertex_attributes['color'] = C
p = os.path.join(D, 'shared.glb'); trimesh.Scene(m).export(p)
old = TextureVisuals.copy
def lossy(self, *a, **k):
    c = old(self, *a, **k); c.vertex_attributes.data.pop('color', None); return c
for name, fn in (('as installed', old), ('copy() that loses colors', lossy)):
    TextureVisuals.copy = fn
    try: r = load.load(p)
    finally: TextureVisuals.copy = old
    c = r.VC[r.F].reshape(-1, 3).mean(0); ok = r.has_color and np.abs(c - np.array([40, 200, 40]) / 255).max() < .01; bad += not ok
    print('ok ' if ok else 'BAD', name, c.round(3))
for v, first in (('합격', 'A pass'), ('검토', 'This check'), ('불합격', 'This check')):
    t = scope.text(dict(verdict=v, scope=dict(can_miss=['flipped']))); ok = t.startswith(first); bad += not ok
    print('ok ' if ok else 'BAD', v, t)
sys.exit(1 if bad else 0)
