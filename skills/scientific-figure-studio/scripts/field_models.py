"""Render the research gallery sources in a clean Blender background process.

The thicknesses, object counts, rays and displacements are illustrative.
Labels stay in the accompanying native PowerPoint plans.
"""

import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mesh_check import Geometry, inspect
from png_source import picture_png
from student_models import studio_camera
from studies.common import Scene

from studies.catalog import CASES


def construct(key, name):
    module = importlib.import_module("studies." + CASES[key][0])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    drawing = Scene()
    getattr(module, key)(name, drawing)
    bpy.context.view_layer.update()
    return drawing


def extent(eye, drawing):
    sc = bpy.context.scene
    inverse = (-Vector(eye)).to_track_quat("-Z", "Y").inverted()
    xx, yy = [], []
    for start, end, _, _ in drawing.arrows:
        for pos in (start, end):
            p = inverse @ Vector(pos)
            xx.append(p.x)
            yy.append(p.y)
    for obj in sc.objects:
        if obj.hide_render or obj.type not in ("MESH", "CURVE", "SURFACE"):
            continue
        points = [inverse @ v for v in Geometry(sc, obj.name).verts]
        xx.extend(v.x for v in points)
        yy.extend(v.y for v in points)
    return min(xx), min(yy), max(xx), max(yy)


def camera(extents, eye, size):
    x0, y0, x1, y1 = zip(*extents)
    left, right, low, high = min(x0), max(x1), min(y0), max(y1)
    q = (-Vector(eye)).to_track_quat("-Z", "Y")
    center = q @ Vector(((right + left) / 2, (low + high) / 2, 0.0))
    span = max(right - left, (high - low) * size[0] / size[1]) * 1.091
    return center + Vector(eye), center, span


def render(args, key, name, drawing, view, size):
    target = args.out / (key + "-" + name)
    sc, cam = studio_camera(args, *view, size)

    def project(xyz):
        p = world_to_camera_view(sc, cam, Vector(xyz))
        return [round(p.x, 7), round(1 - p.y, 7)]

    labels = []
    targets = []
    for text, xyz, names, side, level in drawing.points:
        point = project(xyz)
        label = dict(text=text, at=point, side=side)
        if level is not None:
            label["level"] = level
        labels.append(label)
        targets.append(dict(name=text, at=point, objects=names))
    arrows = [
        {"start": project(a), "end": project(b), "color": color, "head": head}
        for a, b, color, head in drawing.arrows
    ]
    result = inspect(dict(pairs=drawing.checks, targets=targets)) if (drawing.checks or targets) else None
    meta = dict(
        scene=key,
        view=name,
        projection=dict(eye=list(view[0]), center=list(view[1]), width=view[2], size=size),
        labels=labels,
        arrows=arrows,
        geometry=result,
        checks=drawing.notes,
    )
    target.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf8")
    failed = [] if not result else [item for item in result["targets"] + result["checks"] if item["issues"]]
    print(
        "STUDY",
        target.name,
        "landmarks",
        len(targets),
        "relationships",
        len(drawing.checks),
        "supplementary",
        len(drawing.notes),
        "findings",
        len(failed),
        flush=True,
    )
    for issue in failed:
        print("INSPECT", target.name, issue, flush=True)
    if not args.check_only:
        if args.blend:
            bpy.ops.wm.save_as_mainfile(filepath=str(target.with_suffix(".blend")), compress=True)
        sc.render.filepath = str(target.with_suffix(".png"))
        bpy.ops.render.render(write_still=True)
        data, dims = picture_png(target.with_suffix(".png"))
        meta["png_sha256"] = hashlib.sha256(data).hexdigest()
        meta["size"] = dims
        target.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf8")
    return not failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subjects", nargs="+", choices=CASES, default=list(CASES))
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--scale", type=float, default=1)
    parser.add_argument("--gpu", choices=["OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"])
    parser.add_argument("--blend", action="store_true")
    parser.add_argument(
        "--check-only", action="store_true", help="Check the meshes and camera without rendering"
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Start Blender with --background --factory-startup, without a file.")
    if not 0.10 <= args.scale <= 3.0 or not 1 <= args.samples <= 8192:
        raise ValueError("Invalid resolution or sample count.")
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        raise ValueError("Use an empty output directory.")
    errors = []
    for key in dict.fromkeys(args.subjects):
        module, main_name, variants, front, side = CASES[key]
        comparison_size = (1980, 596) if key == "axon" else (1064, 798)
        for group, eye, size in [((main_name,), front, (1312, 1008)), (variants, side, comparison_size)]:
            extents = []
            for name in group:
                model = construct(key, name)
                extents.append(extent(eye, model))
            view = camera(extents, eye, size)
            for name in group:
                if len(group) > 1:
                    model = construct(key, name)
                if not render(args, key, name, model, view, size):
                    errors.append(key + "-" + name)
    if errors:
        raise ValueError("Review the named targets or contacts in " + ", ".join(errors))


if __name__ == "__main__":
    main()
