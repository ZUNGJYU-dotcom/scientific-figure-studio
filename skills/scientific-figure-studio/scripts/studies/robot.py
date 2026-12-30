"""Original six-axis teaching arm with a machined parallel-jaw end effector.

The shoulder, elbow and pitch joint articulate in a vertical plane. Base yaw,
forearm roll and flange roll stay fixed. No proprietary CAD or joint limits.
"""

import math

from mathutils import Vector
from .common import TAU, box, mesh, paint, post, profile, rod

HEIGHT = 2.32
UPPER = 3.70
FOREARM = 5.32
GRASP_X = 4.05
GRASP_Z = 3.65
AXIS_Y = 0.44
PART_R = 0.423
OPEN = 0.681


def pose(progress):
    """The elbow-up branch of a planar wrist-center construction."""
    x = GRASP_X + 0.64 * progress
    z = GRASP_Z + 1.35 * progress
    reach = math.hypot(x, z - HEIGHT)
    cosine = (UPPER**2 + reach**2 - FOREARM**2) / (2 * UPPER * reach)
    if abs(cosine) > 1.0:
        raise ValueError("Unreachable wrist center")
    theta = math.atan2(z - HEIGHT, x) + math.acos(cosine)
    a = Vector((0, AXIS_Y, HEIGHT))
    b = a + UPPER * Vector((math.cos(theta), 0, math.sin(theta)))
    c = Vector((x, AXIS_Y, z))
    return a, b, c


def turning(name, base, axis, stations, material):
    """Lathe a filleted turned component about its mating axis."""
    unit = Vector(axis).normalized()
    basis = unit.to_track_quat("Z", "Y")
    u, v = basis @ Vector((1, 0, 0)), basis @ Vector((0, 1, 0))
    vertices = []
    faces = []
    n = 80
    for depth, radius in stations:
        for i in range(n):
            angle = i * TAU / n
            vertices.append(
                tuple(Vector(base) + unit * depth + radius * (u * math.cos(angle) + v * math.sin(angle)))
            )
    for j in range(len(stations) - 1):
        for k in range(n):
            a = j * n + k
            b = j * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.extend([tuple(reversed(range(n))), tuple(range(len(vertices) - n, len(vertices)))])
    ob = mesh(name, vertices, faces, material, 0, True)
    ob.data.polygons[-1].use_smooth = False
    ob.data.polygons[-2].use_smooth = False
    return ob


def disc(name, origin, axis, a, b, r, m, edge=0.014, sides=72):
    v = Vector(axis).normalized()
    p = Vector(origin)
    return rod(name, p + a * v, p + b * v, r, m, edge, sides)


def fixation(center, normal, r, m):
    p = Vector(center)
    disc("Bolt", p, normal, 0, r * 0.3, r, m["bolt"], r * 0.09, 24)
    disc("Socket", p, normal, r * 0.3, r * 0.316, r * 0.56, m["seal"], 0.0007, 6)


def bolt_circle(center, normal, distance, r, m, n=8):
    q = Vector(normal).to_track_quat("Z", "Y")
    for i in range(n):
        a = TAU * (i + 0.5) / n
        p = Vector(center) + q @ Vector((distance * math.cos(a), distance * math.sin(a), 0))
        fixation(p, normal, r, m)


def panel(name, pts, front, back, material, bevel):
    return profile(name, [(x, -z) for x, z in pts], front, back, material, axis="y", bevel=bevel)


def cast_link(name, a, b, ra, rb, front, back, material, edge):
    dx, dz = b.x - a.x, b.z - a.z
    angle = math.atan2(dz, dx)
    alpha = math.acos((ra - rb) / math.hypot(dx, dz))
    outline = []
    for p, r, start, stop in [
        (a, ra, angle + alpha, angle + TAU - alpha),
        (b, rb, angle - alpha, angle + alpha),
    ]:
        for k in range(49):
            u = start + (stop - start) * k / 48
            outline.append((p.x + math.cos(u) * r, p.z + math.sin(u) * r))
    return panel(name, outline, front, back, material, edge)


def hub(name, p, y, r, m):
    a = (p.x, y, p.z)
    normal = (0, -1, 0)
    disc(name + " seat", a, normal, 0, 0.053, r, m["brushed"], 0.013)
    disc(name + " gasket", a, normal, 0.053, 0.087, r * 0.944, m["seal"], 0.012)
    disc(name, a, normal, 0.087, 0.146, r * 0.88, m["dark"], 0.026)
    disc(name + " lip", a, normal, 0.146, 0.169, r * 0.634, m["gunmetal"], 0.008)
    disc(name + " cover", a, normal, 0.169, 0.199, r * 0.58, m["graphite"], 0.011)
    disc(name + " spindle", a, normal, 0.199, 0.209, r * 0.254, m["gunmetal"], 0.004)
    bolt_circle((p.x, y - 0.146, p.z), normal, r * 0.756, r * 0.058, m, 8)


