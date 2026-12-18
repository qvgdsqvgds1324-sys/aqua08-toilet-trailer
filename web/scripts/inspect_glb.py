"""Inspect the JSON chunk of a GLB: geometry, material and extension statistics."""
from __future__ import annotations
import json
import struct
import sys
from pathlib import Path


def inspect(path: Path):
    data = path.read_bytes()
    magic, version, total = struct.unpack_from('<4sII', data, 0)
    assert magic == b'glTF' and version == 2
    offset = 12
    n, typ = struct.unpack_from('<II', data, offset)
    offset += 8
    doc = json.loads(data[offset:offset + n].decode('utf-8'))
    print('GLB', path.name, 'bytes', len(data), 'version', version)
    print('asset', doc.get('asset'))
    print('extensionsUsed', doc.get('extensionsUsed'))
    print('extensionsRequired', doc.get('extensionsRequired'))
    print('scenes', len(doc.get('scenes', [])), 'nodes', len(doc.get('nodes', [])), 'meshes', len(doc.get('meshes', [])), 'materials', len(doc.get('materials', [])), 'textures', len(doc.get('textures', [])), 'images', len(doc.get('images', [])))
    total_tri = 0
    total_verts = 0
    for mesh in doc.get('meshes', []):
        for prim in mesh.get('primitives', []):
            attrs = prim.get('attributes', {})
            acc = doc['accessors']
            if 'indices' in prim:
                total_tri += acc[prim['indices']]['count'] // 3
            if 'POSITION' in attrs:
                total_verts += acc[attrs['POSITION']]['count']
    print('triangles (index count/3):', total_tri, 'vertices (per-primitive sum):', total_verts)
    print('materials:')
    for m in doc.get('materials', []):
        p = m.get('pbrMetallicRoughness', {})
        ex = m.get('extensions', {})
        print(' ', m.get('name'), 'base', [round(v, 4) for v in p.get('baseColorFactor', [1, 1, 1, 1])], 'metal', p.get('metallicFactor'), 'rough', p.get('roughnessFactor'), 'ext', list(ex.keys()), 'emissive', m.get('emissiveFactor'))
    print('extras', doc.get('extras') or doc.get('scenes', [{}])[0].get('extras'))
    return doc


if __name__ == '__main__':
    inspect(Path(sys.argv[1]))
