"""GLB: nodes that the shown scene does not use are leftovers, not parts. Losing them is not a loss; losing a shown part still is."""
import os, sys, tempfile
import trimesh
from omnimetric import structure

d = tempfile.mkdtemp(); a, b, c = (os.path.join(d, x) for x in ('extra.glb', 'clean.glb', 'lost.glb'))


def save(path, shown, hidden=()):
    s = trimesh.Scene()
    for i, n in enumerate([*shown, *hidden]): s.add_geometry(trimesh.creation.box((1, 1, 1 + i)), node_name=n, geom_name=n)

    def tree(t):
        for w in (*t['scenes'], *t['nodes']):
            for key in ('nodes', 'children'):
                if key in w: w[key] = [k for k in w[key] if t['nodes'][k].get('name') not in hidden]
    open(path, 'wb').write(s.export(file_type='glb', tree_postprocessor=tree))


save(a, ['bolt', 'plate'], ['old_1', 'old_2']); save(b, ['bolt', 'plate']); save(c, ['bolt'], ['plate'])
names = lambda p: sorted(n['name'] for n in structure.extract(p) if n['mesh'])
bad = 0
for p, want in ((a, ['bolt', 'plate']), (b, ['bolt', 'plate']), (c, ['bolt'])):
    got = names(p); ok = got == want; bad += not ok; print('ok  ' if ok else 'BAD ', os.path.basename(p), got)
sys.exit(bad)