def foundation(a, b, m):
    normal = (0, 0, 1)
    turning(
        "Mount",
        (0, 0, 0),
        normal,
        [(0, 1.30), (0.023, 1.366), (0.073, 1.396), (0.208, 1.396), (0.237, 1.371), (0.261, 1.329)],
        m["gunmetal"],
    )
    bolt_circle((0, 0, 0.261), normal, 1.205, 0.091, m, 8)
    turning(
        "Pedestal",
        (0, 0, 0),
        normal,
        [
            (0.261, 1.087),
            (0.289, 1.124),
            (0.351, 1.124),
            (0.402, 1.084),
            (0.48, 1.03),
            (0.627, 0.903),
            (0.669, 0.889),
            (0.675, 0.878),
        ],
        m["porcelain"],
    )
    post("Lower trim", 0, 0, 0.675, 0.747, 0.905, m["brushed"], 0.012)
    post("Base joint", 0, 0, 0.747, 0.951, 0.91, m["dark"], 0.036)
    post("Parting line", 0, 0, 0.951, 0.994, 0.875, m["seal"], 0.009)
    post("Safety stripe", 0, 0, 0.994, 1.041, 0.887, m["signal"], 0.007)
    turning(
        "Turntable",
        (0, 0, 1.041),
        normal,
        [(0, 0.907), (0.064, 0.965), (0.175, 0.971), (0.23, 0.937), (0.28, 0.864), (0.312, 0.79)],
        m["porcelain"],
    )
    shape = [(-0.857, 1.224), (0.887, 1.224)]
    for j in range(61):
        u = math.pi * j / 60
        shape.append((0.868 * math.cos(u), a.z + 0.868 * math.sin(u)))
    panel("Turret", shape, -0.117, 0.858, m["porcelain"], 0.112)
    for i in range(5):
        x = -0.359 + 0.157 * i
        box("Housing vent", (x, 0.862, 2.276), (0.056, 0.012, 0.452), m["gunmetal"], 0.005)
    # The shoulder and elbow ride on separate bearing journals along y.
    for at, name, rad in [(a, "Shoulder bearing", 0.729), (b, "Elbow bearing", 0.588)]:
        start = 0.117 if name.startswith("Shoulder") else 0.222
        disc(name, at, (0, -1, 0), AXIS_Y + start, AXIS_Y + 0.289, rad, m["dark"], 0.014)
        disc(
            name + " race", at, (0, -1, 0), AXIS_Y + 0.289, AXIS_Y + 0.337, rad * 0.93, m["brushed"], 0.009
        )
    cast_link("Upper link", a, b, 0.845, 0.699, -1.126, -0.337, m["porcelain"], 0.116)
    direction = (b - a).normalized()
    transverse = Vector((direction.z, 0, -direction.x))
    lo, hi = a + direction * 0.91, b - direction * 0.85
    cast_link("Inset bezel", lo, hi, 0.389, 0.255, -1.143, -1.126, m["gunmetal"], 0.006)
    cast_link("Cover panel", lo, hi, 0.370, 0.233, -1.168, -1.143, m["cloud"], 0.009)
    for point in (lo, hi):
        fixation((point.x, -1.168, point.z), (0, -1, 0), 0.046, m)
    for i in range(4):
        p = a + (1.24 + 0.113 * i) * direction
        cast_link(
            "Motor vent",
            p - 0.17 * transverse,
            p + 0.17 * transverse,
            0.028,
            0.028,
            -1.18,
            -1.168,
            m["gunmetal"],
            0.005,
        )
    hub("Shoulder", a, -1.126, 0.723, m)
    hub("Elbow", b, -1.126, 0.584, m)


