"""displayColor of USD files: the same colors written per point, per polygon, per corner or with indices are the same colors; a displayColor hidden by a material does not count. A color that really changed is still found."""
import os, sys, tempfile
import numpy as np, trimesh
from omnimetric import core

try: from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt
except ImportError: print('skip (usd-core is not installed)'); sys.exit(0)
d = tempfile.mkdtemp(); bad = 0
box = lambda e, at: trimesh.creation.box(e).subdivide().subdivide().apply_translation(at)
PARTS = {'rack': box((1.2, 2, .4), (0, 1, 0)), 'beam': box((3, .1, .1), (0, 2.2, 0)), 'crate': box((.6, .5, .5), (1.2, .25, .1))}
MAT = dict(rack=(.05, .1, .6), beam=(.7, .15, .02), crate=(.4, .25, .1)); SHOWN = dict(rack=(.9, .9, .1), beam=(.1, .8, .8), crate=(.8, .1, .7))


def usd(name, how, mat=None, shown=SHOWN, two=True, indexed=False):   # how: where the displayColor is written; mat: material colors; two: two colors in every mesh
    p = os.path.join(d, name + '.usda'); s = Usd.Stage.CreateNew(p); UsdGeom.SetStageMetersPerUnit(s, 1); UsdGeom.SetStageUpAxis(s, 'Y'); UsdGeom.Xform.Define(s, '/Root')
    for k, m in PARTS.items():
        g = UsdGeom.Mesh.Define(s, f'/Root/{k}'); g.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(m.vertices.astype('f4'))); g.CreateFaceVertexCountsAttr([3] * len(m.faces)); g.CreateFaceVertexIndicesAttr(m.faces.ravel().tolist())
        if how:
            c = np.tile(shown[k], (len(m.vertices), 1)).astype('f4')
            if two: c[m.vertices[:, 1] > np.median(m.vertices[:, 1])] = (.02, .3, .02)
            c = dict(constant=c[:1], vertex=c, uniform=c[m.faces[:, 0]], faceVarying=c[m.faces.ravel()])[how]; pv = g.CreateDisplayColorPrimvar(how)
            if indexed: u, i = np.unique(c, axis=0, return_inverse=True); pv.Set(Vt.Vec3fArray.FromNumpy(u)); pv.SetIndices(Vt.IntArray(i.ravel().tolist()))
            else: pv.Set(Vt.Vec3fArray.FromNumpy(c))
        if mat is None: continue
        M = UsdShade.Material.Define(s, f'/Root/m_{k}'); h = UsdShade.Shader.Define(s, f'/Root/m_{k}/s'); h.CreateIdAttr('UsdPreviewSurface'); h.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*mat[k]))
        M.CreateSurfaceOutput().ConnectToSource(h.ConnectableAPI(), 'surface'); UsdShade.MaterialBindingAPI.Apply(g.GetPrim()).Bind(M)
    s.GetRootLayer().Save(); return p


v, corner = usd('v', 'vertex'), usd('fv', 'faceVarying'); mv, mc = usd('mv', 'vertex', MAT), usd('mfv', 'faceVarying', MAT)
red = dict(MAT, crate=(.9, .02, .02)); green = dict(SHOWN, crate=(.05, .9, .05)); one = usd('one', 'vertex', two=False)
for label, a, b, want in (('per corner -> per point', corner, v, False), ('per point -> per corner', v, corner, False), ('per point -> per point with indices', v, usd('vi', 'vertex', indexed=True), False),
                          ('per point -> per corner with indices', v, usd('fvi', 'faceVarying', indexed=True), False), ('per polygon -> per polygon with indices', usd('u', 'uniform'), usd('ui', 'uniform', indexed=True), False),
                          ('one color: constant -> per point', usd('one_c', 'constant', two=False), one, False),
                          ('below materials: per corner -> per point', mc, mv, False), ('below materials: left out', mv, usd('m0', None, MAT), False), ('below materials: another displayColor', mv, usd('mg', 'vertex', MAT, green), False),
                          ('a displayColor that changed', v, usd('g', 'faceVarying', None, green), True), ('displayColor lost, no material', v, usd('no_color', None), True),
                          ('a material color that changed', mv, usd('mr', 'vertex', red), True)):
    r = core.evaluate(a, b, render=False); got = [f['code'] for f in r['flags'] if 'TEX' in f['code']]; ok = bool(got) == want and (want or r['verdict_code'] == 'pass'); bad += not ok
    print('ok  ' if ok else 'FAIL', f'{label}: {r["verdict_code"]} {got} (color finding wanted: {want}), mean color difference {r["metrics"]["7_texture_visual"]["mean_deltaE"]:.2f}', flush=True)
sys.exit(bool(bad))
