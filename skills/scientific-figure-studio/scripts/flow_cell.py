"""Original four-stage fixture and exploded view for engineering illustrations.

Run in a fresh Blender background process. Channel and fastener placements
are conceptual. The views do not provide fabrication dimensions.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spring_scene import paint, finish, post, sleeve, rod, aim

VIEWS = ("exploded", "stage1", "stage2", "stage3", "stage4",
         "body", "gasket", "cover", "ports", "fasteners")
HOLES = [(x, y) for x in (-2.775, 2.775) for y in (-1.34, 1.34)]
PORTS = (-1.71, 1.71)


def clear_polymer(isolated=False):
    mat = paint("Window material", "57B5C1", .325, .04)
    nt = mat.node_tree
    shader = nt.nodes["Principled BSDF"]
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = .47 if isolated else .752
    transparent = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(shader.outputs[0], mix.inputs[1])
    nt.links.new(transparent.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return mat


def hole(plate, tool):
    cut = plate.modifiers.new("Open bore", "BOOLEAN")
    cut.object, cut.operation, cut.solver = tool, 'DIFFERENCE', 'EXACT'
    bpy.context.view_layer.objects.active = plate
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(tool, do_unlink=True)


def plate(name, bottom, height, material, port=False, slot=False):
    z = bottom+height/2
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z))
    body = bpy.context.object
    body.dimensions = (6.58, 3.726, height)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for x, y in HOLES:
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.225,
                                           depth=1.65, location=(x, y, z))
        hole(body, bpy.context.object)
    if slot:
        # One closed, through-cut race track. The two cap ports land inside.
        outline = []
        for x, a0 in [(PORTS[1], -.5), (PORTS[0], .5)]:
            for j in range(41):
                a = math.pi*(a0+j/40)
                outline.append((x+.633*math.cos(a), .633*math.sin(a)))
        n = len(outline)
        pts = [(x, y, z+offset) for offset in (-1., 1.) for x, y in outline]
        faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        for j in range(n):
            k = (j+1) % n
            faces.append((j, k, n+k, n+j))
        mesh = bpy.data.meshes.new("Channel cutter")
        mesh.from_pydata(pts, [], faces)
        mesh.update()
        cutter = bpy.data.objects.new("Cutter", mesh)
        bpy.context.scene.collection.objects.link(cutter)
        hole(body, cutter)
    if port:
        for x in PORTS:
            bpy.ops.mesh.primitive_cylinder_add(vertices=80, radius=.208, depth=1.69,
                                               location=(x, 0, z))
            hole(body, bpy.context.object)
    body.data.materials.clear()
    for face in body.data.polygons:
        face.material_index = 0
    return finish(body, name, material, min(.067, height*.14))


def hose_barb(x, bottom, metal, accent, core):
    tag = "Inlet" if x < 0 else "Outlet"
    start = 0
    for end, r, mat in [(.11, .454, accent), (.33, .393, metal),
                        (.44, .288, core), (.83, .243, metal),
                        (.93, .284, accent), (1.19, .217, metal)]:
        sleeve(tag, x, 0, bottom+start, bottom+end, .139, r, mat, .012)
        start = end


def clamp(x, y, tip, bearing, steel, dark):
    # The first two layers leave .062 radial clearance around each fastener.
    post("Shank", x, y, tip, bearing+.043, .163, steel, .008)
    sleeve("Washer", x, y, bearing, bearing+.043, .172, .352, steel, .006)
    post("Head", x, y, bearing+.043, bearing+.298, .27, dark, .032)
    rod("Hex socket", (x, y, bearing+.298), (x, y, bearing+.303), .136,
        steel, .001, 6)


def assemble(view):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base = paint("Base", "2B6077", .263, .456)
    dark = paint("Cap screw", "1F374D", .28, .456)
    copper = paint("Spacer gasket", "D9793F", .381, .063)
    green = paint("Supply", "03837A", .246, .275)
    blue = paint("Return", "3C72A6", .221, .21)
    steel = paint("Coupling", "CDDBE1", .224, .806)
    clear = clear_polymer(view == "cover")
    opened = view == "exploded"
    stage = int(view[-1]) if view.startswith("stage") else (4 if opened else 0)
    # At assembly the top of each sheet is the bottom of the next sheet.
    gasket = 3.52 if opened else .61
    cover = 6.627 if opened else gasket+.315
    top = cover+.495
    ports = 10.364 if opened else top
    base_tip = 9.236 if opened else .047
    head = base_tip+1.373
    if stage >= 1 or view == "body":
        plate("Base", 0., .61, base)
    if stage >= 2 or view == "gasket":
        plate("Gasket", gasket, .315, copper, slot=True)
    if stage >= 3 or view == "cover":
        plate("Window", cover, .495, clear, port=True)
    if stage >= 4 or view == "ports":
        for x in ((-.708, .708) if view == "ports" else PORTS):
            hose_barb(x, ports, steel, green if x < 0 else blue, dark)
    if stage >= 4 or view == "fasteners":
        for x, y in HOLES:
            clamp(x, y, base_tip, head, steel, dark)
    if stage == 4:
        bpy.context.view_layer.update()
        checks = {"gasket_to_base": gasket-.61, "window_to_gasket": cover-gasket-.315,
                  "port_to_window": ports-top, "washer_to_window": head-top,
                  "shank_bore_clearance": .225-.163, "shank_above_base": base_tip}
        if (min(checks.values()) < -1e-6 or (opened and min(checks.values()) <= 0)
                or (not opened and any(abs(checks[k]) > 1e-6 for k in list(checks)[:4]))):
            raise ValueError(f"Review stack contacts {checks}")
    else:
        checks = {}
    marks = dict(inlet=(PORTS[0]-.18, 0, ports+1.01),
                 outlet=(PORTS[1]+.18, 0, ports+1.01),
                 screw=(-2.775, -1.34, head+.15),
                 window=(3.29, -.847, cover+.21),
                 channel=(PORTS[0], .633, gasket+.15),
                 gasket=(3.275, -.736, gasket+.19),
                 bolt=(-2.775, -1.34, .602),
                 base=(2.43, -1.85, .213))
    if opened:
        for index, (x, y) in enumerate(HOLES):
            for k, z in enumerate((.61, gasket, gasket+.315, cover, top, base_tip)):
                marks[f"axis{index}_{k}"] = (x, y, z)
    return marks if opened else {}, checks


def draw(view, args):
    marks, checks = assemble(view)
    opened = view == "exploded"
    center = Vector((0, 0, 5.81 if opened else 1.08))
    camera = (4.03, -22.031, 13.56) if opened else (6.218, -16.91, 13.422)
    scale = 14.12 if opened else 8.433
    if view == "ports":
        center = Vector((0, 0, 1.959))
        camera, scale = (6.832, -16.027, 10.286), 2.947
    if view == "cover":
        center.z = 1.169
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = False
    sc.cycles.transparent_max_bounces = 16
    sc.render.film_transparent = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 6
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.resolution_percentage = 100
    sc.render.resolution_x = args.width
    sc.render.resolution_y = round(args.width*1071/854) if opened else args.width
    if args.gpu:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = args.gpu
        prefs.refresh_devices()
        for dev in prefs.devices:
            dev.use = dev.type == args.gpu
        if not any(d.use for d in prefs.devices):
            raise RuntimeError("No suitable GPU. Retry without --gpu.")
        sc.cycles.device = 'GPU'
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("Cool white")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.85, .91, 1., 1.)
    bg.inputs[1].default_value = .62
    for shift, tint, size, power in [
        ((-5, -5, 9), (1, .94, .88), 5, 1150),
        ((-4, 6, 4), (1, .95, .9), 5, 1350),
        ((6, -2, 6), (.75, .89, 1), 5, 1000)
    ]:
        data = bpy.data.lights.new("Lamp", "AREA")
        data.energy, data.color, data.size = power, tint, size
        item = bpy.data.objects.new("Softbox", data)
        sc.collection.objects.link(item)
        item.location = center+Vector(shift)
        aim(item, center)
    camera_data = bpy.data.cameras.new("Orthographic")
    camera_data.type = 'ORTHO'
    camera_data.ortho_scale = scale
    obj = bpy.data.objects.new("Camera", camera_data)
    sc.collection.objects.link(obj)
    sc.camera = obj
    obj.location = camera
    aim(obj, center)
    bpy.context.view_layer.update()
    xy = {}
    for tag, xyz in marks.items():
        x, y, depth = world_to_camera_view(sc, obj, Vector(xyz))
        if not (0 < x < 1 and 0 < y < 1 and depth > 0):
            raise ValueError("Insufficient margin at "+tag)
        xy[tag] = [round(x, 6), round(1-y, 6)]
    data = dict(view=view, camera=camera, ortho_scale=scale, landmarks=xy,
                coordinates="normalized, origin at top left", design_gaps=checks)
    if marks:
        from mesh_check import inspect
        # Check named callouts on the back wall of the slot and other parts.
        # Registration guides between separated layers intentionally cross air.
        surfaces = {"inlet": "Inlet.005", "outlet": "Outlet.005", "screw": "Head",
                    "window": "Window", "channel": "Gasket", "gasket": "Gasket",
                    "bolt": "Base", "base": "Base"}
        plan = {"targets": [dict(name=n, at=xy[n], objects=[v]) for n, v in surfaces.items()]}
        tested = inspect(plan)
        if not tested["ok"]:
            raise ValueError(f"Check exploded view landmarks: {tested['targets']}")
        data["target_checks"] = tested["targets"]
    (args.out / (view+".json")).write_text(json.dumps(data, indent=2), encoding="utf-8")
    sc.render.filepath = str(args.out/(view+".png"))
    if args.blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out/(view+".blend")), compress=True)
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=VIEWS)
    parser.add_argument("--gpu", choices=["CUDA", "OPTIX", "METAL", "HIP", "ONEAPI"])
    parser.add_argument("--blend", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not bpy.app.background or bpy.data.filepath:
        raise SystemExit("Run in a fresh Blender background process")
    if min(args.samples, args.width) < 1:
        raise ValueError("Specify a positive sample count and width")
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        raise ValueError("Use an empty output directory")
    for view in dict.fromkeys(args.views):
        draw(view, args)


if __name__ == "__main__":
    main()
