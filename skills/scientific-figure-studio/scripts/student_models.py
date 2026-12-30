"""Original classroom models bundled with the scientific-figure-studio Agent Skill.

Run with Blender 5.3 in a new background process. The displacements are
illustrative. These scenes have no calibration, measured result or scale bar.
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
from spring_scene import paint, box, rod, post, wire, aim, finish
from mesh_check import Geometry, inspect

VIEWS = ("beam", "beam_rest", "capacitor", "compressed", "electrode", "pillars", "sandwich", "sensor")


def paints():
    return {name: paint(name, code, rough, metal) for name, code, rough, metal in [
        ("graphite", "17334A", .32, .41), ("edge", "2D5367", .31, .52),
        ("anodized", "06888B", .27, .48), ("green", "22BDB1", .27, .2),
        ("copper", "CE712B", .24, .63), ("bronze", "B77A34", .34, .49),
        ("gold", "F0B963", .25, .48), ("steel", "B0C3CB", .29, .76),
        ("white", "E0EAEC", .41, .21), ("rubber", "89D1CB", .34, .04),
        ("wire", "D85836", .38, .13), ("black", "112538", .43, .17),
        ("blue", "407EBE", .28, .25), ("alloy", "5F8496", .29, .53),
        ("pad", "F3D38C", .4, .06), ("soft", "C5E2E1", .34, .09),
    ]}


def bolt(x, y, z, m, radius=.153):
    post("Washer", x, y, z, z+.04, radius*1.31, m["steel"], .008)
    post("Clamp screw", x, y, z+.04, z+.19, radius, m["graphite"], .022)
    rod("Socket", (x, y, z+.19), (x, y, z+.193), radius*.59, m["black"], .001, 6)


def beam(loaded, m):
    # Center-line displacement follows the static cubic cantilever shape.
    end = 3.15
    jaw = -2.08
    top = 2.7
    thick = .19
    span = end-jaw
    drop = .43 if loaded else 0.

    def height(x):
        u = max(0., min(1., (x-jaw)/span))
        return top-drop*u*u*(3-u)/2

    box("Foot", (-2.77, 0., .09), (2.17, 2.55, .3), m["graphite"], .072)
    box("Foot rim", (-2.77, 0., .285), (2.06, 2.43, .09), m["steel"], .026)
    box("Support", (-2.77, 0., 1.42), (1.38, 1.91, 2.18), m["anodized"], .063)
    for y in (-1.01, 1.01):
        for x in (-3.633, -1.907):
            bolt(x, y, .33, m, .112)
    for z in (.64, .78, .92):
        box("Clamp recess", (-2.77, -.959, z), (1.02, .012, .034), m["edge"], .005)
    # A rectangular beam extends from between the jaws.
    verts, faces = [], []
    n = 110
    for i in range(n+1):
        x = -3.46 + (end+3.46)*i/n
        h = height(x)
        verts.extend([(x, -.602, h-thick), (x, .602, h-thick),
                      (x, .602, h), (x, -.602, h)])
        if i:
            a = (i-1)*4
            for q in range(4):
                k = (q+1) % 4
                faces.append((a+q, a+k, a+k+4, a+q+4))
    faces.extend([(0, 3, 2, 1), (4*n, 4*n+1, 4*n+2, 4*n+3)])
    mesh = bpy.data.meshes.new("Flexure")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    part = bpy.data.objects.new("Beam", mesh)
    bpy.context.scene.collection.objects.link(part)
    finish(part, "Beam", m["steel"], .026)
    box("Top jaw", (-2.77, 0., top+.24), (1.38, 1.91, .48), m["graphite"], .058)
    for x in (-3.16, -2.4):
        for y in (-.67, .67):
            bolt(x, y, top+.48, m)
    # Gauged region and two separate solder tabs beside the clamp.
    xg = -1.25
    slope = math.atan2(height(-.62)-height(-1.88), 1.26)
    gauge = box("Foil gauge", (xg, 0., height(xg)+.026), (1.26, .75, .045), m["pad"], .022)
    gauge.rotation_euler.y = -slope

    def foil_z(x):
        return height(xg)+.061+math.tan(slope)*(x-xg)

    grid = []
    for j in range(10):
        a, b = (-1.56, -.72) if j%2 == 0 else (-.72, -1.56)
        y = -.267+j*.0593
        grid.extend([(a, y, foil_z(a)), (b, y, foil_z(b))])
    wire("Meander", grid, .014, m["copper"])
    for y, material in [(-.267, "wire"), (.2667, "black")]:
        box("Contact pad", (-1.676, y, foil_z(-1.676)), (.245, .1, .035), m["copper"], .008)
        pts = []
        for i in range(50):
            t = i/49
            pts.append((-1.74+.114*math.sin(t*math.pi)+(.61 if y>0 else .97)*t, y+(1.71-y)*t,
                        foil_z(-1.74)+.022+.16*math.sin(t*math.pi)-.19*t))
        wire("Signal lead", pts, .023, m[material])
        rod("Exposed conductor", pts[-1], Vector(pts[-1])+Vector((.041,.098,-.027)), .012, m["copper"], .002)

    # A load hanger grips the free end at an angle that follows the beam.
    tip = 2.867
    ztip = height(tip)
    turn = math.atan(1.5*drop/span)

    def end_block(name, offset, dims, mat):
        v = box(name, (tip+offset*math.sin(turn), 0, ztip+offset*math.cos(turn)),
                dims, m[mat], .026)
        v.rotation_euler.y = turn
    end_block("Loading pad", .062, (.41, 1.33, .124), "gold")
    end_block("Hanger", -.266, (.41, 1.33, .152), "graphite")
    for y in [-.644,.644]:
        v = box("Hanger cheek", (tip-.095*math.sin(turn), y, ztip-.095*math.cos(turn)),
                (.41, .068, .203), m["bronze"], .007)
        v.rotation_euler.y = turn
    bottom = ztip-.342*math.cos(turn)
    hx = tip-.342*math.sin(turn)
    post("Spindle", hx, 0, bottom-.105, bottom, .143, m["copper"])
    if loaded:
        post("Suspension", hx, 0, .93, bottom-.105, .041, m["graphite"], .006)
        post("Tie rod", hx, 0, .129, .864, .095, m["graphite"])
        for i in range(3):
            h = .17+.222*i
            post("Mass", hx, 0, h, h+.208, .481, m["bronze"], .025)
            post("Mass edge", hx, 0, h+.054, h+.088, .485, m["gold"], .005)
        post("Hub", hx, 0, .822, .93, .209, m["graphite"])
    marks = {
        "Clamp": ((-2.81, -.95, 2.92), ["Top jaw"]),
        "Fixed support": ((-2.84, -.953, 1.66), ["Support"]),
        "Base": ((-2.74, -1.27, .071), ["Foot"]),
        "Strain gauge": ((-1.235, -.11, foil_z(-1.235)), ["Foil gauge","Meander"]),
        "Cantilever": ((1.55, -.58, height(1.55)-.071), ["Beam"]),
        "Load hanger": ((2.86, -.52, ztip+.101), ["Loading pad"]),
    }
    if loaded:
        marks["Weights"] = ((hx, -.46, .528), ["Mass.001", "Mass edge.001"])
    return marks, (5.61, -19.42, 10.12), (-.06, 0., 1.61), 8.43, (1680, 1140)


def capacitor(view, m):
    stage = {"electrode": 1, "pillars": 2, "sandwich": 3, "sensor": 4}.get(view, 5)
    deformed = view == "compressed"
    spacing = .55 if deformed else .95
    box("Lower carrier", (0, 0, .10), (5.36, 3.19, .20), m["graphite"], .04)
    box("Lower electrode", (-.126, 0, .245), (5.47, 3.04, .09), m["gold"], .021)
    if stage >= 2:
        r = .221 if not deformed else .272
        for j in range(5):
            for i in range(8):
                x,y = -.625*3.5+i*.625, (j-2)*.598
                post("Pillar", x, y, .29, .29+spacing, r, m["rubber"], min(.077,spacing/5))
    h = .29+spacing
    if stage >= 3:
        box("Top electrode", (.126, 0, h+.045), (5.47, 3.04, .09), m["copper"], .021)
        box("Top carrier", (0, 0, h+.19), (5.36, 3.19, .2), m["anodized"], .04)
    if stage >= 4:
        for side, z, color in [(-1, .245, "black"), (1, h+.045, "wire")]:
            wire("Bare connection", [(side*2.84, 0, z), (side*3.11, 0, z)], .035, m["copper"])
            wire("Lead", [(side*(3.075+.65*t/32), -.20*math.sin(t/17), z+.1*(t/32)**2)
                          for t in range(33)], .065, m[color])
            rod("Terminal", (side*2.793, 0, z), (side*2.909, 0, z), .105, m["bronze"])
    if stage == 5:
        post("Loading head", 0, 0, h+.29, h+.509, 1.04, m["steel"], .052)
        post("Loading collar", 0, 0, h+.509, h+.656, .696, m["graphite"])
        post("Plunger", 0, 0, h+.656, h+1.295, .565, m["white"], .04)
        post("Plunger trim", 0, 0, h+1.12, h+1.19, .575, m["copper"])
    marks = {}
    if stage == 5:
        marks = {
            "Plunger": ((-.16,-.503,h+.946), ["Plunger"]),
            "Top film": ((-1.91,-1.588,h+.19), ["Top carrier"]),
            "Spacer": ((.938,-1.34,.29+spacing*.38), ["Pillar.005"]),
            "Base film": ((1.715,-1.594,.099), ["Lower carrier"])
        }
    return marks, (6.43, -18.66, 8.29), (0, 0, 1.17 if stage==5 else .77), 8.15, (1620, 980)


def studio_camera(args, eye, center, frame, size):
    """Set a shared orthographic camera and three soft lights for the teaching models."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.film_transparent = True
    sc.render.resolution_percentage = 100
    sc.render.resolution_x, sc.render.resolution_y = [round(n*args.scale) for n in size]
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.threads_mode, sc.render.threads = "FIXED", 6
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = True
    sc.world = bpy.data.worlds.new("Paper studio")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.78, .87, .94, 1)
    bg.inputs[1].default_value = .61
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    if args.gpu:
        pref = bpy.context.preferences.addons["cycles"].preferences
        pref.compute_device_type = args.gpu
        pref.refresh_devices()
        for dev in pref.devices:
            dev.use = dev.type==args.gpu
        if not any(dev.use for dev in pref.devices):
            raise RuntimeError("Choose a supported renderer or omit --gpu.")
        sc.cycles.device = 'GPU'
    for pos, color, radius, energy in [
        ((-5, -6, 8), (1, .975, .926), 5.8, 1250),
        ((6, -3.2, 4.2), (.837, .924, 1.), 4.2, 724),
        ((-3.5, 5., 6.45), (1, .933, .891), 4., 1230),
    ]:
        data = bpy.data.lights.new("Panel", "AREA")
        data.energy, data.color, data.size, data.shape = energy, color, radius, "DISK"
        panel = bpy.data.objects.new("Softbox", data)
        sc.collection.objects.link(panel)
        panel.location = Vector(center)+Vector(pos)
        aim(panel, center)
    data = bpy.data.cameras.new("Orthographic")
    data.type, data.ortho_scale = "ORTHO", frame
    cam = bpy.data.objects.new("Camera", data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = eye
    aim(cam, center)
    bpy.context.view_layer.update()
    return sc, cam


def setup(view, args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = paints()
    if view in ("beam", "beam_rest"):
        marks, eye, center, frame, size = beam(view=="beam", m)
    else:
        marks, eye, center, frame, size = capacitor(view, m)
        if view == "compressed":
            eye = (6.43, -18.66, 8.29)
    sc, cam = studio_camera(args, eye, center, frame, size)
    anchors=[]
    for name,(xyz,parts) in marks.items():
        pt = world_to_camera_view(sc, cam, Vector(xyz))
        anchors.append(dict(name=name, at=[round(pt.x,6), round(1-pt.y,6)], objects=parts))
    if view.startswith("beam"):
        contacts = [("Foot","Foot rim"), ("Foot rim","Support"), ("Beam","Top jaw")]
        # The free end descends below the contact plane. Evaluate only the
        # clamped patch so its height isn't confused with free-end travel.
        support = Geometry(sc, "Support")
        flexure = Geometry(sc, "Beam")
        plane = support.box[2][1]
        patch = [v for v in flexure.verts if -3.36 <= v.x <= -2.18 and v.z < plane+.06]
        if not patch or min(p.z for p in patch) < plane-1e-4:
            raise ValueError("The clamped region penetrates its support")
        tree = support.bvh()
        if min(tree.find_nearest(p)[3] for p in patch) > 1e-4:
            raise ValueError("The clamped region is floating above its support")
    else:
        contacts = [("Lower carrier","Lower electrode")]
        if view != "electrode":
            contacts.extend([("Lower electrode", "Pillar.005")])
        if view not in ("electrode", "pillars"):
            contacts.extend([("Pillar.005","Top electrode"), ("Top electrode","Top carrier")])
        if view in ("capacitor", "compressed"):
            contacts.append(("Top carrier","Loading head"))
    if anchors or contacts:
        pairs = [dict(a=a,b=b,axis="z",rule="touch") for a,b in contacts]
        result=inspect({"targets":anchors, "pairs":pairs})
        (args.out/(view+".json")).write_text(json.dumps(result,indent=2),encoding="utf8")
        if not result["ok"]:
            raise ValueError(str([line for line in result["targets"]+result["checks"] if line["issues"]]))
    if args.blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out/(view+".blend")),compress=True)
    sc.render.filepath=str(args.out/(view+".png"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--views",nargs="+",choices=VIEWS,default=VIEWS)
    p.add_argument("--scale",type=float,default=1)
    p.add_argument("--samples",type=int,default=64)
    p.add_argument("--gpu",choices=["OPTIX","CUDA","METAL","HIP","ONEAPI"])
    p.add_argument("--blend",action="store_true")
    p.add_argument("--out",type=Path,required=True)
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use a new Blender background process with --factory-startup.")
    if not (0 < args.scale <= 4 and 1 <= args.samples <= 8192):
        raise ValueError("Choose a positive render scale and sample count.")
    args.out = args.out.resolve()
    args.out.mkdir(parents=True,exist_ok=True)
    if any(args.out.iterdir()):
        raise ValueError("Use an empty directory.")
    for view in dict.fromkeys(args.views):
        setup(view,args)
