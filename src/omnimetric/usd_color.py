"""Colors of a USD file from its standard materials: UsdPreviewSurface with a picture (UsdUVTexture) and the UVs it is laid on with.

Used only when every material that is bound to a mesh could be read and at least one has a picture; otherwise the file is handled as
before (displayColor only), so that a material that was not understood never looks like a changed color."""
import io, os
import numpy as np
from . import folder


def _source(inp):
    """(value, shader it comes from, output name of that shader) of a shader input; follows the inputs of materials and node graphs."""
    from pxr import UsdShade
    got = UsdShade.Utils.GetValueProducingAttributes(inp) if inp else []
    if not got: return None, None, None
    name, kind = UsdShade.Utils.GetBaseNameAndType(got[0].GetName())
    if kind == UsdShade.AttributeType.Output: return None, UsdShade.Shader(got[0].GetPrim()), name
    return got[0].Get(), None, None


def _value(sh, name, default):
    v = _source(sh.GetInput(name))[0]; return default if v is None else v


class _Unread(Exception): pass
class _Broken(_Unread): pass   # the picture file is not there: a viewer shows no picture either


class Colors:
    def __init__(self, path):
        self.path = path; self.groups, self.of, self.pics, self.unread, self.broken = [None], {}, {}, [], []   # group 0: no material, the displayColor counts
        self.g, self.uv = [], []

    def _picture(self, asset):
        from PIL import Image
        from pxr import Ar
        p = asset.resolvedPath if asset else ''; name = os.path.basename((asset.path if asset else '').rstrip(']')) or 'texture'
        if p in self.pics: return self.pics[p]
        if asset and '<UDIM>' in asset.path: raise _Unread(name)
        if not p: raise _Broken(name)
        file = p.split('[')[0] if '.usdz[' in p.lower() else p
        if not folder.allowed() and folder.is_outside(file, self.path): raise _Unread(name + ' (outside the folder)')
        try: img = np.asarray(Image.open(io.BytesIO(bytes(Ar.GetResolver().OpenAsset(Ar.ResolvedPath(p)).GetBuffer()))).convert('RGB'))
        except Exception: raise _Unread(name) from None
        self.pics[p] = img; return img

    def _read(self, mat):
        """(picture or None, color factor, UV name, UV transform)"""
        sh = mat.ComputeSurfaceSource()[0]
        if not sh or sh.GetIdAttr().Get() != 'UsdPreviewSurface': raise _Unread(mat.GetPrim().GetName())
        v, tex, out = _source(sh.GetInput('diffuseColor'))
        if tex is None:
            v = np.asarray((0.18, 0.18, 0.18) if v is None else v, float)
            if (mat.GetPrim().GetStage().GetRootLayer().customLayerData or {}).get('pm:diffuseColorSpace') == 'srgb': v = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)   # files of PM AutoTwin Studio say so when their plain colors are not linear
            return None, v, None, None
        kind = tex.GetIdAttr().Get()
        if kind == 'UsdPrimvarReader_float3' and str(_value(tex, 'varname', '')) == 'displayColor': return None
        scale, bias = (np.asarray(_value(tex, k, d), float)[:3] for k, d in (('scale', (1,) * 4), ('bias', (0,) * 4)))
        if kind != 'UsdUVTexture' or out != 'rgb' or bias.any() or str(_value(tex, 'sourceColorSpace', 'auto')) == 'raw': raise _Unread(mat.GetPrim().GetName())
        rd = _source(tex.GetInput('st'))[1]; move = None
        if rd and rd.GetIdAttr().Get() == 'UsdTransform2d':
            r = np.radians(float(_value(rd, 'rotation', 0.0)))
            move = np.asarray(_value(rd, 'scale', (1, 1)), float), np.array([[np.cos(r), np.sin(r)], [-np.sin(r), np.cos(r)]]), np.asarray(_value(rd, 'translation', (0, 0)), float)
            rd = _source(rd.GetInput('in'))[1]
        if not rd or rd.GetIdAttr().Get() != 'UsdPrimvarReader_float2': raise _Unread(mat.GetPrim().GetName())
        return self._picture(_source(tex.GetInput('file'))[0]), scale, str(_value(rd, 'varname', 'st')), move

    def _group(self, mat):
        k = str(mat.GetPath()) if mat else None
        if k is None: return 0
        if k not in self.of:
            try: got = self._read(mat)
            except _Unread as e: (self.broken if isinstance(e, _Broken) else self.unread).append(str(e)); got = None
            self.of[k] = 0 if got is None else len(self.groups)
            if got is not None: self.groups.append(got)
        return self.of[k]

    def add(self, p, cnt, idx, cor, npts):
        """One mesh, triangles in the order of `cor` (positions in faceVertexIndices)."""
        from pxr import UsdGeom, UsdShade
        api = UsdShade.MaterialBindingAPI(p); per = np.full(len(cnt), self._group(api.ComputeBoundMaterial()[0]))
        for s in api.GetMaterialBindSubsets():
            at = np.asarray(s.GetIndicesAttr().Get() or [], np.int64); at = at[(at >= 0) & (at < len(per))]
            mat = UsdShade.MaterialBindingAPI(s.GetPrim()).ComputeBoundMaterial()[0]
            if mat: per[at] = self._group(mat)
        g = np.repeat(per, np.maximum(cnt - 2, 0)); uv = np.zeros((len(cor), 3, 2)) if any(self.groups[k] and self.groups[k][0] is not None for k in np.unique(g)) else None
        for k in np.unique(g) if uv is not None else ():
            if not self.groups[k] or self.groups[k][0] is None: continue
            name, move = self.groups[k][2:]; pv = UsdGeom.PrimvarsAPI(p).FindPrimvarWithInheritance(name); u = pv.ComputeFlattened() if pv and pv.HasValue() else None
            u = None if u is None else np.asarray(u, float).reshape(len(u), -1)[:, :2]; m = g == k
            if u is not None and pv.GetInterpolation() in ('vertex', 'varying') and len(u) == npts: c = u[idx[cor[m]]]
            elif u is not None and pv.GetInterpolation() == 'faceVarying' and len(u) == len(idx): c = u[cor[m]]
            else: self.broken.append(p.GetName()); continue   # no UVs to lay the picture on
            uv[m] = c if move is None else (c * move[0]) @ move[1] + move[2]
        self.g.append(g); self.uv.append(uv)

    def result(self, plain=False):
        """dict(g=group per triangle, uv=UV per triangle corner, groups) or None. plain: also when no material has a picture."""
        if self.unread or self.broken or not any(x and (plain or x[0] is not None) for x in self.groups): return None
        return dict(g=np.concatenate(self.g), uv=np.concatenate([np.zeros((len(g), 3, 2)) if u is None else u for g, u in zip(self.g, self.uv)]), groups=self.groups)