def wrist(b, c, m):
    u = (c - b).normalized()
    normal = (0, -1, 0)
    disc("Elbow joint", b, normal, -0.509, 0.662, 0.742, m["porcelain"], 0.082)
    disc("Rear servo", b, (0, 1, 0), 0.509, 0.742, 0.602, m["gunmetal"], 0.042)
    # Coaxial white servo housing, black joint and tapered roll member.
    turning(
        "Elbow housing",
        b,
        u,
        [
            (-1.12, 0.474),
            (-1.108, 0.549),
            (-1.051, 0.620),
            (-0.977, 0.648),
            (0.68, 0.648),
            (1.19, 0.603),
            (1.346, 0.582),
            (1.402, 0.54),
        ],
        m["porcelain"],
    )
    disc("Motor back", b, u, -1.218, -1.12, 0.518, m["gunmetal"], 0.031)
    disc("Motor grille", b, u, -1.243, -1.218, 0.432, m["dark"], 0.008)
    disc("Proximal ring", b, u, 1.402, 1.506, 0.574, m["brushed"])
    disc("Forearm roll", b, u, 1.506, 1.867, 0.584, m["dark"], 0.028)
    disc("Seal", b, u, 1.867, 1.929, 0.567, m["seal"], 0.009)
    disc("Retainer", b, u, 1.929, 2.003, 0.564, m["brushed"])
    axis = Vector((0, -1, 0))
    up = axis.cross(u).normalized()
    for i in range(12):
        direction = axis * math.cos(i * TAU / 12) + up * math.sin(i * TAU / 12)
        fixation(b + u * 1.673 + direction * 0.583, direction, 0.046, m)
    turning(
        "Forearm",
        b,
        u,
        [(2.003, 0.502), (2.043, 0.543), (2.13, 0.55), (3.724, 0.449), (3.872, 0.412), (3.919, 0.381)],
        m["porcelain"],
    )
    disc("Distal ring", b, u, 3.919, 4.074, 0.411, m["dark"], 0.019)
    disc("Distal rim", b, u, 4.074, 4.136, 0.401, m["signal"], 0.009)
    cast_link("Wrist fork", b + u * 4.46, c, 0.369, 0.502, 0.04, 0.879, m["cloud"], 0.069)
    hub("Wrist", c, 0.04, 0.442, m)
    disc("Pitch housing", c, (0, 1, 0), 0.439, 0.568, 0.37, m["gunmetal"], 0.026)
    # The wrist pitch compensates for forearm inclination. Tool z stays vertical.
    down = (0, 0, -1)
    turning(
        "Wrist neck",
        c,
        down,
        [(0.334, 0.308), (0.497, 0.331), (0.627, 0.366), (0.741, 0.377)],
        m["porcelain"],
    )
    disc("Flange joint", c, down, 0.741, 0.900, 0.401, m["dark"], 0.016)
    disc("Tool flange", c, down, 0.900, 1.014, 0.417, m["brushed"], 0.016)
    disc("Adapter", c, down, 1.014, 1.13, 0.463, m["gunmetal"], 0.017)
    return b + u * 1.723 + axis * 0.56


def parallel_tool(c, gap, m):
    x, y, z = c
    front = (0, -1, 0)
    box("Mounting shoe", (x, y, z - 1.201), (1.66, 0.858, 0.142), m["brushed"], 0.031)
    for side in (-1, 1):
        for p in (-1, 1):
            post("Cap screw", x + side * 0.682, y + p * 0.269, z - 1.13, z - 1.048, 0.073, m["dark"], 0.011)
    box("Gripper", (x, y, z - 1.581), (2.174, 0.906, 0.618), m["dark"], 0.062)
    box("Actuator insert", (x, y - 0.462, z - 1.578), (1.63, 0.018, 0.361), m["gunmetal"], 0.008)
    box("Indicator", (x, y - 0.478, z - 1.553), (0.424, 0.014, 0.063), m["signal"], 0.006)
    for side in (-1, 1):
        for vertical in (-1, 1):
            fixation((x + side * 0.946, y - 0.453, z - 1.575 + vertical * 0.167), front, 0.048, m)
        for p in (-1, 1):
            disc(
                "Service port",
                (x, y + p * 0.23, z - 1.57),
                (side, 0, 0),
                1.087,
                1.159,
                0.104,
                m["brushed"],
                0.012,
            )
            disc(
                "Port face", (x, y + p * 0.23, z - 1.57), (side, 0, 0), 1.159, 1.18, 0.064, m["seal"], 0.007
            )
    box("Rail", (x, y, z - 1.958), (2.136, 0.743, 0.136), m["brushed"], 0.019)
    for j, side in enumerate((-1, 1)):
        station = x + side * (gap + 0.156)
        box(f"Guide {j}", (station, y, z - 2.126), (0.437, 0.702, 0.2), m["gunmetal"], 0.017)
        p = [
            (0.063, -2.226),
            (0.369, -2.226),
            (0.369, -2.509),
            (0.268, -2.689),
            (0.237, -3.259),
            (0.190, -3.301),
            (0.063, -3.301),
        ]
        pts = [(x + side * (gap + a), z + b) for a, b in p]
        panel(f"Finger {j}", pts, y - 0.308, y + 0.308, m["brushed"], 0.021)
        for t in (2.316, 2.463):
            fixation((x + side * (gap + 0.22), y - 0.308, z - t), front, 0.046, m)
        box(f"Pad {j}", (x + side * (gap + 0.0315), y, z - 2.979), (0.063, 0.618, 0.63), m["seal"], 0.009)
        for q in range(5):
            box(
                "Grip rib",
                (x + side * (gap + 0.141), y - 0.312, z - 2.838 - 0.076 * q),
                (0.117, 0.008, 0.018),
                m["gunmetal"],
                0.003,
            )


