"""STEP part names: old text encodings (CP949, Shift-JIS, GBK, CP1251, Latin-1) and placement numbers ('NAUO1') next to part names.
A result that kept the part names must not be told 'part names lost'; a result that lost or changed them must be."""
import os
import sys
import tempfile

try:
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
except ImportError:
    print('skipped: cadquery-ocp is not installed')
    sys.exit(0)
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.TCollection import TCollection_ExtendedString as X
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopLoc import TopLoc_Location
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.gp import gp_Trsf, gp_Vec
import trimesh

from omnimetric.core import evaluate

d = tempfile.mkdtemp()


def step(names, enc):
    doc = TDocStd_Document(X('t'))
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    top = st.NewShape()
    TDataStd_Name.Set_s(top, X('TOP'))
    for i in range(len(names)):
        part = st.AddShape(BRepPrimAPI_MakeBox(10. + i, 10., 10.).Shape(), False)
        TDataStd_Name.Set_s(part, X(f'QQ{i:03d}QQ'))
        t = gp_Trsf()
        t.SetTranslation(gp_Vec(30. * i, 0., 0.))
        TDataStd_Name.Set_s(st.AddComponent(top, part, TopLoc_Location(t)), X(f'NAUO{i + 1}'))
    st.UpdateAssemblies()
    w = STEPCAFControl_Writer()
    w.SetNameMode(True)
    w.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    p = os.path.join(d, f'{enc}.step')
    w.Write(p)
    b = open(p, 'rb').read()
    for i, n in enumerate(names):
        b = b.replace(f'QQ{i:03d}QQ'.encode(), n.encode(enc))
    open(p, 'wb').write(b)
    return p


def glb(names, out):
    s = trimesh.Scene()
    s.graph.update(frame_to='TOP')
    for i, n in enumerate(names):
        m = trimesh.creation.box((10 + i, 10, 10))
        m.apply_translation((30 * i + (10 + i) / 2, 5, 5))
        m.apply_transform([[.001, 0, 0, 0], [0, 0, .001, 0], [0, -.001, 0, 0], [0, 0, 0, 1]])
        s.add_geometry(m, node_name=n, geom_name=n, parent_node_name='TOP')
    p = os.path.join(d, out)
    s.export(p)
    return p


bad = 0
for enc, names in (('utf-8', ['볼트', '받침', '덮개']), ('cp949', ['볼트', '받침', '덮개 M6']), ('cp932', ['歯車', 'シャフト', '六角ボルト']),
                   ('gb18030', ['底座', '未指定', '螺栓']), ('cp1251', ['Гайка', 'Винт', 'Шайба']), ('latin-1', ['Größe', 'Pièce', 'Wälzlager'])):
    p = step(names, enc)
    for what, r, ok in (('kept', names, True), ('numbers only', ['NAUO1', 'NAUO2', 'NAUO3'], True), ('changed', ['aa', 'bb', 'cc'], False), ('one changed', names[:2] + ['zz'], False)):
        R = evaluate(p, glb(r, f'{enc}_{what}.glb'.replace(' ', '_')))
        k = (R['info']['items'].get('names') or {}).get('keep')
        good = (k == 1.0) if ok else (k is not None and k < 1.0 and R['verdict_code'] != 'pass')
        bad += not good
        print('ok  ' if good else 'BAD ', enc, what, 'names', k, R['verdict_code'])
print('wrong', bad)
sys.exit(bool(bad))
