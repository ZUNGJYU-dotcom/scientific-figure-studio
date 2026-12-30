"""Audit named Blender mesh pairs in world and camera space, without editing a file.

Use Blender in background with --disable-autoexec on a trusted scene.
Pairs require either a directional gap, a specified contact or clear geometry.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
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
                    report["issues"].append("no verified vertex-to-face contact")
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


def inspect(plan):
    if set(plan) - {"pairs", "frames"} or not isinstance(plan.get("pairs"), list) or not plan["pairs"]:
        raise ValueError("Supply a nonempty list of pairs and optional sampled frames")
    scene = bpy.context.scene
    start, sub = scene.frame_current, scene.frame_subframe
    frames = plan.get("frames", [start])
    if not isinstance(frames, list) or not frames or not all(type(i) is int for i in frames):
        raise ValueError("frames must be a nonempty list of integer frame numbers")
    records = []
    try:
        for frame in frames:
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            cache = {}
            for pair in plan["pairs"]:
                row = check_pair(pair, cache, scene)
                records.append(dict(frame=frame, **row))
    finally:
        scene.frame_set(start, subframe=sub)
    return dict(ok=all(not r["issues"] for r in records), checks=records)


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
        raise RuntimeError("Geometry review required. See the named mesh pairs above.")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