def arm(view, sc):
    m = sc.m
    for name, code, rough, metal in [
        ("porcelain", "E0E5E8", 0.319, 0.11),
        ("cloud", "C9D3D9", 0.30, 0.24),
        ("dark", "1B2939", 0.34, 0.42),
        ("brushed", "B1C0C9", 0.27, 0.79),
        ("gunmetal", "516377", 0.325, 0.68),
        ("bolt", "C7D1DC", 0.29, 0.72),
        ("seal", "0A1723", 0.46, 0.14),
        ("signal", "E88C24", 0.35, 0.38),
    ]:
        m[name] = paint(name, code, rough, metal)
    progress = 1.0 if view == "transfer" else 0.0
    a, b, c = pose(progress)
    gap = OPEN if view in ("arm", "approach") else PART_R
    foundation(a, b, m)
    roll = wrist(b, c, m)
    parallel_tool(c, gap, m)
    x, y, z = c
    bottom = 0.132 + (c.z - GRASP_Z)
    post("Fixture", GRASP_X, y, 0, 0.132, 0.825, m["gunmetal"], 0.028)
    post("Workpiece", x, y, bottom, bottom + 1.069, PART_R, m["plastic"], 0.039)
    post("Face", x, y, bottom + 1.069, bottom + 1.097, 0.378, m["gold"], 0.011)
    post("Recess", x, y, bottom + 1.097, bottom + 1.101, 0.202, m["clay"], 0.001)
    sc.touch("Mount", "Pedestal")
    sc.touch("Upper link", "Shoulder bearing race", "y")
    sc.touch("Upper link", "Elbow bearing race", "y")
    sc.gap("Turntable", "Upper link", 0.10)
    sc.gap("Upper link", "Elbow housing", 0.12, "y")
    sc.touch("Mounting shoe", "Adapter")
    sc.touch("Gripper", "Mounting shoe")
    sc.touch("Rail", "Gripper")
    sc.gap("Face", "Rail", 0.35)
    sc.touch("Pad 1", "Finger 1", "x")
    sc.touch("Finger 0", "Pad 0", "x")
    for j in (0, 1):
        sc.touch(f"Guide {j}", "Rail")
        sc.touch(f"Finger {j}", f"Guide {j}")
    if gap > PART_R:
        sc.gap("Pad 0", "Workpiece", 0.25, "x")
        sc.gap("Workpiece", "Pad 1", 0.25, "x")
    else:
        sc.touch("Pad 0", "Workpiece", "x")
        sc.touch("Workpiece", "Pad 1", "x")
    if progress:
        sc.gap("Fixture", "Workpiece", 1.34)
    else:
        sc.touch("Fixture", "Workpiece")
    sc.gap("Fixture", "Pad 0", 0.21)
    sc.verify(
        "Constant center distances across the sampled poses",
        abs((a - b).length - UPPER) < 1.0e-5 and abs((b - c).length - FOREARM) < 1.0e-5,
    )
    sc.verify("Both carriages stay on the guide", gap + 0.156 + 0.437 / 2 <= 2.136 / 2)
    sc.verify("Pads sit within the workpiece height", bottom < z - 3.294 < z - 2.664 < bottom + 1.069)
    if view == "arm":
        sc.mark("J1  Base", (0, -0.90, 0.857), "Base joint", "left", 0.899)
        sc.mark("J2  Shoulder", (a.x, -1.332, a.z), "Shoulder spindle", "left", 0.636)
        sc.mark("J3  Elbow", (b.x, -1.332, b.z), "Elbow spindle", "left", 0.146)
        sc.mark("J4  Forearm roll", tuple(roll), "Forearm roll", "right", 0.079)
        sc.mark("J5  Wrist pitch", (x, -0.164, z), "Wrist spindle", "right", 0.307)
        sc.mark("J6  Tool flange", (x, y - 0.412, z - 0.956), "Tool flange", "right", 0.48)
        sc.mark("Parallel jaw", (x + gap + 0.15, y - 0.305, z - 2.70), "Finger 1", "right", 0.742)
        sc.mark("Workpiece", (x, y - PART_R, bottom + 0.442), "Workpiece", "right", 0.93)
