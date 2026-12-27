"""Edge counts must stay exact on meshes with more than 65,536 points (a closed surface has no open edges)."""
import sys
import numpy as np, trimesh
from omnimetric import geom

m = trimesh.creation.icosphere(subdivisions=7); p = np.random.default_rng(0).permutation(len(m.vertices)); bad = 0
V = np.empty_like(m.vertices); V[p] = m.vertices
for label, F, edges, opened in (('closed', p[m.faces], 491520, 0), ('one face removed', p[m.faces[1:]], 491520, 3)):
    n, o, _, _ = geom.edges_info(F.astype(np.int32), V); ok = (n, len(o)) == (edges, opened); bad += not ok
    print('ok  ' if ok else 'FAIL', f'{label}: {n} edges, {len(o)} open (want {edges}, {opened})')
sys.exit(bool(bad))
