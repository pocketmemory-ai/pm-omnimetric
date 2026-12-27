"""Doubled faces that were already in the original are not a new problem when the other faces are reduced; really new ones are still found."""
import os, sys, tempfile
import numpy as np, trimesh
from omnimetric import core

d = tempfile.mkdtemp()


def save(name, faces, panel, ball_twice=False):
    s = trimesh.Scene(); b = trimesh.creation.icosphere(subdivisions=faces, radius=0.5)
    g = np.linspace(0, 1, 11); X, Y = np.meshgrid(g, g); V = np.column_stack([X.ravel() - .5, Y.ravel() - .5, np.full(121, -0.6)])
    i = (np.arange(10)[:, None] * 11 + np.arange(10)).ravel(); F = np.vstack([np.column_stack([i, i + 1, i + 12]), np.column_stack([i, i + 12, i + 11])])
    s.add_geometry(b, 'ball', 'ball')
    for k in range(panel): s.add_geometry(trimesh.Trimesh(V, F, process=False), f'panel{k}', f'panel{k}')
    if ball_twice: s.add_geometry(trimesh.Trimesh(b.vertices, b.faces[: len(b.faces) // 10]), 'skin', 'skin')
    p = os.path.join(d, name); s.export(p); return p


orig = save('orig.glb', 5, 2); clean = save('clean.glb', 5, 1)
cases = [('same', orig, orig, False), ('ball reduced, panel was already doubled', orig, save('reduced.glb', 4, 2), False),
         ('panel doubled by the conversion', clean, save('doubled.glb', 4, 2), True), ('ball doubled as well', orig, save('more.glb', 4, 2, True), True)]
bad = 0
for label, a, b, want in cases:
    r = core.evaluate(a, b, render=False); got = any(f['code'] == 'DUPLICATE' for f in r['flags']); ok = got == want; bad += not ok
    print('ok  ' if ok else 'FAIL', f'{label}: DUPLICATE {got} (want {want}), verdict {r["verdict_code"] if "verdict_code" in r else ascii(r["verdict"])}')
sys.exit(bool(bad))
