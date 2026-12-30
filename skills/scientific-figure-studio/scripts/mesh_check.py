"""Audit named Blender mesh pairs in world and camera space, without editing a file.

Use Blender in background with --disable-autoexec on a trusted scene.
Check a directional gap, contact, clearance or visible object at a label point.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def numeric(value, label):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{label} must be nonnegative and finite")
    return value


class Geometry:
    def __init__(self, scene, name):
        obj = scene.objects.get(name)
        if obj is None:
            raise ValueError(f"Object {name!r} does not exist in this scene")
        if obj.type not in ("MESH", "CURVE", "SURFACE", "FONT"):
            raise ValueError(f"Object {name!r} cannot be evaluated as a mesh")
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            self.verts = [evaluated.matrix_world @ v.co for v in mesh.vertices]
            mesh.calc_loop_triangles()
            self.tris = [tuple(t.vertices) for t in mesh.loop_triangles]
        finally:
            evaluated.to_mesh_clear()
        if not self.verts or not self.tris:
            raise ValueError(f"Empty mesh for {name!r}")
        self.box = intervals(self.verts)
        self._bvh = None
        self._image = None

    def bvh(self):
        if self._bvh is None:
            self._bvh = BVHTree.FromPolygons(self.verts, self.tris, all_triangles=True)
        return self._bvh

    def image(self, scene):
        if self._image is None:
            if scene.camera is None or scene.camera.data.type not in ("PERSP", "ORTHO"):
                raise ValueError("Choose an orthographic or perspective camera")
            pts = [world_to_camera_view(scene, scene.camera, v) for v in self.verts]
            if min(p.z for p in pts) <= 0:
                raise ValueError("Projection includes points behind the camera")
            self._image = intervals(pts)
        return self._image


def intervals(vertices):
    return [(min(p[i] for p in vertices), max(p[i] for p in vertices)) for i in range(3)]


def separation(a, b):
    """Signed coordinate gap. A negative value means the projected intervals overlap."""
    return max(a[0]-b[1], b[0]-a[1])


def support_contact(first, second, axis, tolerance):
    """Two narrow strips can cross face to face with no vertex over the other.

    Test the actual edges of evaluated triangles at the opposing extrema. Only
    count a projected crossing when the interpolated heights agree as well.
    """
    i,j = (axis+1)%3, (axis+2)%3
    def edges_at(obj, side):
        height = obj.box[axis][side]
        seen = set()
        for tri in obj.tris:
            for a,b in zip(tri, tri[1:]+tri[:1]):
                key=(min(a,b),max(a,b))
                if key in seen:
                    continue
                seen.add(key)
                a,b=obj.verts[a],obj.verts[b]
                if max(abs(a[axis]-height),abs(b[axis]-height)) <= tolerance+1e-7:
                    yield a,b
    edges=list(edges_at(second,0))
    candidates=0
    for a,b in edges_at(first,1):
        for c,d in edges:
            candidates+=1
            if candidates>1000000:
                return None
            if any(max(a[k],b[k])<min(c[k],d[k]) or max(c[k],d[k])<min(a[k],b[k]) for k in (i,j)):
                continue
            ab,cd,ac=b-a,d-c,c-a
            div=ab[i]*cd[j]-ab[j]*cd[i]
            if abs(div)<1e-12:
                continue
            u=(ac[i]*cd[j]-ac[j]*cd[i])/div
            v=(ac[i]*ab[j]-ac[j]*ab[i])/div
            if not (0<=u<=1 and 0<=v<=1):
                continue
            delta=abs(a[axis]+u*ab[axis]-c[axis]-v*cd[axis])
            if delta<=tolerance+1e-6:
                return delta
    return None


def check_pair(spec, cached, scene):
    rule = spec.get("rule")
    if rule not in ("gap", "touch", "clear"):
        raise ValueError("Expected gap, touch or clear")
    allowed = {"a", "b", "rule", "projection"}
    if rule == "gap":
        allowed.update(("axis", "min"))
    if rule == "touch":
        allowed.update(("axis", "tolerance"))
    if set(spec) - allowed:
        raise ValueError(f"Unknown properties {sorted(set(spec)-allowed)}")
    a, b = spec["a"], spec["b"]
    if a == b:
        raise ValueError("A pair must refer to two distinct objects")
    for name in [a, b]:
        if name not in cached:
            cached[name] = Geometry(scene, name)
    first, second = cached[a], cached[b]
    report = dict(a=a, b=b, rule=rule, issues=[])
    if rule == "clear":
        gaps = [separation(p, q) for p, q in zip(first.box, second.box)]
        if max(gaps) > 1e-6:
            report.update(test="disjoint bounds", lower_bound=max(gaps))
        elif first.bvh().overlap(second.bvh()):
            report["issues"].append("surface intersection or unintended contact")
        else:
            # A closed solid may fully contain another without surface crossings.
            report["issues"].append("nested or interleaved bounds, inspect containment")
    else:
        if spec.get("axis") not in ("x", "y", "z"):
            raise ValueError("For a gap or touch, specify the world axis x, y or z")
        axis = "xyz".index(spec["axis"])
        distance = second.box[axis][0] - first.box[axis][1]
        report.update(axis=spec["axis"], gap=distance)
        if rule == "gap":
            threshold = numeric(spec["min"], "min")
            if distance < threshold-1e-6 or distance <= 0:
                report["issues"].append("insufficient axial clearance")
        else:
            tol = numeric(spec.get("tolerance", 1e-4), "tolerance")
            if abs(distance) > tol:
                report["issues"].append("gap or penetration at intended contact")
            else:
                # Require an actual witness at one of the two opposing faces.
                # Lateral offset can pass the one-dimensional gap test.
                errors = []
                for u, v, side in [(first, second, 1), (second, first, 0)]:
                    at = u.box[axis][side]
                    errors.extend(v.bvh().find_nearest(p)[3] for p in u.verts
                                  if abs(p[axis]-at) <= tol+1e-7)
                if not errors or min(errors) > tol+1e-6:
                    edge_distance=support_contact(first,second,axis,tol)
                    if edge_distance is None:
                        report["issues"].append("no verified vertex-to-face contact")
                    else:
                        errors.append(edge_distance)
                        report["witness"]="crossing support edges"
                if errors:
                    report["witness_distance"] = min(errors)
    if "projection" in spec:
        p = spec["projection"]
        if set(p) != {"axis", "min"} or p["axis"] not in ("x", "y"):
            raise ValueError("Projection needs axis and min (fraction of image size)")
        idx = "xy".index(p["axis"])
        margin = numeric(p["min"], "projection.min")
        distance = separation(first.image(scene)[idx], second.image(scene)[idx])
        report.update(image_gap=distance)
        if distance < margin:
            report["issues"].append("projected occlusion or insufficient image clearance")
    return report


def camera_ray(scene, uv):
    """Full uncropped camera frame. Coordinates are normalized from top left."""
    if not isinstance(uv, list) or len(uv) != 2 or any(
            type(t) not in (float, int) or not 0 <= t <= 1 for t in uv):
        raise ValueError("A target needs an [x, y] pair in the range 0 to 1")
    if scene.render.use_border:
        raise ValueError("Disable the render border and use full-frame target coordinates")
    if scene.camera is None:
        raise ValueError("Set the active camera before checking targets")
    camera = scene.camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
    if camera.data.type not in ("ORTHO", "PERSP"):
        raise ValueError("Targets require an orthographic or perspective camera")
    frame = camera.data.view_frame(scene=scene)
    (x0, x1), (y0, y1), _ = intervals(frame)
    point = Vector((x0+(x1-x0)*uv[0], y1-(y1-y0)*uv[1], frame[0].z))
    if camera.data.type == "ORTHO":
        start, direction = Vector((point.x, point.y, 0)), Vector((0, 0, -1))
    else:
        start, direction = Vector((0, 0, 0)), point.normalized()
    near, far = (z / -direction.z for z in (camera.data.clip_start, camera.data.clip_end))
    pose = camera.matrix_world.normalized()
    return pose @ (start+near*direction), (pose.to_3x3() @ direction).normalized(), far-near


def check_targets(scene, targets, cache):
    """Find the first renderable geometric surface along each labelled ray.

    Treat transparent surfaces as physical surfaces. Instances, compositing and
    shader visibility still need inspection in the rendered image.
    """
    rays = []
    for mark in targets:
        if not isinstance(mark, dict) or set(mark) != {"name", "at", "objects"}:
            raise ValueError("Each target needs name, at and objects")
        if not isinstance(mark["name"], str) or not mark["name"].strip():
            raise ValueError("Provide a label for each target")
        if not isinstance(mark["objects"], list) or not mark["objects"]:
            raise ValueError("List one or more expected object names")
        for key in mark["objects"]:
            if not isinstance(key, str) or scene.objects.get(key) is None:
                raise ValueError(f"Unknown expected object {key!r}")
        origin, direction, depth = camera_ray(scene, mark["at"])
        rays.append([origin, direction, depth, None])
    if not rays:
        return []
    for obj in scene.objects:
        if (obj.type not in ("MESH", "CURVE", "SURFACE", "FONT") or obj.hide_render
                or not getattr(obj, "visible_camera", True)):
            continue
        # Reuse evaluated pair geometry. Release unregistered geometry as we go.
        geom = cache.get(obj.name) or Geometry(scene, obj.name)
        tree = geom.bvh()
        for ray in rays:
            loc, normal, face, depth = tree.ray_cast(ray[0], ray[1], ray[2])
            if face is not None and depth < ray[2]:
                ray[2:] = [depth, obj.name]
    report = []
    for mark, ray in zip(targets, rays):
        hit = ray[3]
        issues = []
        if hit is None:
            issues.append("anchor misses every evaluated surface")
        elif hit not in mark["objects"]:
            issues.append("another object is visible at the callout target")
        report.append(dict(name=mark["name"], at=mark["at"], expected=mark["objects"],
                           first_hit=hit, issues=issues))
    return report


def inspect(plan):
    if not isinstance(plan, dict) or set(plan) - {"pairs", "frames", "targets"}:
        raise ValueError("Expected pairs, targets and optional frames")
    pairs, targets = plan.get("pairs", []), plan.get("targets", [])
    if not isinstance(pairs, list) or not isinstance(targets, list) or not (pairs or targets):
        raise ValueError("Supply nonempty pairs or targets and optional sampled frames")
    scene = bpy.context.scene
    start, sub = scene.frame_current, scene.frame_subframe
    frames = plan.get("frames", [start])
    if not isinstance(frames, list) or not frames or not all(type(i) is int for i in frames):
        raise ValueError("frames must be a nonempty list of integer frame numbers")
    records, marks = [], []
    try:
        for frame in frames:
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            cache = {}
            for pair in pairs:
                row = check_pair(pair, cache, scene)
                records.append(dict(frame=frame, **row))
            marks.extend(dict(frame=frame, **row) for row in check_targets(scene, targets, cache))
    finally:
        scene.frame_set(start, subframe=sub)
    return dict(ok=all(not r["issues"] for r in records+marks), checks=records, targets=marks)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if not bpy.app.background:
        raise RuntimeError("Run in a separate Blender background process.")
    result = inspect(json.loads(args.plan.read_text(encoding="utf-8-sig")))
    text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    if args.out:
        with args.out.open("x", encoding="utf-8") as out:
            out.write(text+"\n")
    print(text)
    if not result["ok"]:
        raise RuntimeError("Geometry review required. See the named pairs and targets above.")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
