"""Parts placed by one array of positions (USD PointInstancer, glTF EXT_mesh_gpu_instancing) are read one by one: a missing or moved one is found, a correct file still passes."""
import json, os, struct, sys, tempfile
import numpy as np, trimesh
from omnimetric import core

d = tempfile.mkdtemp(); bad = 0
plate = trimesh.creation.box([1.2, 0.8, 0.02]).subdivide().subdivide()
bolt = trimesh.util.concatenate([trimesh.creation.cylinder(0.02, 0.05, sections=24), trimesh.creation.cylinder(0.035, 0.015, sections=6, transform=trimesh.transformations.translation_matrix([0, 0, 0.03]))])
at = np.array([[x, y, 0.035] for x in np.linspace(-0.5, 0.5, 5) for y in (-0.3, 0.0, 0.3)])
moved = at.copy(); moved[7, 0] += 0.12


def glb(name, pos, one_by_one=False):
    blob = b''; views, acc = [], []
    def add(a, ct, ty, **k):
        nonlocal blob
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes)); blob += a.tobytes()
        acc.append(dict(bufferView=len(views) - 1, componentType=ct, count=len(a), type=ty, **k)); return len(acc) - 1
    def mesh(n, m):
        v = m.vertices.astype('<f4'); return dict(name=n, primitives=[dict(attributes=dict(POSITION=add(v, 5126, 'VEC3', min=v.min(0).tolist(), max=v.max(0).tolist())), indices=add(m.faces.ravel().astype('<u4'), 5125, 'SCALAR'))])
    js = dict(asset=dict(version='2.0'), extensionsUsed=['EXT_mesh_gpu_instancing'], scene=0, scenes=[dict(nodes=[0, 1])], meshes=[mesh('plate', plate), mesh('bolt', bolt)],
              nodes=[dict(name='plate', mesh=0), dict(name='bolt', mesh=1, extensions=dict(EXT_mesh_gpu_instancing=dict(attributes=dict(TRANSLATION=add(pos.astype('<f4'), 5126, 'VEC3')))))])
    if one_by_one:
        del js['extensionsUsed']; js['nodes'][1:] = [dict(name=f'bolt.{i:03d}', mesh=1, translation=x.tolist()) for i, x in enumerate(pos)]; js['scenes'][0]['nodes'] = list(range(len(pos) + 1))
    js.update(accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))]); j = json.dumps(js).encode(); j += b' ' * (-len(j) % 4)
    p = os.path.join(d, name + '.glb')
    with open(p, 'wb') as f: f.write(struct.pack('<4sIIII', b'glTF', 2, 28 + len(j) + len(blob), len(j), 0x4E4F534A) + j + struct.pack('<II', len(blob), 0x004E4942) + blob)
    return p


def usd(name, pos, hide=()):
    from pxr import Usd, UsdGeom, Vt
    p = os.path.join(d, name + '.usdc'); st = Usd.Stage.CreateNew(p); UsdGeom.SetStageMetersPerUnit(st, 1); UsdGeom.SetStageUpAxis(st, 'Z')
    def mesh(path, m):
        g = UsdGeom.Mesh.Define(st, path); g.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(m.vertices.astype('f4'))); g.CreateSubdivisionSchemeAttr('none')
        g.CreateFaceVertexCountsAttr([3] * len(m.faces)); g.CreateFaceVertexIndicesAttr(m.faces.ravel().tolist())
    UsdGeom.Xform.Define(st, '/W'); mesh('/W/plate', plate); pi = UsdGeom.PointInstancer.Define(st, '/W/bolts'); mesh('/W/bolts/bolt', bolt)
    pi.CreatePrototypesRel().AddTarget('/W/bolts/bolt'); pi.CreateProtoIndicesAttr([0] * len(pos)); pi.CreatePositionsAttr(Vt.Vec3fArray.FromNumpy(pos.astype('f4')))
    if hide: pi.CreateInvisibleIdsAttr(list(hide))
    st.Save(); return p


def check(label, a, b, passes):
    global bad
    r = core.evaluate(a, b, render=False); got = r['verdict_code']; ok = (got == 'pass') == passes; bad += not ok
    print('ok  ' if ok else 'FAIL', f"{label}: {got} {[f['code'] for f in r['flags'] if f['level'] != '정보']}, parts {r['structure']['parts']}")


o = glb('o', at)
check('GLB same', o, glb('same', at[::-1]), True); check('GLB one gone', o, glb('gone', at[:-1]), False); check('GLB one moved', o, glb('moved', moved), False)
check('GLB written out part by part', o, glb('flat', at, one_by_one=True), True)
try:
    import pxr  # noqa: F401
    o = usd('o', at)
    check('USD same', o, usd('same', at[::-1]), True); check('USD one gone', o, usd('gone', at[:-1]), False); check('USD one hidden', o, usd('hidden', at, (3,)), False)
    check('USD one moved', o, usd('moved', moved), False)
except ImportError: print('skip USD (usd-core is not installed)')
sys.exit(bool(bad))
