"""Build original teaching components and a two-state optical flexure in Blender.

The orange line shows a fiber on an exposed face, not measured light intensity.
Positions are illustrative. Use a fresh background Blender process.
"""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh_check import Geometry, inspect
from spring_scene import box, finish, paint, post, rod, wire
from student_models import paints, studio_camera

VIEWS = (
    "pad_rest",
    "pad_pressed",
    "round_tip",
    "flat_tip",
    "rails",
    "backing",
    "straight",
    "hairpin",
    "one_core",
    "two_cores",
    "led",
    "lens",
    "diode",
    "amplifier",
)


def finishes():
    m = paints()
    m["amber"] = paint("Amber glass", "FF8F32", 0.21, 0.25)
    m["deep"] = paint("Indigo", "254A88", 0.19, 0.40)
    m["epoxy"] = paint("Epoxy", "2ABCAF", 0.23, 0.16)
    m["signal"] = paint("Fiber jacket", "F78532", 0.22, 0.33)
    m["glass"] = paint("Glass", "40D6D6", 0.13, 0.1)
    for key, energy in (("amber", 0.47), ("signal", 0.35)):
        shader = m[key].node_tree.nodes.get("Principled BSDF")
        shader.inputs["Emission Color"].default_value = shader.inputs["Base Color"].default_value
        shader.inputs["Emission Strength"].default_value = energy
    for key in ("glass", "amber", "epoxy"):
        shader = m[key].node_tree.nodes.get("Principled BSDF")
        shader.inputs["Coat Weight"].default_value = 0.46
        shader.inputs["Coat Roughness"].default_value = 0.12
    matte = m["deep"].node_tree.nodes.get("Principled BSDF")
    matte.inputs["Roughness"].default_value = 0.46
    matte.inputs["Metallic"].default_value = 0.15
    m["glass"].node_tree.nodes.get("Principled BSDF").inputs["Transmission Weight"].default_value = 0.25
    return m


def sphere(name, center, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=80, ring_count=48, location=center)
    obj = bpy.context.object
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, material)


def contact_tools(m, mode, bottom=0.0, x=0.0, y=0.0):
    def disc(title, a, b, r, color, bevel=0.017):
        post(title, x, y, a + bottom, b + bottom, r, m[color], bevel)

    if mode == "round_tip":
        cap("Ball", 0.5, bottom + 0.5, m["white"], math.acos(0.86), math.pi)
        disc("Spindle", 1, 1.37, 0.37, "steel")
        disc("Seat", 0.93, 1, 0.31, "gold", 0.01)
        z = 1.37
    else:
        disc("Punch", 0, 0.32, 0.54, "alloy", 0.027)
        disc("Skirt", 0.32, 0.43, 0.565, "copper")
        disc("Spindle", 0.43, 0.75, 0.415, "steel")
        z = 0.75
    disc("Collar", z, z + 0.26, 0.585, "graphite", 0.036)
    disc("Trim", z + 0.26, z + 0.335, 0.55, "gold", 0.01)
    disc("Barrel", z + 0.335, z + 0.65, 0.482, "anodized", 0.035)
    disc("Shaft", z + 0.65, z + 1.02, 0.31, "steel", 0.019)


def support(m, solid=False):
    box("Base", (0, 0, 0.125), (6.17, 2.62, 0.25), m["graphite"], 0.069)
    if solid:
        box("Backing", (0, 0, 0.705), (5.79, 2.34, 0.91), m["anodized"], 0.078)
    else:
        for i, x in enumerate((-2.595, 2.595), 1):
            box("Rail " + str(i), (x, 0, 0.705), (0.60, 2.34, 0.91), m["anodized"], 0.04)
            box("Insert " + str(i), (x, -1.181, 0.705), (0.38, 0.022, 0.17), m["graphite"], 0.009)


