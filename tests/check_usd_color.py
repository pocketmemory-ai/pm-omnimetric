"""Pictures of USD standard materials are read: the same picture passes, another or a lost picture is found, and a material that cannot be read gives a note, not a warning."""
import os, sys, tempfile
import numpy as np, trimesh
from PIL import Image
from omnimetric import core

try: from pxr import Sdf, Usd, UsdGeom, UsdShade, Vt
except ImportError: print('skip (usd-core is not installed)'); sys.exit(0)
d = tempfile.mkdtemp(); n = 24; bad = 0
g = np.linspace(0, 1, n + 1); X, Y = np.meshgrid(g, g); P = np.column_stack([X.ravel(), Y.ravel(), 0.15 * np.sin(6 * X.ravel())])
i = (np.arange(n)[:, None] * (n + 1) + np.arange(n)).ravel(); F = np.vstack([np.column_stack([i, i + 1, i + n + 2]), np.column_stack([i, i + n + 2, i + n + 1])])
pic = np.zeros((64, 64, 3), np.uint8); pic[..., 0] = np.arange(64) * 4; pic[..., 1] = np.arange(64)[:, None] * 4; pic[..., 2] = 60
Image.fromarray(pic).save(os.path.join(d, 'a.png')); Image.fromarray(255 - pic).save(os.path.join(d, 'b.png'))


def usd(name, picture='a.png', corner=False, shader='UsdPreviewSurface', uv=True):
    p = os.path.join(d, name + '.usda'); st = Usd.Stage.CreateNew(p); UsdGeom.SetStageMetersPerUnit(st, 1); UsdGeom.SetStageUpAxis(st, 'Y')
    m = UsdGeom.Mesh.Define(st, '/W/sheet'); m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(P.astype('f4'))); m.CreateSubdivisionSchemeAttr('none')
    m.CreateFaceVertexCountsAttr([3] * len(F)); m.CreateFaceVertexIndicesAttr(F.ravel().tolist())
    st_ = P[:, :2].astype('f4')
    if uv: UsdGeom.PrimvarsAPI(m).CreatePrimvar('st', Sdf.ValueTypeNames.TexCoord2fArray, 'faceVarying' if corner else 'vertex').Set(Vt.Vec2fArray.FromNumpy(st_[F.ravel()] if corner else st_))
    mat = UsdShade.Material.Define(st, '/W/mat'); s = UsdShade.Shader.Define(st, '/W/mat/s'); s.CreateIdAttr(shader); t = UsdShade.Shader.Define(st, '/W/mat/t'); t.CreateIdAttr('UsdUVTexture')
    r = UsdShade.Shader.Define(st, '/W/mat/r'); r.CreateIdAttr('UsdPrimvarReader_float2'); r.CreateInput('varname', Sdf.ValueTypeNames.String).Set('st')
    t.CreateInput('file', Sdf.ValueTypeNames.Asset).Set(picture); t.CreateInput('st', Sdf.ValueTypeNames.Float2).ConnectToSource(r.CreateOutput('result', Sdf.ValueTypeNames.Float2))
    s.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).ConnectToSource(t.CreateOutput('rgb', Sdf.ValueTypeNames.Float3)); mat.CreateSurfaceOutput().ConnectToSource(s.CreateOutput('surface', Sdf.ValueTypeNames.Token))
    UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(mat); st.Save(); return p


o = usd('orig')
for label, b, want in (('same', usd('same'), []), ('UVs per corner', usd('corner', corner=True), []), ('another picture', usd('other', 'b.png'), ['LOW_TEXTURE_VISUAL']),
                       ('picture file is gone', usd('gone', 'none.png'), ['TEX_LOST']), ('no UVs', usd('nouv', uv=False), ['TEX_LOST']), ('material that cannot be read', usd('unread', shader='OtherSurface'), [])):
    r = core.evaluate(o, b, render=False); got = [f['code'] for f in r['flags'] if f['level'] != '정보' and 'TEX' in f['code']]
    ok = (set(want) <= set(got)) if want else not got; bad += not ok
    print('ok  ' if ok else 'FAIL', f'{label}: {r["verdict_code"]} {got} (want {want})')
# a picture next to a plain color, GLB -> USD: the plain color of a USD file is linear unless the file says that it is sRGB
im = Image.open(os.path.join(d, 'a.png')); sc = trimesh.Scene(); vis = lambda **k: trimesh.visual.TextureVisuals(uv=P[:, :2], material=trimesh.visual.material.PBRMaterial(metallicFactor=0.0, **k))
sc.add_geometry(trimesh.Trimesh(P, F, visual=vis(baseColorTexture=im), process=False), 'sheet', 'sheet'); sc.add_geometry(trimesh.Trimesh(P + [0, 0, 1], F, visual=vis(baseColorFactor=[55, 55, 55, 255]), process=False), 'plain', 'plain')
g = os.path.join(d, 'two.glb'); sc.export(g); lin = 55 / 255; enc = 1.055 * lin ** (1 / 2.4) - 0.055
for label, value, mark, want in (('plain color linear', lin, None, 0), ('plain color sRGB, said in the file', enc, 'srgb', 0), ('plain color that changed', enc, None, 1)):
    p = usd('two_' + str(len(label))); st = Usd.Stage.Open(p); m = UsdGeom.Mesh.Define(st, '/W/plain'); m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy((P + [0, 0, 1]).astype('f4'))); m.CreateFaceVertexCountsAttr([3] * len(F)); m.CreateFaceVertexIndicesAttr(F.ravel().tolist()); m.CreateSubdivisionSchemeAttr('none')
    mat = UsdShade.Material.Define(st, '/W/mat2'); s = UsdShade.Shader.Define(st, '/W/mat2/s'); s.CreateIdAttr('UsdPreviewSurface'); s.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).Set((value,) * 3); mat.CreateSurfaceOutput().ConnectToSource(s.CreateOutput('surface', Sdf.ValueTypeNames.Token)); UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(mat)
    if mark: st.GetRootLayer().customLayerData = {'pm:diffuseColorSpace': mark}
    st.Save(); r = core.evaluate(g, p, render=False); e = r['metrics']['7_texture_visual']['mean_deltaE']; ok = (e > 5) == bool(want); bad += not ok; print('ok  ' if ok else 'FAIL', f'{label}: {r["verdict_code"]}, mean color difference {e:.2f}')
sys.exit(bool(bad))
