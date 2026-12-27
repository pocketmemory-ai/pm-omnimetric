"""IFC parts whose section has arcs that they share with another part are read with their own shape: the same building does not report them as gone or changed."""
import os, sys, tempfile
try: import ifcopenshell, ifcopenshell.geom, ifcopenshell.guid
except ImportError: print('skip (ifcopenshell is not installed)'); sys.exit(0)
import numpy as np, trimesh
from omnimetric import core, load

d = tempfile.mkdtemp(); bad = 0; f = ifcopenshell.file(schema='IFC2X3'); new = ifcopenshell.guid.new
pt = lambda *x: f.createIfcCartesianPoint(tuple(map(float, x))); di = lambda *x: f.createIfcDirection(tuple(map(float, x)))
deg = f.createIfcConversionBasedUnit(f.createIfcDimensionalExponents(0, 0, 0, 0, 0, 0, 0), 'PLANEANGLEUNIT', 'DEGREE', f.createIfcMeasureWithUnit(f.createIfcRatioMeasure(np.pi / 180), f.createIfcSIUnit(None, 'PLANEANGLEUNIT', None, 'RADIAN')))
ctx = f.createIfcGeometricRepresentationContext(None, 'Model', 3, 1e-9, f.createIfcAxis2Placement3D(pt(0, 0, 0)))
f.createIfcProject(new(), None, 'P', None, None, None, None, [ctx], f.createIfcUnitAssignment([f.createIfcSIUnit(None, 'LENGTHUNIT', None, 'METRE'), deg]))
at = f.createIfcAxis2Placement2D(pt(-6.748587123942503, -0.684499937814977), di(0.9796339873371864, 0.2007915607137047)); seg = lambda same, c: f.createIfcCompositeCurveSegment('CONTINUOUS', same, c)
arc = lambda r: f.createIfcTrimmedCurve(f.createIfcCircle(at, r), [f.createIfcParameterValue(348.4167488431164)], [f.createIfcParameterValue(359.9999999999997)], True, 'PARAMETER')
outer, end, inner = seg(True, arc(6.843015013997662)), seg(True, f.createIfcPolyline([pt(-0.0449370403717316, 0.6895197268328846), pt(-0.09391873973859044, 0.6794801487971999)])), seg(False, arc(6.793015013997663))   # used by both parts
for k, line in enumerate((((0.04442789005516151, -0.6844999378150217), (0.09442789005516097, -0.6844999378150218)), ((0.04442789005516154, -0.6844999378150218), (0.09442789005516097, -0.6844999378150217)))):
    curve = f.createIfcCompositeCurve([seg(True, f.createIfcPolyline([pt(*line[0]), pt(*line[1])])), outer, end, inner], False)
    body = f.createIfcExtrudedAreaSolid(f.createIfcArbitraryClosedProfileDef('AREA', None, curve), f.createIfcAxis2Placement3D(pt(0.0444, -0.075, -0.6845), di(0, 1, 0), di(-0.9796339873371863, 0, -0.2007915607137055)), di(0, 0, 1), 0.15)
    place = f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(pt(3 * k, 0, 0)))
    f.createIfcMember(new(), None, f'Mullion {k}', None, None, place, f.createIfcProductDefinitionShape(None, None, [f.createIfcShapeRepresentation(ctx, 'Body', 'SweptSolid', [body])]), None)
p, out, res = (os.path.join(d, n) for n in ('a.ifc', 'a.glb', 'b.glb')); f.write(p); f = ifcopenshell.open(p)
s = ifcopenshell.geom.settings(); s.set('use-world-coords', True); sc = trimesh.Scene(); want = {}
for e in f.by_type('IfcMember'):   # every part read alone
    g = ifcopenshell.geom.create_shape(s, e).geometry; V, F = np.reshape(g.verts, (-1, 3)), np.reshape(g.faces, (-1, 3)); m = trimesh.Trimesh(V[:, [0, 2, 1]] * [1, 1, -1], F, process=False); want[e.GlobalId] = m.area
    sc.add_geometry(m, node_name=e.Name, geom_name=e.Name)
sc.export(res); load._ifc_to_glb(p, out); got = trimesh.load(out, process=False)
for k in got.graph.nodes_geometry:
    n, i = k.rsplit('#', 1); a = got.geometry[got.graph[k][1]].area; ok = abs(a / want[i] - 1) < 1e-4; bad += not ok; print('ok  ' if ok else 'FAIL', f'{n}: area {a:.4f} (read alone {want[i]:.4f})')
r = core.evaluate(p, res, render=False); ok = r['fidelity'] > 99.9 and not {'EXTRA', 'MISSING', 'LOW_HAUSDORFF'} & {x['code'] for x in r['flags']} and r['metrics']['2_max_shape_error']['value'] < 1e-4; bad += not ok
print('ok  ' if ok else 'FAIL', f'shape against the same parts as GLB: {r["verdict_code"]} {r["fidelity"]} {[x["code"] for x in r["flags"]]}'); sys.exit(bool(bad))
