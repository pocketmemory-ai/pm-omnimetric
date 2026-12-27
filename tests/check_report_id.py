"""The same two files must give the same report ID, however long the run takes."""
import os, sys
from omnimetric import core, partdist

ex = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'examples')
a, b = os.path.join(ex, '00_base.glb'), os.path.join(ex, '04_holes.glb')
measure = partdist.measure; ids = []
for slower in (0.0, 3.0):
    def timed(*x, **k):
        r = measure(*x, **k)
        if r: r['sec'] = r.get('sec', 0.0) + slower
        return r
    partdist.measure = timed; ids.append(core.evaluate(a, b, render=False)['repro']['id'])
ok = ids[0] == ids[1]
print('ok  ' if ok else 'FAIL', *ids)
sys.exit(not ok)