def ribbon(m, pressed):
    """Sweep the cutaway pad and its exposed, flush fiber along a common section law."""
    support(m)
    amount = 0.70 if pressed else 0.0

    def sag(x):
        t = min(1.0, max(0.0, (abs(x) - 0.57) / 1.71))
        return -amount * (1 - t * t * (3 - 2 * t))

    # A flat contact patch and flat seats meet smooth flexural transitions.
    def sweep(name, xs, loop, material, bevel):
        n = len(loop)
        verts = [(x, y, z + sag(x)) for x in xs for y, z in loop]
        faces = [tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts)))]
        for j in range(len(xs) - 1):
            for k in range(n):
                a, b = j * n + k, j * n + (k + 1) % n
                faces.append((a, b, b + n, a + n))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        finish(ob, name, material, bevel)
        return ob

    front = -1.05
    z = 1.49
    # The semicircular channel is cut into the volume. The fiber has a small
    # radial allowance and never pushes through the opaque pad geometry.
    channel = [
        (front + 0.119 * math.sin(i * math.pi / 24), z + 0.119 * math.cos(i * math.pi / 24))
        for i in range(25)
    ]
    contour = [(front, 1.16), (1.05, 1.16), (1.05, 1.82), (front, 1.82)] + channel
    xs = [i * 0.03 for i in range(-99, 100)]
    sweep("Flexure", xs, contour, m["rubber"], 0.012)
    skin = [(front, 1.82), (1.05, 1.82), (1.05, 1.925), (front, 1.925)]
    sweep("Contact film", xs, skin, m["soft"], 0.016)
    clad = [
        (front + 0.10 * math.cos(i * math.pi / 32), z + 0.10 * math.sin(i * math.pi / 32))
        for i in range(64)
    ]
    sweep("Optical fiber", [-3.25] + xs + [3.25], clad, m["signal"], 0)
    for side in (-1, 1):
        for name, a, b, rad, key in [
            ("Ferrule", 3.25, 3.42, 0.20, "steel"),
            ("Boot", 3.42, 3.71, 0.23, "graphite"),
            ("Rim", 3.71, 3.78, 0.21, "gold"),
        ]:
            rod(name, (side * a, front, z), (side * b, front, z), rad, m[key])
    floor = 1.925 - amount + (0.51 if not pressed else 0)
    contact_tools(m, "flat_tip", floor)
    return {
        "fiber": ((1.26, front - 0.1, z + sag(1.26)), ["Optical fiber"]),
        "support": ((-2.59, -1.155, 0.93), ["Rail 1"]),
        "probe": ((0, -0.48, floor + 0.18), ["Punch"]),
        "pad": ((1.66, 0.0, 1.925 + sag(1.66)), ["Contact film"]),
    }


def path_model(m, loop):
    box("Carrier", (0, 0, 0.16), (5.7, 2.65, 0.32), m["graphite"], 0.08)
    box("Surface", (0, 0, 0.37), (5.54, 2.5, 0.10), m["soft"], 0.04)
    z = 0.545
    if loop:
        pts = (
            [(-2.86, -0.74, z)]
            + [
                (1.48 + 0.74 * math.sin(j * math.pi / 90), -0.74 * math.cos(j * math.pi / 90), z)
                for j in range(91)
            ]
            + [(-2.86, 0.74, z)]
        )
        ends = [(-1, -0.74), (-1, 0.74)]
    else:
        pts = [(-2.86, 0, z), (2.86, 0, z)]
        ends = [(-1, 0), (1, 0)]
    wire("Guide", pts, 0.125, m["signal"])
    for side, y in ends:
        rod("Sleeve", (2.86 * side, y, z), (3.09 * side, y, z), 0.19, m["anodized"])
        rod("Ring", (3.09 * side, y, z), (3.20 * side, y, z), 0.18, m["gold"])


def section(m, count):
    # End-face diagram. Slightly raised disks mark the core cross sections.
    for name, a, b, r, key in [
        ("Jacket", -1.87, 0.49, 0.91, "anodized"),
        ("Stripe", 0.49, 0.62, 0.903, "gold"),
        ("Collar", 0.62, 1.14, 0.918, "graphite"),
        ("Rim", 1.14, 1.30, 0.905, "anodized"),
        ("Cladding", 1.30, 1.59, 0.759, "white"),
    ]:
        rod(name, (a, 0, 0), (b, 0, 0), r, m[key], 0.04)
    for x in [0.0] if count == 1 else [-0.325, 0.325]:
        rod("Core rim", (1.59, x, 0), (1.616, x, 0), 0.263, m["copper"], 0.006)
        rod("Core", (1.616, x, 0), (1.64, x, 0), 0.209, m["amber"], 0.006)


