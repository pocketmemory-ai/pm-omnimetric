"""Parts that a file places many times with one array of positions: USD PointInstancer and glTF EXT_mesh_gpu_instancing.
Every placement is read as a part of its own, at its place. Files without them are read as before."""
import json, os, struct

GLB_EXT = 'EXT_mesh_gpu_instancing'
MAX_FACES = 20_000_000   # above this the files cannot be measured on a normal PC; say so instead of leaving placements out
_CT = {5120: ('i1', 127.0), 5121: ('u1', 255.0), 5122: ('<i2', 32767.0), 5123: ('<u2', 65535.0), 5126: ('<f4', None)}


def _bad(what): raise ValueError(f'자리 배열로 놓인 부품을 읽지 못함: {what}')


def _pred(Usd, inside):
    """Inside a prototype 'over' and 'class' prims count too: that is how prototypes are kept from being drawn themselves."""
    return Usd.TraverseInstanceProxies(Usd.PrimIsActive & Usd.PrimIsLoaded) if inside else Usd.TraverseInstanceProxies()


def placements(prim):
    """[(prototype prim, matrix)] of a PointInstancer. Hidden and deactivated placements are left out."""
    from pxr import Usd, UsdGeom
    pi = UsdGeom.PointInstancer(prim); t = Usd.TimeCode.Default()
    ids = pi.GetProtoIndicesAttr().Get()
    if ids is None: t = Usd.TimeCode.EarliestTime(); ids = pi.GetProtoIndicesAttr().Get(t)
    if not ids: return []
    protos = [prim.GetStage().GetPrimAtPath(x) for x in pi.GetPrototypesRel().GetForwardedTargets()]
    X = pi.ComputeInstanceTransformsAtTime(t, t, UsdGeom.PointInstancer.IncludeProtoXform, UsdGeom.PointInstancer.IgnoreMask)
    if len(X) != len(ids) or min(ids) < 0 or max(ids) >= len(protos) or not all(protos): _bad(str(prim.GetPath()))
    on = pi.ComputeMaskAtTime(t)
    return [(protos[k], X[j]) for j, k in enumerate(ids) if not on or on[j]]


def usd_meshes(stage, cache):
    """(mesh prim, matrix to the world, is it a placement) of everything that is drawn, in file order."""
    from pxr import Usd, UsdGeom
    hidden = UsdGeom.Tokens.invisible

    def walk(root, W, depth):
        if depth > 16: _bad(str(root.GetPath()))   # a prototype that contains itself
        it = iter(Usd.PrimRange(root, _pred(Usd, W is not None)))
        for p in it:
            many = p.IsA(UsdGeom.PointInstancer)
            if not many and not p.IsA(UsdGeom.Mesh): continue
            if many: it.PruneChildren()   # what is below it is drawn only at its placements
            if W is None:
                if UsdGeom.Imageable(p).ComputeVisibility() == hidden: continue
                M = cache.GetLocalToWorldTransform(p)
            else:
                q = p; off = False
                while True:
                    off |= q.IsA(UsdGeom.Imageable) and UsdGeom.Imageable(q).GetVisibilityAttr().Get() == hidden
                    if q == root: break
                    q = q.GetParent()
                if off: continue
                M = cache.ComputeRelativeTransform(p, root)[0] * W
            if not many: yield p, M, W is not None
            else:
                for proto, X in placements(p): yield from walk(proto, X * M, depth + 1)
    yield from walk(stage.GetPseudoRoot(), None, 0)


def usd_nodes(prims, node):
    """The part list for the structure check: node(prim) for every prim, and the prims of a prototype once per placement."""
    from pxr import Usd, UsdGeom
    memo = {}

    def one(x):
        k = str(x.GetPath())
        if k not in memo: memo[k] = node(x)
        return memo[k]

    def below(inst, depth=0):
        if depth > 16: _bad(str(inst.GetPath()))
        out = []; top = one(inst)['name']
        for proto, _ in placements(inst):
            it = iter(Usd.PrimRange(proto, _pred(Usd, True)))
            for p in it:
                n = one(p); out.append(dict(n, parent=top) if p == proto else n)
                if p.IsA(UsdGeom.PointInstancer): it.PruneChildren(); out += below(p, depth + 1)
        return out
    out, skip = [], None
    for x in prims:
        if skip is not None and x.GetPath().HasPrefix(skip): continue
        out.append(one(x))
        if x.IsA(UsdGeom.PointInstancer): skip = x.GetPath(); out += below(x)
    return out


