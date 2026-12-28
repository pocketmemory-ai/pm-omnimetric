"""USD: a whole part that is gone is named, and what is not a part is not counted as one.
Usage: python tests/check_usd_missing_part.py   (exit 1 if any case is wrong)"""
import json, os, subprocess, sys, tempfile
import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

BOX_F = [0, 1, 3, 2, 4, 6, 7, 5, 0, 4, 5, 1, 2, 3, 7, 6, 0, 2, 6, 4, 1, 5, 7, 3]
D = tempfile.mkdtemp(prefix='om_gone_'); bad = 0


def box(st, path, lo, hi, n=1):
    m = UsdGeom.Mesh.Define(st, path); lo, hi = np.array(lo, float), np.array(hi, float)
    m.CreatePointsAttr([Gf.Vec3f(*(lo + (hi - lo) * [(i >> 2) & 1, (i >> 1) & 1, i & 1])) for i in range(8)])
    m.CreateFaceVertexCountsAttr([4] * 6); m.CreateFaceVertexIndicesAttr(BOX_F); m.CreateSubdivisionSchemeAttr('none')
    return m


def scene(name, skip=(), rename=None, same_mesh_name=False, instanced=False, shape=False):
    """A 1 m cabinet with 12 low buttons (28 mm wide, 3 mm high) on it. The buttons have the name either on the mesh or on the group above."""
    f = os.path.join(D, name + '.usda'); st = Usd.Stage.CreateNew(f); UsdGeom.SetStageMetersPerUnit(st, 1); UsdGeom.SetStageUpAxis(st, 'Y')
    root = UsdGeom.Xform.Define(st, '/cabinet'); st.SetDefaultPrim(root.GetPrim()); rn = rename or (lambda s: s)
    if instanced:
        lib = os.path.join(D, 'steel.usda'); s2 = Usd.Stage.CreateNew(lib); mt = UsdShade.Material.Define(s2, '/steel'); s2.SetDefaultPrim(mt.GetPrim())
        sh = UsdShade.Shader.Define(s2, '/steel/surface'); sh.CreateIdAttr('UsdPreviewSurface'); mt.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), 'surface'); s2.Save()
    parts = [('body', (0, 0, 0), (1, 1, .5))] + [(f'button_{i:02d}', (.1 + .06 * i, 1, .2), (.128 + .06 * i, 1.003, .228)) for i in range(12)]
    for nm, lo, hi in parts:
        if nm in skip: continue
        g = f'/cabinet/{rn(nm)}'; UsdGeom.Xform.Define(st, g); m = box(st, g + ('/mesh' if same_mesh_name else f'/{rn(nm)}_mesh'), lo, hi)
        if instanced:
            for k in range(3): p = st.DefinePrim(f'{g}/Looks_{k}'); p.GetReferences().AddReference('./steel.usda'); p.SetInstanceable(True)
            UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(UsdShade.Material(st.GetPrimAtPath(g + '/Looks_0')))
    st.GetRootLayer().Save(); return f


def racks(name, n=12, gone=None, half=None):
    """n racks placed by one PointInstancer; a rack is one mesh made of 6 separate boxes. gone: this rack left out. half: only the lower shelf of this one left out (written as plain meshes)."""
    f = os.path.join(D, name + '.usda'); st = Usd.Stage.CreateNew(f); UsdGeom.SetStageMetersPerUnit(st, 1); UsdGeom.SetStageUpAxis(st, 'Y'); UsdGeom.Xform.Define(st, '/hall')
    boxes = [((x, 0, z), (x + .1, 2, z + .1)) for x in (0, 1.9) for z in (0, .9)] + [((0, y, 0), (2, y + .05, 1)) for y in (.6, 1.4)]
    def rack(path, bs):
        m = UsdGeom.Mesh.Define(st, path); P, F = [], []
        for lo, hi in bs:
            lo, hi = np.array(lo, float), np.array(hi, float); F += [i + len(P) for i in BOX_F]; P += [Gf.Vec3f(*(lo + (hi - lo) * [(i >> 2) & 1, (i >> 1) & 1, i & 1])) for i in range(8)]
        m.CreatePointsAttr(P); m.CreateFaceVertexCountsAttr([4] * (len(F) // 4)); m.CreateFaceVertexIndicesAttr(F); m.CreateSubdivisionSchemeAttr('none')
    at = [(2.6 * (i % 4), 0, 2.5 * (i // 4)) for i in range(n)]
    if half is None and gone != 'plain':
        pi = UsdGeom.PointInstancer.Define(st, '/hall/racks'); rack('/hall/racks/Rack', boxes); pi.CreatePrototypesRel().AddTarget('/hall/racks/Rack')
        at = [a for i, a in enumerate(at) if i != gone]; pi.CreateProtoIndicesAttr([0] * len(at)); pi.CreatePositionsAttr([Gf.Vec3f(*a) for a in at])
    else:
        for i, a in enumerate(at): rack(f'/hall/Rack_{i:02d}', [tuple(tuple(np.add(q, a)) for q in b) for j, b in enumerate(boxes) if not (i == half and j == 4)])
    st.GetRootLayer().Save(); return f


def check(title, a, b, verdict, has=(), hasnt=(), part=None, count=None):
    global bad
    out = tempfile.mkdtemp(prefix='om_gone_r_')
    p = subprocess.run([sys.executable, '-m', 'omnimetric.cli', a, b, '--norender', '--out', out], capture_output=True, text=True, encoding='utf-8', errors='replace')
    try: r = json.load(open(os.path.join(out, 'report.json'), encoding='utf-8'))
    except OSError: print('FAIL', title, 'no report', p.stdout[-400:], p.stderr[-400:]); bad += 1; return
    codes = {x['code'] for x in r['flags']}; gone = [v.get('part') for v in r['collapsed_parts'].values() if v.get('kind') == '사라짐']
    ok = (verdict is None or r['verdict_code'] == verdict) and set(has) <= codes and not set(hasnt) & codes and (part is None or any(part in str(g) for g in gone)) and (count is None or len(gone) == count)
    print('ok  ' if ok else 'FAIL', title, r['verdict_code'], sorted(codes), gone); bad += not ok


base = scene('base')
check('same', base, scene('same'), 'pass', hasnt=('MISSING', 'PART_MERGE'))
check('one low button gone, name on the mesh', base, scene('gone', skip=('button_05',)), 'fail', has=('MISSING',), part='button_05')
g0 = scene('g_base', same_mesh_name=True)
check('one low button gone, name on the group above', g0, scene('g_gone', skip=('button_05',), same_mesh_name=True), 'fail', has=('MISSING',), part='button_05')
check('all parts renamed, shape unchanged', base, scene('ren', rename=lambda s: 'x_' + s), None, hasnt=('MISSING',))
check('three parts renamed, shape unchanged', base, scene('ren3', rename=lambda s: s + '_new' if s in ('button_01', 'button_02', 'button_03') else s), None, hasnt=('MISSING',))
i0 = scene('i_base', instanced=True)
check('instanced materials are not parts', i0, base, None, hasnt=('PART_MERGE', 'MISSING'))
check('one placed rack gone is one missing part', racks('r_base'), racks('r_gone', gone=6), 'fail', has=('MISSING',), hasnt=('COLLAPSE',), part='Rack', count=1)
check('racks unchanged', racks('r_base'), racks('r_same'), 'pass', hasnt=('MISSING', 'COLLAPSE'))
print('all ok' if not bad else f'{bad} wrong'); sys.exit(bool(bad))
