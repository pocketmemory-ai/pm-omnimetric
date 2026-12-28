"""An input file may only use files from its own folder (and the folders below it).

A 3D file can name other files: USD layers, glTF buffers and pictures, OBJ materials. When such a name leads out of the
folder of the input file, the check stops and says which file it was; the file outside is not used in the result.
OMNIMETRIC_ALLOW_OUTSIDE=1 (command line: --allow-outside) turns this off for files you trust."""
import os, re
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname

ALLOW = 'OMNIMETRIC_ALLOW_OUTSIDE'


class Outside(ValueError): pass


def allowed(): return os.environ.get(ALLOW) == '1'


def _network(p): return p.replace('\\', '/').startswith('//')


def _tops(path): return {os.path.dirname(os.path.abspath(path)), os.path.dirname(os.path.realpath(path))}   # the input itself may be a link


def is_outside(p, path):
    """True when the existing file p is not under the folder of the input file path. Links are followed. A network name is never looked up."""
    if os.name == 'nt' and _network(p) and not any(_network(t) for t in _tops(path)): return True
    if not os.path.exists(p): return False
    real = os.path.normcase(os.path.realpath(p))
    for t in _tops(path):
        t = os.path.normcase(os.path.realpath(t))
        try:
            if os.path.commonpath([real, t]) == t: return False
        except ValueError: pass   # another drive
    return True


def _leads_out(p, path):
    """True when the name itself leads out of the folder of path. The disk is not asked, so it does not matter whether a file is there."""
    for t in _tops(path):
        t = os.path.normcase(os.path.abspath(t))
        try:
            if os.path.commonpath([os.path.normcase(os.path.abspath(p)), t]) == t: return False
        except ValueError: pass   # another drive
    return True


def refuse(names, path):
    raise Outside(f'{os.path.basename(path)} 이(가) 자기 폴더 밖의 파일을 가리켜서 읽지 않음: {", ".join(names[:3])}{" …" if len(names) > 3 else ""} — 필요한 파일을 같은 폴더에 두거나, 믿는 파일이면 --allow-outside 로 다시 실행해 주세요')


def _name(p): return os.path.basename(p.replace('\\', '/').rstrip('/'))


def gltf(js, path):
    """Buffers and pictures named by a glTF/GLB."""
    if allowed(): return
    out = []; base = os.path.dirname(os.path.abspath(path))
    buf = js.get('buffers') or []
    for i, x in enumerate(buf + (js.get('images') or [])):
        u = str(x.get('uri') or '').strip()
        if not u or u[:5].lower() == 'data:': continue
        ps = [url2pathname(urlparse(u).path)] if u[:5].lower() == 'file:' else [u, unquote(u)]
        ps = [p if _network(p) else os.path.join(base, p) for p in ps]
        if any(is_outside(p, path) or (i < len(buf) and _leads_out(p, path)) for p in ps): out.append(_name(unquote(u)))   # a missing picture outside is left out; without its buffer there is no shape
    if out: refuse(out, path)


def step(path):
    """Other STEP files a STEP assembly names (the reader opens them by itself)."""
    if allowed(): return
    out = []; seen = set(); todo = [os.path.abspath(path)]
    dec = lambda s: re.sub(r'\\X2\\((?:[0-9A-Fa-f]{4})*)\\X0\\|\\X\\([0-9A-Fa-f]{2})', lambda m: ''.join(chr(int(m[1][i:i + 4], 16)) for i in range(0, len(m[1]), 4)) if m[1] is not None else chr(int(m[2], 16)), s).replace('\\\\', '\\')
    while todo:
        f = todo.pop(); base = os.path.dirname(f)
        if f in seen: continue
        seen.add(f)
        with open(f, 'rb') as fh: b = fh.read()
        for m in re.finditer(rb"/\*.*?\*/|'([^']*)'", b[max(b.find(b'DATA;'), 0):], re.S):   # the header only says where the file was once saved
            if not m[1] or not (re.search(rb'[/\\:]', m[1]) or m[1].lower().endswith((b'.stp', b'.step'))): continue
            n = dec(re.sub(rb'[\r\n]', b'', m[1]).decode('utf-8', 'replace')); p = n if _network(n) else os.path.join(base, n)
            if _network(n) and not n.lower().endswith(('.stp', '.step')) or not _network(n) and not os.path.isfile(p): continue
            if is_outside(p, path): out.append(_name(n))
            else: todo.append(os.path.abspath(p))
    if out: refuse(sorted(set(out)), path)


def resolver(path):
    """For trimesh (OBJ, PLY, DAE, glTF): files outside are treated as not there and collected in .out."""
    from trimesh.resolvers import FilePathResolver

    class Own(FilePathResolver):
        out = []

        def get(self, name):
            n = name.strip()
            if not allowed() and is_outside(n if _network(n) else os.path.join(self.parent, n), path):
                if not _network(n): self.out.append(_name(n))   # a network name in an OBJ is usually a leftover from the author's PC
                raise FileNotFoundError(_name(n))
            return super().get(name)
    r = Own(path); r.out = []; r.allow_anywhere = allowed()   # trimesh 5 has its own limit
    return r


def usd_layers(path):
    """Open the layers a USD file uses one by one, before the stage is made, and stop at the first one outside. Returns the layers (kept open)."""
    from pxr import Ar, Sdf, Tf
    held, seen, todo = [], set(), [path]
    if allowed(): return held
    while todo:
        try: layer = Sdf.Layer.FindOrOpen(todo.pop())
        except Tf.ErrorException: continue   # a damaged file is reported when the stage is opened
        if not layer or layer.identifier in seen: continue
        seen.add(layer.identifier); held.append(layer); out = []
        for p in layer.GetCompositionAssetDependencies():
            if not p or p[0] == '`': continue   # a name built from variables: usd_used() looks at what was really used
            f = p if _network(p) else Sdf.ComputeAssetPathRelativeToLayer(layer, p)
            f = f.split(":SDF_FORMAT_ARGS:")[0]; disk = Ar.SplitPackageRelativePathOuter(f)[0] if Ar.IsPackageRelativePath(f) else f
            if is_outside(disk, path): out.append(_name(disk))
            else: todo.append(f)
        if out: refuse(out, path)
    return held


def usd_used(stage, path):
    """Second look at the opened stage: every layer it really uses."""
    if allowed(): return
    from pxr import Ar
    out = []
    for x in stage.GetUsedLayers(True):
        p = x.realPath
        if p and is_outside(Ar.SplitPackageRelativePathOuter(p)[0] if Ar.IsPackageRelativePath(p) else p, path): out.append(_name(p))
    if out: refuse(sorted(out), path)
