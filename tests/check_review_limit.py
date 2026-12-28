"""A largest difference above 1% of the size of its part is at least a review, with the distance and the share in the reason.
A pass above 0.5% does not say that there is no visible difference. Below that nothing changes."""
import os, sys, tempfile
import numpy as np, trimesh
from omnimetric import core, report

d = tempfile.mkdtemp(); a = os.path.join(d, 'a.glb'); bad = 0
def ok(label, got):
    global bad; bad += not got; print('ok  ' if got else 'FAIL', label)


m = trimesh.creation.box((1, .6, .4))
for _ in range(4): m = m.subdivide()
m.export(a); L = float(np.linalg.norm(m.extents)); top = m.vertices[:, 2] > .199
bump = top * np.clip(1 - np.linalg.norm(m.vertices[:, :2], axis=1) / .12, 0, 1)   # a flat bump in the middle of the top
NO = {'ko': '눈에 보이는 형상 차이 없음', 'en': 'No visible shape difference', 'ja': '目視で判別できる差なし'}
DEV = {'ko': '모양이 달라진 곳이 있습니다', 'en': 'The shape differs at some places', 'ja': '形が変わった箇所があります'}
for share, verdict, words in ((0.3, '합격', NO), (0.8, '합격', DEV), (1.2, '검토', None), (1.8, '검토', None)):
    v = m.vertices.copy(); v[:, 2] += bump * share / 100 * L; b = os.path.join(d, f'b{share}.glb'); trimesh.Trimesh(v, m.faces, process=False).export(b)
    r = core.evaluate(a, b, render=False); got = r['inputs']['studio_tol']['max_pct_part']; low = [f for f in r['flags'] if f['code'] == 'LOW_HAUSDORFF']
    ok(f'{share}% measured as {got:.2f}% -> {ascii(r["verdict"])}', abs(got - share) < .05 and r['verdict'] == verdict and bool(low) == (verdict == '검토'))
    out = os.path.join(d, str(share)); os.makedirs(out); report.write(r, out, langs=['ko', 'en', 'ja'])
    for lg in ('ko', 'en', 'ja'):
        t = open(os.path.join(out, 'report.html' if lg == 'ko' else f'report_{lg}.html'), encoding='utf-8').read()
        first = report.page1(r, lg, [])   # the first page when there is no picture of a difference to show
        ok(f'  {lg} words', (NO[lg] in first) == (words is NO) and (DEV[lg] in first) == (words is DEV) and (words is NO or NO[lg] not in t))
        if low: ok(f'  {lg} reason', f'{got:.2f}%' in low[0]['msgs'][lg] and ' mm' in low[0]['msgs'][lg] and low[0]['msgs'][lg].split(' — ')[0].replace("'", '&#x27;') in t)
b = os.path.join(d, 'b1.2.glb'); x = core.evaluate(a, b, render=False, tol_mm=50); y = core.evaluate(a, b, render=False, tol_mm=50, judge='tolerance')
f = lambda r: next(q for q in r['flags'] if q['code'] == 'LOW_HAUSDORFF')['msgs']['en']
ok('within a customer tolerance: still review by score, pass by tolerance', x['verdict'] == '검토' and 'stricter' in f(x) and y['verdict'] == '합격' and 'by tolerance' in f(y))
sys.exit(bool(bad))
