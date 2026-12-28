"""STEP·IGES → GLB (OpenCASCADE, 부품 이름·계층 유지). 사용: python step2glb.py in.step out.glb <선 편차 비율> <각 편차(도)>
선 편차 비율 = 모델 대각선 대비(예: 0.001 = 0.1%). 무료 도구가 흔히 쓰는 '기본값 한 번 변환'과 아주 촘촘한 기준본을 만들 때 씀."""
import sys, math
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.IGESCAFControl import IGESCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString, TCollection_AsciiString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.collections import Sequence_TDF_Label as TDF_LabelSequence, IndexedDataMap_TCollection_AsciiString_TCollection_AsciiString as TColStd_IndexedDataMapOfStringString
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.RWGltf import RWGltf_CafWriter
from OCP.Message import Message_ProgressRange
from OCP.RWMesh import RWMesh_CoordinateSystem


# I-994: STEP names written in CP949 / Shift-JIS / GBK / Latin-1 instead of UTF-8. Without this the original's names cannot be read, and a result that kept them fails with "part names 0%".
import re
_old_text = None


def _read_two_ways(raw):
    if raw.isascii():
        return None
    try:
        raw.decode("cp932")
        wide = re.sub(rb"[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]", b"\0\0", raw)
        if wide.isascii() and b"\0" * 4 in wide and re.search(rb"[\x81-\x9f]", raw):
            return "ja"
    except UnicodeDecodeError:
        pass
    try:
        high = [c for c in raw.decode("euc_kr") if c > "\x7f"]
        if len(high) >= 2 and all("\uac00" <= c <= "\ud7a3" for c in high):
            return "ko"
    except UnicodeDecodeError:
        pass
    return None


def is_gbk_names(names):
    def text(raw, enc):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            return ""
    zh = ko = 0
    for raw in names:
        cn = text(raw, "gb18030")
        if any(w in cn for w in ("未指定", "未知", "任何", "零件", "装配体", "默认", "图纸")):
            return True
        kr = [c for c in text(raw, "euc_kr") if c > "\x7f"]
        hangul = sum("\uac00" <= c <= "\ud7a3" for c in kr)
        common = re.sub(rb"[\xb0-\xd7][\xa1-\xfe]", b"", raw).isascii()
        zh += bool(common and (not kr or 0 < hangul < len(kr)))
        ko += bool(kr and hangul == len(kr))
    return zh > ko


def is_cyrillic_names(names):
    high = [[c for c in s if c > 0x7f] for s in names]
    return sum(len(h) > 2 and sum(c >= 0xe0 for c in h) * 2 > len(h) and re.search(rb"[\xc0-\xff]{3}", s) is not None for s, h in zip(names, high)) * 2 > len(names)


def cyrillic(raw):
    return "".join(w.decode("cp866" if re.search(rb"[\x80-\xa7\xa9-\xb7\xb9-\xbf]", w) else "cp1251", "replace") for w in re.split(rb"([ _(),]+)", raw))


def is_western(raw):
    high = [c for c in raw if c > 0x7f]
    if not high or any(c < 0xc0 or c in (0xd7, 0xf7) for c in high) or not re.search(rb"[a-z][\xc0-\xff]|[\xc0-\xff][a-z]", raw):
        return False
    try:
        return not any("\uac00" <= c <= "\ud7a3" for c in raw.decode("cp949"))
    except UnicodeDecodeError:
        return True


def _old_text_kind(path):
    data = open(path, 'rb').read()
    try: data.decode('utf-8'); return None
    except UnicodeDecodeError: pass
    names = {m.group(1) for m in re.finditer(rb"'([^']*[\x80-\xff][^']*)'", data)}
    kinds = [_read_two_ways(s) for s in names]; ja, ko = kinds.count('ja'), kinds.count('ko')
    return 'ja' if ja and ko * 10 <= ja else 'ru' if not ja and is_cyrillic_names(names) else 'zh' if not ja and is_gbk_names(names) else 'ko'


def _old_name(text):
    try: raw = text.encode('iso-8859-1')
    except UnicodeEncodeError: return text
    if raw.isascii(): return text
    if _old_text == 'ru': return cyrillic(raw)
    if is_western(raw): return text
    kind = _read_two_ways(raw)
    enc = 'gb18030' if _old_text == 'zh' else 'cp932' if kind == 'ja' or (_old_text == 'ja' and kind is None) else 'cp949'
    try: return raw.decode(enc)
    except UnicodeDecodeError: return text


src, out, rel, ang = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
props_out = sys.argv[5] if len(sys.argv) > 5 else None                                           
props_only = len(sys.argv) > 6 and sys.argv[6] == '--props-only'
doc = TDocStd_Document(TCollection_ExtendedString('XmlOcaf'))
r = IGESCAFControl_Reader() if src.lower().endswith(('.igs', '.iges')) else STEPCAFControl_Reader(); r.SetNameMode(True); r.SetColorMode(True)
if not src.lower().endswith(('.igs', '.iges')):
    _old_text = _old_text_kind(src)
    if _old_text:
        from OCP.Interface import Interface_Static
        Interface_Static.SetIVal_s('read.step.codepage', 15)      # one character per byte, decoded below
