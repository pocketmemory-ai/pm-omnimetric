"""Repeated part names are numbered anew by some writers: 'Tube:1', 'Tube:2' -> 'Tube', 'Tube_1', 'Tube_2'.
'Tube:2' and 'Tube_2' are then different tubes, and a correct result must not get the distance to the next tube.
Names that kept their numbers, or lost one part, are still measured part against part.
Usage: python tests/check_renumbered_names.py   (exit 1 on failure)"""
import os, sys, tempfile
import numpy as np, trimesh
from omnimetric import core, partdist as PD

bad = 0


def say(ok, msg):
    global bad
    bad += not ok; print('ok  ' if ok else 'FAIL', msg)


def pairs(a, b):   # every part in the same place: only the names decide
    box = lambda n: (np.zeros((n, 3)), np.ones((n, 3)))
    return sorted(a[i] for i, _ in PD.pair_parts([(x, x) for x in a], [(x, x) for x in b], box(len(a)), box(len(b))))


say(pairs(['T_1', 'T_1', 'T_2'], ['T', 'T_1', 'T_2']) == [], 'numbered anew, repeated in the original: not paired')
say(pairs(['T_1', 'T_2'], ['T', 'T_1']) == [], 'numbered from nothing instead of from 1: not paired')
say(pairs(['M6_20_1', 'M6_20_2'], ['M6_20', 'M6_20_1']) == [], 'same, the name itself ends in a number')
say(pairs(['T_1', 'T_1_1', 'T_2', 'T_2_1'], ['T', 'T_1', 'T_2', 'T_3']) == [], 'numbered anew, repeated names with a second number: not paired')
say(pairs(['T_1', 'T_2', 'T_3'], ['T_1', 'T_3']) == ['T_1', 'T_3'], 'one part lost: the others are paired')
say(pairs(['T_1', 'T_2'], ['T_1', 'T_2', 'T_3']) == ['T_1', 'T_2'], 'one part added: the others are paired')
say(pairs(['T', 'T_1', 'BASE'], ['T', 'T_1', 'BASE']) == ['BASE', 'T', 'T_1'], 'same names: all paired')
say(pairs(['T_1', 'T_1', 'BASE'], ['T', 'T_1', 'BASE']) == ['BASE'], 'another name is not touched')


def scene(path, names, dy=(0, 0, 0), sections=36):   # the result has fewer faces, as after a reduction
    s, g = trimesh.Scene(), os.path.basename(path)[0]

    def add(m, n):   # every part under its own group, and the groups are called differently in the two files
        s.graph.update(frame_to=f'{g}_{n}_grp', frame_from='world'); s.add_geometry(m, node_name=n, geom_name=n, parent_node_name=f'{g}_{n}_grp')
    add(trimesh.creation.box((2, 1, .02)), 'BASE')
    add(trimesh.creation.box((.1, .1, .1), transform=trimesh.transformations.translation_matrix((0, 0, .5))), 'CAP')
    for i, n in enumerate(names):
        m = trimesh.creation.cylinder(radius=.02, height=1.5, sections=sections, transform=trimesh.transformations.rotation_matrix(np.pi / 2, (0, 1, 0)))
        m.apply_translation((0, .06 * i + dy[i], .1)); add(m, n)
    s.export(path); return path


d = tempfile.mkdtemp(prefix='om_renum_'); p = lambda n: os.path.join(d, n)
a = scene(p('a.glb'), ['T:1', 'T:2', 'U:1'], sections=48)
mm = lambda r: 1000 * r['metrics']['2_max_shape_error']['value']
r = core.evaluate(a, scene(p('b.glb'), ['T', 'T_1', 'U_1']), render=False, tol_mm=1.0)
say(mm(r) < .2 and r['tolerance']['verdict'] == '합격', f"tubes 60 mm apart, numbered anew: {mm(r):.3f} mm, {'within' if r['tolerance']['verdict'] == '합격' else 'over'} 1 mm (want within)")
for names in (['T', 'T_1', 'U_1'], ['T_1', 'T_2', 'U_1']):
    r = core.evaluate(a, scene(p('c.glb'), names, dy=(0, 0, .06)), render=False, tol_mm=1.0)
    say(mm(r) > 19 and r['tolerance']['verdict'] == '불합격' and r['verdict'] != '합격', f"last tube really moved 60 mm, result names {names}: {mm(r):.3f} mm, {'within' if r['tolerance']['verdict'] == '합격' else 'over'} (want over)")
    r = core.evaluate(a, scene(p('e.glb'), names, dy=(0, .06, 0)), render=False, tol_mm=1.0)
    say(r['tolerance']['verdict'] == '불합격' and r['verdict'] != '합격', f"middle tube moved 60 mm onto the last one, result names {names}: {mm(r):.3f} mm, {'within' if r['tolerance']['verdict'] == '합격' else 'over'} (want over)")
sys.exit(1 if bad else 0)
