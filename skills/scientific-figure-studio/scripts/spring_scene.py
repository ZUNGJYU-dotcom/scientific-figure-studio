"""Original schematic compression rig. Use a fresh Blender background process.

Render a matched pair, isolated components, and normalized landmarks. The
geometry illustrates a load path. It is not a mechanical simulation.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

TAU = math.tau
DIAL_X = 3.80
DIAL_Z = 6.46
DIAL_RADIUS = .746
DIAL_Y = -.165
TARGET_HEIGHT = .414
BALL = .082
MAX_TRAVEL = .91
TOP = 4.764
VIEWS = ("rig", "reference", "compressed", "screw", "guides", "spring",
         "force_cell", "indicator", "blocks", "base", "carriage", "pair_of_plates", "tip")


def paint(name, code, rough, metal):
    rgb = [int(code[i:i+2], 16) / 255 for i in (0, 2, 4)]
    color = [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in rgb]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = rough
    return mat


def finish(ob, name, material, edge=0):
    ob.name = name
    ob.data.materials.append(material)
    if ob.type == 'MESH':
        for face in ob.data.polygons:
            face.use_smooth = True
        if edge:
            mod = ob.modifiers.new('Edge highlight', 'BEVEL')
            mod.width, mod.segments = edge, 4
            ob.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return ob


def box(name, xyz, size, mat, edge=.03, turn=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz)
    ob = bpy.context.object
    ob.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.rotation_euler.z = turn
    return finish(ob, name, mat, edge)


def rod(name, a, b, radius, mat, edge=.012, sides=72):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius,
                                       depth=(b-a).length, location=(a+b)/2)
    ob = bpy.context.object
    ob.rotation_euler = (b-a).to_track_quat('Z', 'Y').to_euler()
    return finish(ob, name, mat, edge)


def post(name, x, y, z1, z2, r, mat, edge=.014):
    return rod(name, (x, y, z1), (x, y, z2), r, mat, edge)


def wire(name, points, radius, mat):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth, curve.bevel_resolution = radius, 5
    curve.use_fill_caps = True
    path = curve.splines.new('POLY')
    path.points.add(len(points) - 1)
    for p, v in zip(path.points, points):
        p.co = (*v, 1.)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    return finish(obj, name, mat)


def spring(bottom, height):
    # Close the end turns and change pitch only in the active region.
    turns, radius, gauge = 7.5, .687, .088
    pts = []
    for i in range(841):
        n = turns * i / 840
        u = max(0., min(n-1., turns-2.))
        z = .183*n + (height - 2*gauge - turns*.183)*u/(turns-2.)
        phi = n*TAU-.38
        pts.append((radius*math.cos(phi), radius*math.sin(phi), bottom+gauge+z))
    wire('Spring', pts, gauge, copper)
    # Select a real sample on a front-facing active turn in each state.
    return pts[round(3.7/turns*(len(pts)-1))]


def fastener(x, y, z):
    post('Cap screw', x, y, z, z+.075, .117, dark, .012)
    rod('Hex socket', (x, y, z+.074), (x, y, z+.078), .062, black, .001, 6)


def base():
    for x in (-2.15, 2.15):
        for y in (-1.16, 1.16):
            post('Elastomer foot', x, y, -.26, -.035, .273, dark, .043)
            fastener(x, y, .485)
    box('Base casting', (0, 0, .02), (5.46, 3.26, .11), dark, .073)
    box('Ground base', (0, 0, .28), (5.42, 3.20, .41), silver, .084)
    box('Edge inset', (0, -1.608, .245), (3.07, .025, .094), teal, .011)


def sleeve(label, x, y, z1, z2, inner, outer, material, edge=.008):
    """An annulus, so the sliding shaft occupies a bore rather than a solid."""
    points, faces, count = [], [], 80
    for j in range(count):
        a = TAU*j/count
        for r, z in ((inner, z1), (outer, z1), (outer, z2), (inner, z2)):
            points.append((x+r*math.cos(a), y+r*math.sin(a), z))
        for k in range(4):
            u, v = j*4, (j+1) % count*4
            w = (k+1) % 4
            faces.append((u+k, v+k, v+w, u+w))
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(label, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return finish(obj, label, material, edge)


def bored_block(label, center, size, material, radius, bores):
    block = box(label, center, size, material, edge=0.)
    for x, r in bores:
        bpy.ops.mesh.primitive_cylinder_add(vertices=80, radius=r, depth=size[2]+1,
                                           location=(x, center[1], center[2]))
        tool = bpy.context.object
        mod = block.modifiers.new('Clearance', 'BOOLEAN')
        mod.operation, mod.solver, mod.object = 'DIFFERENCE', 'EXACT', tool
        bpy.context.view_layer.objects.active = block
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(tool, do_unlink=True)
    mod = block.modifiers.new('Round outer edges', 'BEVEL')
    mod.width, mod.segments = radius, 4
    block.modifiers.new('Face normals', 'WEIGHTED_NORMAL')


def guides():
    for x in (-1.85, 1.85):
        post('Guide rod', x, 0, .69, 6.046, .163, chrome)
        post('Guide mount', x, 0, .485, .627, .31, dark)
        post('Lower shoulder', x, 0, .627, .69, .276, gold)
        post('Upper shoulder', x, 0, 6.046, 6.106, .276, gold)
        post('Guide mount', x, 0, 6.106, 6.243, .31, dark)
    bored_block('Crosshead', (0, 0, 6.48), (4.91, 1.402, .474), dark, .052, [(0, .476)])
    for x in (-1.85, 1.85):
        fastener(x, 0, 6.717)
    sleeve('Lead nut', 0, 0, 6.2, 6.79, .269, .471, teal, .016)
    sleeve('Nut rim', 0, 0, 6.79, 6.88, .269, .435, gold)


def screw(bottom):
    post('Drive shaft', 0, 0, bottom+.208, bottom+2.59, .208, chrome)
    post('Thrust bearing', 0, 0, bottom, bottom+.208, .358, gold)
    path = []
    for i in range(950):
        q = 16*TAU*i/949
        path.append((.212*math.cos(q), .212*math.sin(q), bottom+.26+2.257*i/949))
    wire('Lead thread', path, .038, nickel)
    z = bottom+2.699
    post('Grip', 0, 0, z-.109, z+.35, .776, dark, .061)
    for i in range(52):
        phi = TAU*i/52
        box('Gripping flute', (.778*math.cos(phi), .778*math.sin(phi), z+.11),
            (.035, .04, .318), dark, .013, phi)
    post('Cap', 0, 0, z+.35, z+.439, .631, teal, .054)
    post('Index', 0, 0, z+.439, z+.468, .224, gold)


def cell():
    post('Transducer seat', 0, 0, .485, .69, 1.245, dark, .048)
    post('Force cell', 0, 0, .69, 1.011, 1.077, teal, .052)
    post('Reference collar', 0, 0, 1.011, 1.113, .952, gold)
    post('Fixed platen', 0, 0, 1.113, 1.299, 1.237, silver, .042)
    rod('Cable gland', (-.91, -.355, .88), (-1.462, -.604, .88), .125, dark)
    rod('Cable ferrule', (-1.257, -.509, .88), (-1.413, -.58, .88), .136, nickel)
    line = [(-1.407-u, -.585-.399*u, .882-.159*math.sin(u*1.74))
            for u in (1.34*i/49 for i in range(50))]
    wire('Signal lead', line, .062, dark)
    for j in range(10):
        v = TAU*j/10
        post('Mount screw', 1.15*math.cos(v), 1.15*math.sin(v),
             1.296, 1.303, .041, nickel, .001)


def moving(z):
    bored_block('Carriage', (0, 0, z+.4), (4.544, 1.225, .4),
                teal, .045, [(-1.85, .274), (1.85, .274)])
    post('Moving platen', 0, 0, z, z+.2, 1.19, silver, .043)
    for x in (-1.85, 1.85):
        sleeve('Linear bushing', x, 0, z+.154, z+.619, .18, .269, gold)
        sleeve('Bushing rim', x, 0, z+.619, z+.728, .18, .319, dark)
    end = DIAL_X+.29
    box('Indicator target', ((end+2.272)/2, DIAL_Y, z+TARGET_HEIGHT-.09),
        (end-2.272, .633, .18), silver, .033)
    post('Contact land', DIAL_X, DIAL_Y, z+TARGET_HEIGHT, z+TARGET_HEIGHT+.044, .195, gold)


def indicator(z, travel, mounted=True):
    x, h, y = DIAL_X, DIAL_Z, DIAL_Y
    if mounted:
        end = x+.225
        box('Fixed support', ((end+2.455)/2, .397, h),
            (end-2.455, .38, .33), nickel, .04)
        rod('Rear mounting boss', (x, y+.224, h), (x, .207, h), .149, gold)
        fastener(2.715, .397, h+.165)
    # A movable, spherical tip touches the target. The fixed bushing stays above it.
    post('Gauge barrel', x, y, 5.516, h-DIAL_RADIUS, .126, nickel)
    post('Stem collar', x, y, 5.43, 5.516, .142, gold, .009)
    contact = z+TARGET_HEIGHT+.044
    post('Plunger', x, y, contact+2*BALL, 5.43, .055, chrome, .002)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=BALL,
                                       location=(x, y, contact+BALL))
    finish(bpy.context.object, 'Probe ball', chrome)
    for y0, y1, r, col in [(.224, -.221, DIAL_RADIUS, dark), (-.221, -.275, .69, silver),
                             (-.275, -.309, .633, ivory)]:
        rod('Dial', (x, y+y0, h), (x, y+y1, h), r, col, .015)
    for j in range(60):
        t = j*TAU/60
        def p(r):
            return (x+r*math.sin(t), y-.324, h+r*math.cos(t))
        rod('Dial tick', p(.452 if j%5 == 0 else .525), p(.576),
            .015 if j%5 == 0 else .008, dark, .001, 10)
    t = -.57+travel*2.332
    rod('Pointer', (x-.11*math.sin(t), y-.35, h-.11*math.cos(t)),
        (x+.51*math.sin(t), y-.35, h+.51*math.cos(t)), .027, orange, .008)
    rod('Pivot', (x, y-.323, h), (x, y-.403, h), .075, dark)


def blocks():
    for j in range(3):
        z = .34*(j+1)
        x = (j-1)*1.45
        box('Reference block', (x, 0, z/2), (1.326, 1.63, z), silver, .039)
        box('Reference band', (x, -.822, z*.52), (.704, .018, .105), teal, .009)


def compose(key):
    global teal, copper, dark, silver, chrome, nickel, gold, orange, black, ivory
    bpy.ops.wm.read_factory_settings(use_empty=True)
    teal = paint('Anodized teal', '087C80', .237, .401)
    copper = paint('Copper finish', 'D97542', .236, .579)
    dark = paint('Graphite', '1D374B', .247, .367)
    silver = paint('Satin metal', 'ABBFCC', .306, .539)
    chrome = paint('Polished steel', 'DEE5EB', .165, .821)
    nickel = paint('Nickel', '98B0C0', .264, .673)
    gold = paint('Bronze', 'D5A05C', .259, .549)
    orange = paint('Pointer orange', 'D64424', .268, .112)
    black = paint('Socket', '0B1B27', .53, .135)
    ivory = paint('Scale', 'F5F0DD', .536, .013)
    travel = MAX_TRAVEL if key == 'compressed' else .41 if key == 'rig' else 0.
    z = TOP-travel
    coil_point = None
    at, eye, frame = (.551, 0, 4.0), (8, -19.2, 9.57), 10.13
    if key in ('rig', 'reference', 'compressed'):
        base()
        guides()
        cell()
        coil_point = spring(1.299, z-1.299)
        moving(z)
        screw(z+.6)
        indicator(z, travel)
        if key != 'rig':
            eye = (5.2, -22.6, 8.25)
    elif key == 'base':
        base()
        at, eye, frame = (0, 0, .224), (7, -14, 9.8), 6.83
    elif key == 'carriage':
        moving(0)
        at, eye, frame = (.82, 0, .36), (6.61, -15, 9), 7.27
    elif key == 'pair_of_plates':
        for height in (0, 1.05):
            post('Platen', 0, 0, height, height+.256, 1.29, silver, .044)
        at, eye, frame = (0., 0., .61), (8., -21, 7.84), 3.38
    elif key == 'tip':
        post('Stem', 0, 0, 1.018, 2.106, .332, nickel)
        post('Collar', 0, 0, .87, 1.018, .375, gold)
        post('Plunger', 0, 0, .402, .87, .147, chrome)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, radius=.201, location=(0, 0, .201))
        finish(bpy.context.object, 'Tip', chrome)
        at, eye, frame = (0., 0., 1.07), (8., -21., 5.73), 2.52
    elif key == 'spring':
        spring(0., 3.372)
        at, frame = (0, 0, 1.68), 4.58
    elif key == 'screw':
        screw(0)
        at, frame = (0, 0, 1.46), 4.53
    elif key == 'guides':
        guides()
        at, frame = (0, 0, 3.61), 8.45
    elif key == 'indicator':
        indicator(z-.40, travel, False)
        at, eye, frame = (DIAL_X, DIAL_Y, 6.01), (8, -21, 9), 3.076
    elif key == 'force_cell':
        cell()
        at, eye, frame = (-.758, -.05, .91), (8., -15, 10.65), 5.03
    elif key == 'blocks':
        blocks()
        at, eye, frame = (0, 0, .573), (7.371, -16, 12.65), 5.71
    points = dict(guide=(-1.85, -.056, 2.69), cell=(-.46, -.963, .879),
                  coil=coil_point, spindle=(0, -.196, (z+.808+6.2)/2),
                  pad=(.46, -1.056, z+.091),
                  indicator=(DIAL_X+.458, DIAL_Y-.175, DIAL_Z+.571),
                  dial_pivot=(DIAL_X, DIAL_Y-.404, DIAL_Z), carriage=(-1.15, -.62, z+.413),
                  base=(1.91, -1.496, .458))
    return eye, at, frame, points if key in ('rig', 'reference', 'compressed') else {}


def aim(ob, target):
    ob.rotation_euler = (Vector(target)-ob.location).to_track_quat('-Z', 'Y').to_euler()


def check_gauge(camera):
    """Checks selected collision pairs on evaluated meshes, in scene units."""
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()

    def vertices(name):
        obj = bpy.data.objects[name].evaluated_get(deps)
        return [obj.matrix_world @ v.co for v in obj.data.vertices]

    def limits(key, axis):
        values = [v[axis] for v in vertices(key)]
        return min(values), max(values)

    def image_x(key):
        x = [world_to_camera_view(scene, camera, vertex).x for vertex in vertices(key)]
        return min(x), max(x)

    gaps = {
        "case_to_crosshead_x": limits("Dial", 0)[0] - limits("Crosshead", 0)[1],
        "support_behind_case_y": limits("Fixed support", 1)[0] - limits("Dial", 1)[1],
        "collar_above_target_z": limits("Stem collar", 2)[0] - limits("Contact land", 2)[1],
        "grip_above_nut_z": limits("Grip", 2)[0] - limits("Nut rim", 2)[1],
        "rim_gap_fraction": image_x("Dial")[0] - image_x("Crosshead")[1],
    }
    if min(gaps.values()) <= 0:
        raise ValueError(f"Interference or projected occlusion at dial: {gaps}")
    contacts = {
        "ball_on_target_z": limits("Probe ball", 2)[0] - limits("Contact land", 2)[1],
        "boss_on_case_y": limits("Rear mounting boss", 1)[0] - limits("Dial", 1)[1],
        "boss_on_support_y": limits("Fixed support", 1)[0] - limits("Rear mounting boss", 1)[1],
    }
    if max(abs(x) for x in contacts.values()) > .00005:
        raise ValueError(f"Check mating faces: {contacts}")
    return {k: round(v, 6) for k, v in {**gaps, **contacts}.items()}


def draw(key, args, out):
    eye, center, frame, marks = compose(key)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.render.film_transparent = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = scene.render.resolution_y = args.width
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = False
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = args.threads
    if args.gpu:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = args.gpu
        prefs.refresh_devices()
        for dev in prefs.devices:
            dev.use = (dev.type == args.gpu)
        if not any(dev.use for dev in prefs.devices):
            raise RuntimeError("Requested GPU backend not available. Retry without --gpu.")
        scene.cycles.device = 'GPU'
    scene.world = bpy.data.worlds.new("Neutral studio")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.76, .84, .93, 1)
    bg.inputs[1].default_value = .56
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    for pos, color, size, power in [
        ((-4.5, -6, 9.5), (1., .96, .90), 6, 1140),
        ((6., -3.2, 5.5), (.81, .93, 1.), 4.5, 755),
        ((-3.5, 5.4, 6.5), (1., .96, .87), 4, 1375)
    ]:
        d = bpy.data.lights.new('Softbox', 'AREA')
        d.energy, d.color, d.size, d.shape = power, color, size, 'DISK'
        obj = bpy.data.objects.new('Softbox', d)
        scene.collection.objects.link(obj)
        obj.location = Vector(center)+Vector(pos)
        aim(obj, center)
    cam = bpy.data.cameras.new('Orthographic')
    cam.type, cam.ortho_scale = 'ORTHO', frame
    view = bpy.data.objects.new('Camera', cam)
    scene.collection.objects.link(view)
    scene.camera = view
    view.location = eye
    aim(view, center)
    bpy.context.view_layer.update()
    projected = {}
    for name, xyz in marks.items():
        u, v, dist = world_to_camera_view(scene, view, Vector(xyz))
        if not (0 <= u <= 1 and 0 <= v <= 1 and dist > 0):
            raise ValueError('Landmark outside camera frame')
        projected[name] = [round(u, 6), round(1-v, 6)]
    info = {'view': key, 'width': args.width, 'height': args.width,
            'camera': list(eye), 'target': list(center), 'ortho_scale': frame,
            'landmarks': projected, 'coordinates': 'normalized, origin at top left'}
    if marks:
        info["gauge_checks"] = check_gauge(view)
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from mesh_check import inspect
        surfaces = {"guide": ["Guide rod"], "cell": ["Force cell"], "coil": ["Spring"],
                    "spindle": ["Lead thread", "Drive shaft"], "pad": ["Moving platen"],
                    "indicator": ["Dial", "Dial.001"], "dial_pivot": ["Pivot"],
                    "carriage": ["Carriage"], "base": ["Ground base"]}
        plan = {"targets": [dict(name=n, at=uv, objects=surfaces[n]) for n, uv in projected.items()]}
        tested = inspect(plan)
        if not tested["ok"]:
            raise ValueError(f"Check fixture landmarks: {tested['targets']}")
        info["target_checks"] = tested["targets"]
    (out / (key+'.json')).write_text(json.dumps(info, indent=2), encoding='utf-8')
    scene.render.filepath = str(out / (key+'.png'))
    scene['role'] = 'Illustration with exaggerated motion and an uncalibrated dial'
    if args.blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(out / (key+'.blend')), compress=True)
    bpy.ops.render.render(write_still=True)
    if marks and args.proof_views:
        for tag, pos in [("front", (.551, -24., 4.0)), ("side", (23., -.18, 4.12))]:
            view.location = pos
            aim(view, center)
            scene.render.filepath = str(out / (key+'-'+tag+'.png'))
            bpy.ops.render.render(write_still=True)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--views', nargs='+', choices=VIEWS, default=VIEWS)
    parser.add_argument('--width', type=int, default=1440)
    parser.add_argument('--samples', type=int, default=64)
    parser.add_argument('--threads', type=int, default=6)
    parser.add_argument('--blend', action='store_true', help='Also save editable scene files')
    parser.add_argument('--proof-views', action='store_true',
                        help='Also render aligned front and side views of each assembled state')
    parser.add_argument('--gpu', choices=['OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'])
    args = parser.parse_args(argv)
    if not bpy.app.background or bpy.data.filepath:
        raise SystemExit("Use a fresh background Blender instance with --factory-startup.")
    if min(args.width, args.samples, args.threads) < 1:
        raise ValueError('Sizes, samples and thread count must be positive')
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise SystemExit("Choose an empty output directory.")
    for view in dict.fromkeys(args.views):
        draw(view, args, out)


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
