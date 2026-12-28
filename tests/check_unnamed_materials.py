"""STEP parts without a name: their materials cannot be checked body by body. They are left out of the score and counted, but a material that is
nowhere in the result is still lost, and the materials of named parts are compared as before."""
import sys

from omnimetric.structure import compare


def n(name, *mats):
    return dict(name=name, parent='TOP', mesh=True, uv=False, materials=list(mats), attrs={}, instanced=False)


A = [n('=>[0:1:1:6]', 'red', 'blue'), n('Bolt', 'steel'), n('Plate', 'paint')]
bad = 0
for what, B, keep, unchecked in (
        ('kept', [n('Body1', 'red'), n('Body2', 'blue'), n('Bolt', 'steel'), n('Plate', 'paint')], 1.0, 2),
        ('one material of the unnamed part lost', [n('Body1', 'red'), n('Body2'), n('Bolt', 'steel'), n('Plate', 'paint')], 2 / 3, 1),
        ('named parts swapped', [n('Body1', 'red'), n('Body2', 'blue'), n('Bolt', 'paint'), n('Plate', 'steel')], 0.0, 2),
        ('all lost', [n('Body1'), n('Body2'), n('Bolt'), n('Plate')], 0.0, 0)):
    r = compare(A, B)
    k, u = r['items']['materials']['keep'], r['materials_unchecked']
    good = abs(k - keep) < 1e-9 and u == unchecked
    bad += not good
    print('ok  ' if good else 'BAD ', what, 'materials', round(k, 3), 'not checked', u)
print('wrong', bad)
sys.exit(bool(bad))
