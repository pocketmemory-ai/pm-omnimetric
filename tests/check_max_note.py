"""The note about the largest error says what it is: the largest distance that was measured, not a search without gaps. The number is the one in the table."""
import os, sys, tempfile
import trimesh
from omnimetric import core, notes_en, report

d = tempfile.mkdtemp(); a, b = os.path.join(d, 'a.glb'), os.path.join(d, 'b.glb'); bad = 0
def ok(label, got):
    global bad; bad += not got; print('ok  ' if got else 'FAIL', label)


m = trimesh.creation.icosphere(4, .1); m.export(a); v = m.vertices.copy(); v[7] *= 1.02; trimesh.Trimesh(v, m.faces, process=False).export(b)   # one point 2 mm out
r = core.evaluate(a, b, preset='simulation', render=False); mx = r['metrics']['2_max_shape_error']['value']; n = [x for x in r['notes'] if x.startswith('최대 오차:')]
ok('largest error 2 mm', round(1000 * mx, 2) == 2.0); ok('one note', len(n) == 1)
en = notes_en.to_en(n[0]) if n else ''
ok('Korean note', bool(n) and '빠짐없이' not in n[0] and f'{mx:.4g}(' in n[0]); ok('English note', 'without gaps' not in en and 'largest distance measured' in en and f'{mx:.4g}' in en); print('   ', ascii(en))
report.write(r, d, langs=['ko', 'en']); ko = open(os.path.join(d, 'report.html'), encoding='utf-8').read(); t = open(os.path.join(d, 'report_en.html'), encoding='utf-8').read()
ok('reports', '빠짐없이 재서' not in ko and '측정 최대 ' + report._fmt(mx, 1.0) in ko and 'without gaps' not in t)
sys.exit(bool(bad))
