"""A model that points to a file outside its own folder is not read, and the message says so. Files next to it or in a subfolder still work."""
import os, struct, sys, tempfile
from omnimetric import load, folder

top = tempfile.mkdtemp(); inside = os.path.join(top, 'in'); os.makedirs(os.path.join(inside, 'sub'))
for d in (inside, os.path.join(inside, 'sub'), top):
    with open(os.path.join(d, 'tri.bin'), 'wb') as f: f.write(struct.pack('<9f', 0, 0, 0, 1, 0, 0, 0, 1, 0))
    with open(os.path.join(d, 'tri.usda'), 'w') as f:
        f.write('#usda 1.0\n(\n defaultPrim = "T"\n)\ndef Mesh "T" { int[] faceVertexCounts = [3]\n int[] faceVertexIndices = [0,1,2]\n point3f[] points = [(0,0,0),(1,0,0),(0,1,0)]\n}\n')
GLTF = ('{"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0}],"meshes":[{"primitives":[{"attributes":{"POSITION":0}}]}],'
        '"accessors":[{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3","min":[0,0,0],"max":[1,1,0]}],"bufferViews":[{"buffer":0,"byteLength":36}],"buffers":[{"uri":"%s","byteLength":36}]}')
USD = '#usda 1.0\ndef "A" ( references = @%s@ ) {}\n'
cases = [('m.gltf', GLTF, 'tri.bin', 'sub/tri.bin', '../tri.bin')]
try:
    import pxr  # noqa: F401
    cases.append(('m.usda', USD, './tri.usda', './sub/tri.usda', '../tri.usda'))
except ImportError: print('skip USD (usd-core is not installed)')
bad = 0
for name, text, *refs in cases:
    for ref in refs:
        p = os.path.join(inside, name)
        with open(p, 'w') as f: f.write(text % ref)
        try: load.load(p, tempfile.mkdtemp()); got = 'read'
        except folder.Outside as e: got = 'refused' if '--allow-outside' in str(e) else str(e)
        want = 'refused' if ref.startswith('../') else 'read'; ok = got == want; bad += not ok
        print('ok  ' if ok else 'FAIL', f'{name} with {ref}: {got} (want {want})')
sys.exit(bool(bad))