assert r.ReadFile(src) == 1, 'CAD 읽기 실패'
r.Transfer(doc)
if _old_text:
    from OCP.TDF import TDF_ChildIterator
    from OCP.TDataStd import TDataStd_Name
    it_ = TDF_ChildIterator(doc.Main(), True)
    while it_.More():
        a_ = TDataStd_Name()
        if it_.Value().FindAttribute(TDataStd_Name.GetID_s(), a_):
            t_ = a_.Get().ToExtString(); n_ = _old_name(t_)
            if n_ != t_: TDataStd_Name.Set_s(it_.Value(), TCollection_ExtendedString(n_, True))
        it_.Next()
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); labs = TDF_LabelSequence(); st.GetFreeShapes(labs)
box = Bnd_Box()
for i in range(1, labs.Length() + 1): BRepBndLib.Add_s(st.GetShape_s(labs.Value(i)), box)
p0, p1 = box.CornerMin(), box.CornerMax(); diag = p0.Distance(p1)
if props_out:
                                                                                                
                                                                                      
    import json
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    from OCP.TopoDS import TopoDS_Compound
    from OCP.BRep import BRep_Builder
    comp = TopoDS_Compound(); bb = BRep_Builder(); bb.MakeCompound(comp)
    for i in range(1, labs.Length() + 1): bb.Add(comp, st.GetShape_s(labs.Value(i)))
    gv, gs = GProp_GProps(), GProp_GProps()
    BRepGProp.VolumeProperties_s(comp, gv); BRepGProp.SurfaceProperties_s(comp, gs)
    c = gv.CentreOfMass() if gv.Mass() > 0 else gs.CentreOfMass()
    json.dump(dict(volume_mm3=gv.Mass(), area_mm2=gs.Mass(), com_mm=[c.X(), c.Y(), c.Z()],
                   volume_m3=gv.Mass() * 1e-9, area_m2=gs.Mass() * 1e-6, com_m_yup=[c.X() * 1e-3, c.Z() * 1e-3, -c.Y() * 1e-3]), open(props_out, 'w'))
    if props_only: print('props', props_out); sys.exit(0)
for i in range(1, labs.Length() + 1):
    BRepMesh_IncrementalMesh(st.GetShape_s(labs.Value(i)), diag * rel, False, math.radians(ang), True)
# A STEP assembly has two names per part: where it is placed ('NAUO12', often only a number) and the part itself. Keep both; structure.compare uses the one the result has.
SEP, tagged = '\u241f', 0
if not src.lower().endswith(('.igs', '.iges')):
    from OCP.TDF import TDF_Label
    from OCP.TDataStd import TDataStd_Name
    AUTO = re.compile(r'(NAUO)?\d+')
    def _name(l):
        a = TDataStd_Name(); return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else ''
    all_ = TDF_LabelSequence(); st.GetShapes(all_)
    for i in range(1, all_.Length() + 1):
        if not st.IsAssembly_s(all_.Value(i)): continue
        cs_ = TDF_LabelSequence(); st.GetComponents_s(all_.Value(i), cs_)
        for j in range(1, cs_.Length() + 1):
            c_, r_ = cs_.Value(j), TDF_Label()
            if not st.GetReferredShape_s(c_, r_): continue
            p_ = _name(r_).strip()
            if p_ and p_ != _name(c_).strip() and not AUTO.fullmatch(p_): TDataStd_Name.Set_s(c_, TCollection_ExtendedString(_name(c_).strip() + SEP + p_, True)); tagged += 1
w = RWGltf_CafWriter(TCollection_AsciiString(out), True)
w.SetMergeFaces(True)  # 0.2.1: 부품마다 메시 하나(면 조각으로 나뉘면 부품별 질량이 '열린 부품'으로 빠짐)
cs = RWMesh_CoordinateSystem.RWMesh_CoordinateSystem_Zup
w.ChangeCoordinateSystemConverter().SetInputCoordinateSystem(cs)
w.ChangeCoordinateSystemConverter().SetInputLengthUnit(0.001)                      
w.Perform(doc, TColStd_IndexedDataMapOfStringString(), Message_ProgressRange())
if tagged:
    import json, struct
    b_ = open(out, 'rb').read(); n_ = struct.unpack('<I', b_[12:16])[0]; g_ = json.loads(b_[20:20 + n_])
    for q_ in g_.get('nodes', []) + g_.get('meshes', []):
        if SEP in q_.get('name', ''): q_['name'], q_['product'] = q_['name'].split(SEP, 1)
    j_ = json.dumps(g_, ensure_ascii=False).encode(); j_ += b' ' * (-len(j_) % 4); rest = b_[20 + n_:]
    open(out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(j_) + len(rest)) + struct.pack('<I4s', len(j_), b'JSON') + j_ + rest)
print('ok', out, f'diag={diag:.1f}', 'defl', diag * rel)