def component(m, view):
    if view == "lens":
        # A biconvex lens held at its rim. The optical axis runs along y.
        verts = []
        n = 96
        rings = [(0.946, -0.265), (1.19, -0.265), (1.19, 0.265), (0.946, 0.265)]
        for radius, y in rings:
            verts.extend(
                (radius * math.cos(i * math.tau / n), y, radius * math.sin(i * math.tau / n))
                for i in range(n)
            )
        faces = []
        for j in range(4):
            for k in range(n):
                a = j * n + k
                b = j * n + (k + 1) % n
                offset = ((j + 1) % 4 - j) * n
                faces.append((a, a + offset, b + offset, b))
        mesh = bpy.data.meshes.new("Lens cell")
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        ob = bpy.data.objects.new("Lens cell", mesh)
        bpy.context.scene.collection.objects.link(ob)
        finish(ob, "Lens cell", m["graphite"], 0.045)
        sphere("Lens", (0, 0, 0), (0.945, 0.427, 0.945), m["glass"])
        for y in [-0.254, 0.254]:
            bpy.ops.mesh.primitive_torus_add(
                major_radius=1.06,
                minor_radius=0.035,
                major_segments=96,
                minor_segments=16,
                location=(0, y, 0),
                rotation=(math.pi / 2, 0, 0),
            )
            finish(bpy.context.object, "Retaining ring", m["gold"])
        return
    if view == "led":
        post("Lead frame", 0, 0, 0, 0.21, 0.94, m["gold"], 0.052)
        post("Package", 0, 0, 0.21, 0.54, 0.89, m["white"], 0.06)
        post("Cup", 0, 0, 0.54, 0.61, 0.70, m["copper"])
        # A hemispherical dome with a closed bottom.
        for x in (-0.425, 0.425):
            box("Pin", (x, 0, -0.646), (0.175, 0.21, 1.292), m["steel"], 0.026)
        cap("Dome", 0.628, 0.61, m["amber"], 0, math.pi / 2)
        return
    if view == "diode":
        box("Housing", (0, 0, 0.344), (3.34, 2.65, 0.688), m["white"], 0.12)
        box("Window frame", (0, 0, 0.76), (2.89, 2.22, 0.144), m["graphite"], 0.054)
        box("Active area", (0, 0, 0.866), (2.44, 1.79, 0.068), m["deep"], 0.027)
        for x in (-1.13, 1.13):
            box("Bond pad", (x, 0, 0.908), (0.10, 1.58, 0.016), m["gold"], 0.006)
        for y in (-0.54, -0.18, 0.18, 0.54):
            box("Contact track", (0, y, 0.906), (2.16, 0.033, 0.012), m["gold"], 0.004)
        for x in (-1, 1):
            for y in (-0.74, 0.74):
                box("Lead", (x * 1.927, y, 0.29), (0.514, 0.405, 0.12), m["gold"], 0.027)
        return
    box("Circuit board", (0, 0, 0.10), (4.73, 3.46, 0.20), m["anodized"], 0.072)
    box("IC", (0, 0, 0.69), (3.43, 1.62, 0.74), m["graphite"], 0.087)
    post("Pin one", -1.29, -0.45, 1.06, 1.084, 0.118, m["soft"])
    for j in range(4):
        x = -1.254 + 0.836 * j
        for side in (-1, 1):
            box("Pad", (x, side * 1.36, 0.228), (0.46, 0.57, 0.056), m["gold"], 0.024)
            box("Foot", (x, side * 1.37, 0.325), (0.30, 0.40, 0.138), m["steel"], 0.03)
            box("Lead", (x, side * 1.102, 0.467), (0.30, 0.136, 0.422), m["steel"], 0.03)
            box("Finger", (x, side * 0.922, 0.609), (0.30, 0.224, 0.138), m["steel"], 0.022)


def cap(name, r, z, material, start, stop):
    """A lathed portion of a sphere. Angles are measured from its north pole."""
    n = 80
    verts = [(0, 0, z + r * math.cos(start))]
    rings = []
    for j in range(1 if start == 0 else 0, 33 if stop != math.pi else 32):
        theta = start + (stop - start) * j / 32
        rings.append(len(verts))
        for i in range(n):
            phi = i * math.tau / n
            verts.append(
                (
                    r * math.sin(theta) * math.cos(phi),
                    r * math.sin(theta) * math.sin(phi),
                    z + r * math.cos(theta),
                )
            )
    verts.append((0, 0, z + r * math.cos(stop)))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((0, rings[0] + i, rings[0] + j))
        for a, b in zip(rings, rings[1:]):
            faces.append((a + i, b + i, b + j, a + j))
        faces.append((len(verts) - 1, rings[-1] + j, rings[-1] + i))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    finish(ob, name, material)


