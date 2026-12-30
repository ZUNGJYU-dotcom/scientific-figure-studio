"""Bake a first-hit lookup for the original orthographic teaching models.

Run from a trusted model created by student_models.py. Uses no user photos.
New geometry, a different view or cropped art needs a new lookup.
"""
import bpy
from mathutils.bvhtree import BVHTree
from pathlib import Path
import sys
import json
from itertools import groupby


def bake(scene, width, height):
    """Rasterize geometric object IDs from the exact source camera."""
    if scene.camera.data.type != 'ORTHO' or scene.render.use_border:
        raise ValueError("Only full orthographic frames are supported by the classroom examples.")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from mesh_check import Geometry, camera_ray
    origin, direction, depth = camera_ray(scene, [0., 0.])
    step_x = (camera_ray(scene, [1., 0.])[0] - origin)/width
    step_y = (camera_ray(scene, [0., 1.])[0] - origin)/height
    vertex, triangle, object_id, names = [], [], [], [""]
    for ob in scene.objects:
        if ob.hide_render or ob.type not in ("MESH","CURVE","SURFACE"):
            continue
        target=Geometry(scene,ob.name)
        off=len(vertex)
        vertex.extend(target.verts)
        triangle.extend(tuple(i+off for i in t) for t in target.tris)
        label=ob.name.split('.')[0]
        if label not in names:
            names.append(label)
        object_id.extend([names.index(label)]*len(target.tris))
    tree=BVHTree.FromPolygons(vertex,triangle,all_triangles=True)
    rows=[]
    for y in range(height):
        start = origin+(y+.5)*step_y
        ids=[]
        for x in range(width):
            hit=tree.ray_cast(start+(x+.5)*step_x,direction,depth)[2]
            ids.append(0 if hit is None else object_id[hit])
        row=[]
        for code, group in groupby(ids):
            row.extend([len(list(group)),code])
        rows.append(row)
    return dict(width=width,height=height,names=names,rows=rows)


if __name__=="__main__":
    if not bpy.app.background:
        raise RuntimeError("Use Blender in background mode")
    output=Path(sys.argv[-1])
    sc=bpy.context.scene
    sc.frame_set(sc.frame_current)
    bpy.context.view_layer.update()
    data=bake(sc,sc.render.resolution_x//2,sc.render.resolution_y//2)
    with output.open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(data,separators=(',',':'))+'\n')