def _numbers(js, blob, i, width):
    import numpy as np
    a = js['accessors'][i]; dt, full = _CT[a['componentType']]; n = a['count']; v = js['bufferViews'][a['bufferView']]
    if v.get('buffer', 0) != 0 or 'sparse' in a or v.get('extensions'): _bad(GLB_EXT)
    size = np.dtype(dt).itemsize * width; step = v.get('byteStride') or size; at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    raw = np.frombuffer(blob, 'u1')[at:at + step * (n - 1) + size]
    out = raw[np.arange(n)[:, None] * step + np.arange(size)].copy().view(dt).reshape(n, width).astype(float)
    return np.maximum(out / full, -1.0) if a.get('normalized') and full else out


def _matrix(n):
    import numpy as np
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    x, y, z, w = n.get('rotation', (0, 0, 0, 1)); M = np.eye(4)
    M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get('scale', (1, 1, 1)), float)
    M[:3, 3] = n.get('translation', (0, 0, 0)); return M


def expand_glb(src, out, js):
    """Writes a copy of the GLB in which every placement is a node. Returns False when the file has none."""
    nodes = js.get('nodes', []); many = [(n, n['extensions'][GLB_EXT]) for n in nodes if GLB_EXT in (n.get('extensions') or {}) and 'mesh' in n]
    if not many: return False
    with open(src, 'rb') as fh: b = fh.read()
    at = 20 + struct.unpack('<I', b[12:16])[0]; tail = b[at:]; blob = tail[8:]
    faces = 0; parent = {c: n for n in nodes for c in n.get('children', [])}
    for n, e in many:
        at_ = e.get('attributes') or {}
        try: val = {k: _numbers(js, blob, at_[g], w) for g, k, w in (('TRANSLATION', 'translation', 3), ('ROTATION', 'rotation', 4), ('SCALE', 'scale', 3)) if g in at_}
        except (KeyError, IndexError, ValueError): _bad(GLB_EXT)
        if not val or len({len(v) for v in val.values()}) != 1: _bad(GLB_EXT)
        count = len(next(iter(val.values()))); mesh = n.pop('mesh'); name = n.get('name') or js['meshes'][mesh].get('name') or 'part'
        faces += count * sum(js['accessors'][p.get('indices', p['attributes']['POSITION'])]['count'] // 3 for p in js['meshes'][mesh]['primitives'])
        if faces > MAX_FACES: too_many(MAX_FACES)
        del n['extensions'][GLB_EXT]
        if not n['extensions']: del n['extensions']
        me = next(i for i, x in enumerate(nodes) if x is n); M = _matrix(n); extras = {'extras': n['extras']} if 'extras' in n else {}
        new = [dict(name=f'{name}.{i + 1:03d}', mesh=mesh, matrix=(M @ _matrix({k: v[i] for k, v in val.items()})).T.ravel().tolist(), **extras) for i in range(count)]
        beside = [parent[me]['children']] if me in parent else [s['nodes'] for s in js.get('scenes', []) if me in s.get('nodes', [])]   # next to the node, as if the file had been written part by part
        if not n.get('children') and new:   # the node only held the array: the first placement takes its place
            n.clear(); n.update(new.pop(0))
        for at_list in beside: at_list += range(len(nodes), len(nodes) + len(new))
        nodes += new
    for k in ('extensionsUsed', 'extensionsRequired'):
        if k in js:
            js[k] = [x for x in js[k] if x != GLB_EXT]
            if not js[k]: del js[k]
    j = json.dumps(js).encode(); j += b' ' * (-len(j) % 4)
    with open(out, 'wb') as fh: fh.write(struct.pack('<4sIIII', b'glTF', 2, 20 + len(j) + len(tail), len(j), 0x4E4F534A) + j + tail)
    return True


def too_many(n): raise ValueError(f'자리 배열로 놓인 부품을 모두 펴면 면이 {n:,}개를 넘어 잴 수 없음 — 파일을 나눠 넣어 주세요')