def evaluate_pad(scene, camera, marks, pressed):
    targets = []
    for name, (point, objects) in marks.items():
        a = world_to_camera_view(scene, camera, Vector(point))
        targets.append(dict(name=name, objects=objects, at=[round(a.x, 6), round(1 - a.y, 6)]))
    pairs = [dict(a="Base", b="Flexure", axis="z", rule="gap", min=0.20)]
    # The pad bends. Its global upper bound is at the supports and cannot
    # stand in for the local elevation under the circular foot.
    for n in (1, 2):
        pairs.append(dict(a="Base", b=f"Rail {n}", rule="touch", axis="z"))
    report = inspect({"targets": targets, "pairs": pairs})
    film = Geometry(scene, "Contact film").bvh()
    support = Geometry(scene, "Flexure").bvh()
    punch = Geometry(scene, "Punch")
    floor = punch.box[2][0]
    distances = []
    for k in range(48):
        a = k * math.tau / 48
        start = Vector((0.50 * math.cos(a), 0.50 * math.sin(a), 3.0))
        p = film.ray_cast(start, Vector((0, 0, -1)), 5.0)[0]
        if p is None:
            raise ValueError("Missing contact surface")
        distances.append(float(floor - p.z))
    gap = 0.0 if pressed else 0.51
    valid = max(abs(d - gap) for d in distances) < 1.0e-4
    for side in (-1, 1):
        rail = Geometry(scene, "Rail " + ("1" if side < 0 else "2"))
        pt = Vector((side * 2.595, 0.0, rail.box[2][1]))
        valid = valid and support.find_nearest(pt)[3] < 1.0e-4
    fiber = Geometry(scene, "Optical fiber").bvh()
    valid = valid and not fiber.overlap(support) and not fiber.overlap(film)
    report.update(
        local_contact=dict(
            samples=len(distances), min_gap=min(distances), max_gap=max(distances), expected=gap
        ),
        seats_and_channel=bool(valid),
    )
    if not report["ok"] or not valid:
        raise ValueError(str(report))
    return report


def generate(view, args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = finishes()
    marks = {}
    eye = (6.8, -16.7, 10.0)
    if view.startswith("pad_"):
        marks = ribbon(m, view == "pad_pressed")
        eye = (5.2, -19.1, 10.3)
    elif view in ("round_tip", "flat_tip"):
        contact_tools(m, view)
        eye = (11.0, -17.0, 7.0)
    elif view in ("rails", "backing"):
        support(m, solid=view == "backing")
    elif view in ("straight", "hairpin"):
        path_model(m, view == "hairpin")
        eye = (5.0, -15.0, 14.0)
    elif view in ("one_core", "two_cores"):
        section(m, 1 if view == "one_core" else 2)
        eye = (14.5, -14.0, 7.5)
    else:
        component(m, view)
        if view in ("led", "lens"):
            eye = (11.0, -16.0, 8.0)
        if view in ("diode", "amplifier"):
            eye = (7.0, -16.0, 16.0)
    size = (1320, 852) if marks else (840, 690)
    center = (0.0, 0.0, 1.87) if marks else (0.0, 0.0, 0.0)
    scene, cam = studio_camera(args, eye, center, 8.40 if marks else 8.5, size)
    result = {"view": view}
    if marks:
        result["geometry"] = evaluate_pad(scene, cam, marks, view == "pad_pressed")
    else:
        # Tight framing from the actual evaluated vertices, including bevels.
        inv = cam.matrix_world.inverted()
        points = [
            inv @ v
            for obj in scene.objects
            if obj.type in ("MESH", "CURVE")
            for v in Geometry(scene, obj.name).verts
        ]
        xs, ys = zip(*[(v.x, v.y) for v in points])
        center = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 0.0)
        cam.location += cam.matrix_world.to_quaternion() @ Vector(center)
        cam.data.ortho_scale = max(max(xs) - min(xs), (max(ys) - min(ys)) * size[0] / size[1]) * 1.075
        bpy.context.view_layer.update()
    result["objects"] = len([v for v in scene.objects if v.type in ("MESH", "CURVE")])
    (args.out / (view + ".json")).write_text(json.dumps(result, indent=2), encoding="utf8")
    if args.blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out / (view + ".blend")), compress=True)
    scene.render.filepath = str(args.out / (view + ".png"))
    bpy.ops.render.render(write_still=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--views", nargs="+", choices=VIEWS, default=VIEWS)
    p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--gpu", choices=("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"))
    p.add_argument("--blend", action="store_true")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use a fresh Blender background process with --factory-startup.")
    if not (0.1 <= args.scale <= 4.0 and 1 <= args.samples <= 8192):
        raise ValueError("Choose a positive render scale and sample count.")
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        raise ValueError("Choose a new output directory.")
    for view in dict.fromkeys(args.views):
        generate(view, args)


if __name__ == "__main__":
    main()
