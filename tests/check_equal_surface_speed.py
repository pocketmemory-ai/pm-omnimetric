"""Two equal surfaces: only rounding noise is left, so few points may be measured again (a copy of the original once took ten times longer)."""
import numpy as np, trimesh
from omnimetric import geom

m = trimesh.creation.icosphere(subdivisions=5, radius=0.7)
V, F = np.asarray(m.vertices, float), np.asarray(m.faces)
S = geom.Surf(V, F); n = [0]; exact = S.exact
def count(P, idx, *a, **k): n[0] += len(idx); return exact(P, idx, *a, **k)
S.exact = count
P = geom.sample(V, F, 100_000)[0]
d = S.closest(P)[0]
print('points measured again:', n[0], 'of', len(P), '| largest distance', float(d.max()))
assert d.max() < 1e-6 and n[0] < 0.2 * len(P)
print('ok')