def take(mat, keep): return None if mat is None else dict(mat, g=mat['g'][keep], uv=mat['uv'][keep])


def paint(mat, fi, bary, c, sample):
    """Replaces the colors c of surface points (triangle fi, weights bary) that lie on a material."""
    g = mat['g'][fi]; uv = None
    for k in np.unique(g):
        if not k: continue
        tex, fac = mat['groups'][k][:2]; m = g == k
        if tex is None: c[m] = fac; continue
        if uv is None: uv = (mat['uv'][fi] * bary[:, :, None]).sum(1)
        c[m] = sample(tex, uv[m]) / 255.0 * fac
    return c


def write_glb(V, F, C, mat, out):
    """A GLB with the pictures (at most 1024 pixels), for the color pictures of the report."""
    import trimesh
    from PIL import Image
    sc = trimesh.Scene()
    for k in np.unique(mat['g']):
        f = np.flatnonzero(mat['g'] == k); v = F[f].reshape(-1); tri = np.arange(len(v)).reshape(-1, 3); tex, fac = mat['groups'][k][:2] if k else (None, None)
        if tex is None: vis = trimesh.visual.ColorVisuals(vertex_colors=(np.clip(C[v] if fac is None else np.tile(fac, (len(v), 1)), 0, 1) * 255).astype(np.uint8))
        else:
            im = Image.fromarray(tex); im.thumbnail((1024, 1024))
            vis = trimesh.visual.TextureVisuals(uv=mat['uv'][f].reshape(-1, 2), material=trimesh.visual.material.PBRMaterial(baseColorTexture=im, baseColorFactor=[*np.clip(fac, 0, 1), 1.0], metallicFactor=0.0))
        sc.add_geometry(trimesh.Trimesh(V[v], tri, visual=vis, process=False))
    sc.export(out)
