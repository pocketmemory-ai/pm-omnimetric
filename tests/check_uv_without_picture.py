"""An OBJ (or PLY) that has UVs but no picture is not an original with a texture: its result is not reported as "color or texture lost". A real picture that is lost is still found."""
import os, sys, tempfile
import numpy as np, trimesh
from PIL import Image
from omnimetric import core

d = tempfile.mkdtemp(); bad = 0; P = lambda n: os.path.join(d, n)
m = trimesh.creation.icosphere(4, 0.2); m.apply_scale((1, .7, .5)); uv = np.c_[np.arctan2(m.vertices[:, 1], m.vertices[:, 0]) / 7 + .5, m.vertices[:, 2] * 2 + .5]


def obj(name, mtl=None, picture=None):   # mtl: None = no material, 'gone' = named but the file is not there, 'ok' = there
    s = '' if mtl is None else f'mtllib {name}.mtl\nusemtl m\n'
    s += ''.join('v %.6f %.6f %.6f\n' % tuple(v) for v in m.vertices) + ''.join('vt %.5f %.5f\n' % tuple(v) for v in uv) + ''.join('f %d/%d %d/%d %d/%d\n' % tuple(np.repeat(f + 1, 2)) for f in m.faces)
    with open(P(name + '.obj'), 'w') as fh: fh.write(s)
    if mtl == 'ok':
        with open(P(name + '.mtl'), 'w') as fh: fh.write('newmtl m\nKd 1 1 1\n' + (f'map_Kd {picture}\n' if picture else ''))
    return P(name + '.obj')


def glb(name, picture=None):
    g = trimesh.Trimesh(m.vertices, m.faces, process=False)
    g.visual = trimesh.visual.TextureVisuals(uv=uv, material=trimesh.visual.material.PBRMaterial(name='m', baseColorTexture=picture)); g.export(P(name)); return P(name)


pic = np.zeros((32, 32, 3), np.uint8); pic[..., 0] = np.linspace(20, 230, 32)[None]; pic[..., 1] = np.linspace(220, 40, 32)[:, None]
Image.fromarray(pic).save(P('pic.png')); Image.new('RGBA', (2, 2), (100, 100, 100, 255)).save(P('grey.png'))   # grey: a real file that looks like the stand-in picture
bare, tex = glb('bare.glb'), glb('tex.glb', Image.open(P('pic.png')))
for label, a, b, has, lost in (('no material line', obj('none'), bare, False, False), ('material file is not there', obj('gone', 'gone'), bare, False, False),
                               ('material without a picture', obj('plain', 'ok'), bare, False, False), ('picture kept', obj('real', 'ok', 'pic.png'), tex, True, False),
                               ('picture lost', obj('real', 'ok', 'pic.png'), bare, True, True), ('small grey picture file lost', obj('grey', 'ok', 'grey.png'), bare, True, True),
                               ('result is an OBJ without its material file', tex, obj('gone', 'gone'), True, True)):
    r = core.evaluate(a, b, unit=None if a.endswith('glb') else 'm', render=False); got = 'TEX_LOST' in [f['code'] for f in r['flags']]
    ok = r['inputs']['original']['texture'] == has and got == lost and (r['verdict_code'] != 'pass') == lost; bad += not ok
    print('ok  ' if ok else 'FAIL', f'{label}: {r["verdict_code"]}, picture in the original {r["inputs"]["original"]["texture"]} (want {has}), lost {got} (want {lost})')
sys.exit(bool(bad))
