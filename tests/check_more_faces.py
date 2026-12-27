"""A result with more faces than the original is written as "3.6% more", not as "-3.6% fewer". The number in report.json does not change (negative = more)."""
import os, sys, tempfile
import trimesh
from omnimetric import core, report

bad = 0
def ok(label, got, want):
    global bad; bad += got != want; print('ok  ' if got == want else 'FAIL', f'{label}: {ascii(got)}' + ('' if got == want else f' (want {ascii(want)})'))


for o, z, want in ((148376, 153724, ('3.6% 늘어남', '3.6% more', '3.6%増加')), (100000, 100007, ('면 7개 늘어남', '7 more faces', '7面増加')), (100000, 100001, ('면 1개 늘어남', '1 more face', '1面増加')),
                   (148376, 136084, ('8.3% 감소', '8.3% fewer', '8.3%削減')), (100000, 99993, ('면 7개 감소', '7 fewer faces', '7面削減')), (1000, 1000, ('0.0% 감소', '0.0% fewer', '0.0%削減'))):
    ok(f'{o:,} -> {z:,}', tuple(report.red_text(report.TX[lg], lg, o, z, 100 * (1 - z / o)) for lg in ('ko', 'en', 'ja')), want)
d = tempfile.mkdtemp(); a, b = os.path.join(d, 'a.glb'), os.path.join(d, 'b.glb')
m = trimesh.creation.icosphere(3, .1); m.export(a); m.subdivide(face_index=m.triangles_center.argsort(0)[:, 0][:64]).export(b)
r = core.evaluate(a, b, preset='simulation', render=False); p = r['inputs']['tri_reduction_pct']; ok('negative in report.json', p < 0, True)
report.write(r, d, langs=['ko', 'en', 'ja'])
for name, w in (('report.html', f'{-p:.1f}% 늘어남'), ('report_en.html', f'{-p:.1f}% more'), ('report_ja.html', f'{-p:.1f}%増加')):
    t = open(os.path.join(d, name), encoding='utf-8').read(); ok(name, (f'({w})' in t, f'{p:.1f}%' in t), (True, False))
sys.exit(bool(bad))
