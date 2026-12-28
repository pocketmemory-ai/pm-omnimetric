"""A part with several materials is one GLB mesh with several primitives. The same model saved again must show no difference,
and a change must be reported on the right part, whatever way the reader names the pieces."""
import json, os, struct, sys, tempfile
import numpy as np, trimesh
from omnimetric import core, load, partdist

d = tempfile.mkdtemp()


def write(path, parts):
    """parts: [(node name, offset, [(vertices, faces), ...])]; every (vertices, faces) becomes one primitive with its own material."""
    blob, views, acc, meshes, nodes = b'', [], [], [], []
    for name, at, prims in parts:
        out = []
        for i, (v, f) in enumerate(prims):
            for data, kind, comp in ((np.asarray(v, '<f4'), 'VEC3', 5126), (np.asarray(f, '<u4').reshape(-1), 'SCALAR', 5125)):
                raw = data.tobytes(); views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(raw))); blob += raw
                a = dict(bufferView=len(views) - 1, componentType=comp, count=len(data), type=kind)
                if kind == 'VEC3': a.update(min=data.min(0).tolist(), max=data.max(0).tolist())
                acc.append(a)
            out.append(dict(attributes=dict(POSITION=len(acc) - 2), indices=len(acc) - 1, material=i))
        meshes.append(dict(name=name, primitives=out)); nodes.append(dict(name=name, mesh=len(meshes) - 1, translation=list(at)))
    nodes.append(dict(name='machine', children=list(range(len(parts)))))
    js = json.dumps(dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[len(parts)])], nodes=nodes, meshes=meshes, accessors=acc, bufferViews=views,
                         buffers=[dict(byteLength=len(blob))], materials=[dict(name=n) for n in ('steel', 'rubber', 'brass')])).encode()
    js += b' ' * (-len(js) % 4)
    open(path, 'wb').write(b'glTF' + struct.pack('<II', 2, 28 + len(js) + len(blob)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(blob)) + b'BIN\0' + blob)


ring = lambda a, b, h: (lambda m: (m.vertices, m.faces))(trimesh.creation.annulus(a, b, h, sections=40))
pulley = lambda r: [ring(.1, .2, .1), ring(.2, r - .05, .04), ring(r - .05, r, .1)]
A, S, C = (os.path.join(d, x) for x in ('orig.glb', 'same.glb', 'changed.glb'))
at = [(0, 0, 0), (2, 0, 0), (4, 0, 0), (6, 0, 0)]
write(A, [('pulley', p, pulley(.6)) for p in at])                                    # four parts with one name
trimesh.load(A, force='scene', process=False).export(S)                              # saved again by another tool: pieces become nodes
write(C, [('pulley', p, pulley(.6 if i != 2 else .63)) for i, p in enumerate(at)])   # the third one is 30 mm larger
bad = 0
for path, want in ((A, 0.0), (S, 0.0), (C, .03)):
    a, b = load.load(A), load.load(path); a.FP_clean, b.FP_clean = a.FP, b.FP; r = partdist.measure(a, a.F, b, b.F, core._part_index)
    ok = r['parts'] == 4 and abs(r['max'] - want) < 1e-3; bad += not ok
    print('ok  ' if ok else 'BAD ', os.path.basename(path), 'parts', r['parts'], 'paired', r['paired'], 'largest', round(r['max'], 5), 'expected', want)
sys.exit(bad)
