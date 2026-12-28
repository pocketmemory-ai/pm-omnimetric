"""An OBJ result that keeps its materials and UVs must not count as having lost them; one that really lost them must."""
import os, tempfile
from omnimetric import structure as S

HEAD = "v 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 0 1\n"
ORIG = [dict(name=n, parent=None, mesh=True, uv=True, materials=[m], attrs={}, instanced=False) for n, m in (("a", "steel"), ("b", "blue"))]
CASES = dict(kept=("o a\nusemtl steel\nf 1/1 2/2 3/3\no b\nusemtl blue\nf 1/1 2/2 3/3\n", 1.0, 1.0),
             name_after=("usemtl steel\no a\nf 1/1 2/2 3/3\nusemtl blue\no b\nf 1/1 2/2 3/3\n", 1.0, 1.0),
             swapped=("o a\nusemtl blue\nf 1/1 2/2 3/3\no b\nusemtl steel\nf 1/1 2/2 3/3\n", 0.0, 1.0),
             lost=("o a\nf 1//1 2//1 3//1\no b\nf 1 2 3\n", 0.0, 0.0))
for name, (body, mats, uv) in CASES.items():
    p = os.path.join(tempfile.mkdtemp(), "r.obj"); open(p, "w").write(HEAD + body)
    it = S.compare(ORIG, S.extract(p, result=True))["items"]
    got = (it["materials"]["keep"], it["uv"]["keep"], it["names"]["keep"])
    assert got == (mats, uv, 1.0), (name, got)
    assert S.extract(p)[0]["materials"] == [], "an OBJ original is read as before"
print("ok")
