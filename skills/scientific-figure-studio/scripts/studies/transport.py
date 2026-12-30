"""Exploded electrochemical layers, filtration, droplet chips and heat pipes."""

import math

from .common import balls, blocks, box, mesh, post, profile, ring, rod, wire


def cell(view, sc):
    m = sc.m
    if view == "stack":
        for tag, x, z, metal in [
            ("Copper foil", -1.88, 0, "copper"),
            ("Aluminum foil", 1.88, 4.18, "zinc"),
        ]:
            pts = [
                (-2.9, -1.72),
                (2.9, -1.72),
                (2.9, 1.72),
                (x + 0.48, 1.72),
                (x + 0.48, 2.60),
                (x - 0.48, 2.60),
                (x - 0.48, 1.72),
                (-2.9, 1.72),
            ]
            profile(tag, pts, z, z + 0.115, m[metal], bevel=0.023)
        box("Graphite", (0, 0, 1.05), (5.64, 3.20, 0.35), m["anode"], 0.035)
        blocks(
            "Flakes",
            [
                ((i * 0.345, j * 0.334, 1.244), (0.315, 0.288, 0.038))
                for i in range(-7, 8)
                for j in range(-4, 5)
            ],
            m["charcoal"],
        )
        box("Separator", (0, 0, 2.13), (5.9, 3.48, 0.14), m["ivory"], 0.036)
        balls(
            "Porosity",
            [
                (i * 0.222, j * 0.211, 2.201, (0.038, 0.038, 0.005))
                for i in range(-12, 13)
                for j in range(-7, 8)
            ],
            m["bronze"],
            8,
            4,
        )
        box("Positive layer", (0, 0, 3.05), (5.64, 3.20, 0.25), m["leaf"], 0.035)
        balls(
            "Oxide grains",
            [
                (i * 0.323, j * 0.325, 3.278, (0.152, 0.153, 0.103))
                for i in range(-8, 9)
                for j in range(-4, 5)
            ],
            m["oxide"],
            14,
            9,
        )
        sc.mark("Al collector", (0.96, -0.32, 4.295), "Aluminum foil", "right", 0.09)
        sc.mark("Metal oxide", (-1.66, -1.60, 3.05), "Positive layer", "left", 0.27)
        sc.mark("Separator", (1.05, -1.74, 2.125), "Separator", "right", 0.50)
        sc.mark("Graphite", (-1.76, -1.60, 1.05), "Graphite", "left", 0.71)
        sc.mark("Cu collector", (1.56, -1.70, 0.07), "Copper foil", "right", 0.90)
        sc.gap("Copper foil", "Graphite", 0.72)
        sc.gap("Flakes", "Separator", 0.76)
        sc.gap("Separator", "Positive layer", 0.71)
        sc.gap("Oxide grains", "Aluminum foil", 0.78)
        return
    # Longitudinal cutaway through one electrode pair. Ion positions illustrate
    # net transfer. The external path shows electrons, not conventional current.
    for x, key in [(-3.30, "copper"), (3.30, "zinc")]:
        box("Collector", (x, 0, 1.41), (0.18, 1.21, 3.02), m[key], 0.035)
    box("Graphite", (-2.37, 0, 1.41), (1.68, 1.14, 2.90), m["anode"], 0.043)
    box("Oxide", (2.37, 0, 1.41), (1.68, 1.14, 2.90), m["leaf"], 0.043)
    box("Electrolyte", (0, 0.18, 1.41), (3.06, 0.78, 2.86), m["aqua"], 0.04)
    box("Membrane", (0, -0.36, 1.41), (0.21, 0.30, 2.86), m["ivory"], 0.03)
    blocks(
        "Gallery edges",
        [((-2.37, -0.614, 0.18 + j * 0.41), (1.55, 0.088, 0.122)) for j in range(7)],
        m["graphite"],
    )
    balls(
        "Sites",
        [
            (1.77 + i * 0.396, -0.569, 0.16 + j * 0.412, (0.156, 0.103, 0.158))
            for i in range(4)
            for j in range(7)
        ],
        m["epoxy"],
        18,
        10,
    )
    balls(
        "Lithium",
        [
            (x, -0.67, z, 0.135)
            for x, z in [
                (-2.81, 0.385),
                (-1.9, 2.435),
                (-2.38, 1.205),
                (-1.05, 0.64),
                (0.62, 0.33),
                (0.98, 2.20),
                (-0.45, 2.38),
                (1.961, 1.196),
                (2.36, 2.02),
                (2.757, 0.788),
            ]
        ],
        m["yellow"],
        24,
        14,
    )
    for sign in (-1, 1):
        wire(
            "Lead", [(3.3 * sign, 0, 2.92), (3.3 * sign, 0, 3.74), (0.68 * sign, 0, 3.74)], 0.076, m["navy"]
        )
    box("External circuit", (0, 0, 3.74), (1.36, 0.65, 0.55), m["amber"], 0.085)
    sign = 1 if view == "discharge" else -1
    sc.arrow((-1.18 * sign, -0.92, 1.48), (1.18 * sign, -0.92, 1.48), "ink")
    sc.arrow((-2.02 * sign, -0.12, 4.30), (2.02 * sign, -0.12, 4.30), "copper")
    sc.touch("Graphite", "Electrolyte", "x")
    sc.touch("Electrolyte", "Oxide", "x")
    sc.gap("Graphite", "Membrane", 1.40, "x")


def perforated(name, width, depth, bottom, top, nx, ny, radius, material):
    """Through-bores with open mouths on both sides. Cells share their outer walls."""
    n = 32
    verts = []
    faces = []
    known = {}

    def vertex(x, y, z):
        key = (round(x, 7), round(y, 7), round(z, 7))
        if key not in known:
            known[key] = len(verts)
            verts.append((x, y, z))
        return known[key]

    hx, hy = width / (2 * nx), depth / (2 * ny)
    if radius >= min(hx, hy):
        raise ValueError("Overlapping holes")
    for i in range(nx):
        x = -width / 2 + (i + 0.5) * 2 * hx
        for j in range(ny):
            y = -depth / 2 + (j + 0.5) * 2 * hy
            rows = []
            for k in range(n):
                a = 2 * math.pi * k / n
                c, s = math.cos(a), math.sin(a)
                scale = max(abs(c), abs(s))
                u, v = hx * c / scale, hy * s / scale
                rows.append(
                    [
                        vertex(x + u, y + v, bottom),
                        vertex(x + u, y + v, top),
                        vertex(x + radius * c, y + radius * s, top),
                        vertex(x + radius * c, y + radius * s, bottom),
                    ]
                )
            for k, row in enumerate(rows):
                nxt = rows[(k + 1) % n]
                a = 2 * math.pi * (k + 0.5) / n
                edge = (
                    abs(math.cos(a)) > abs(math.sin(a))
                    and i == (nx - 1 if math.cos(a) > 0 else 0)
                    or abs(math.sin(a)) > abs(math.cos(a))
                    and j == (ny - 1 if math.sin(a) > 0 else 0)
                )
                for u in range(0 if edge else 1, 4):
                    v = (u + 1) % 4
                    faces.append((row[u], nxt[u], nxt[v], row[v]))
    return mesh(name, verts, faces, material, 0.011)


def channel_cover(m):
    """Retain aligned openings through the lid and inlet and outlet ferrules."""
    import bpy

    lid = box("Channel lid", (0, 0, 3.75), (6.57, 3.73, 0.36), m["silica"], 0.072)
    for i, x in enumerate((-2.41, 2.41)):
        cutter = post("Bore", x, 0, 3.38, 4.32, 0.226, m["steel"], 0)
        op = lid.modifiers.new("Bore", "BOOLEAN")
        op.operation = "DIFFERENCE"
        op.solver = "EXACT"
        op.object = cutter
        bpy.context.view_layer.objects.active = lid
        bpy.ops.object.modifier_apply(modifier=op.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
        ring("Fitting " + str(i), x, 0, 4.04, 0.22, 0.226, 0.46, m["bronze"], 0.021)
        ring("Connector " + str(i), x, 0, 4.48, 0.66, 0.226, 0.338, m["anodized"], 0.025)


def membrane(view, sc):
    m = sc.m
    if view == "module":
        box("Permeate plenum", (0.0, 0.0, 0.23), (6.55, 3.73, 0.46), m["graphite"], 0.10)
        for i in range(9):
            box("Drainage rib", ((i - 4) * 0.682, 0, 0.587), (0.22, 3.25, 0.254), m["alloy"], 0.045)
        perforated("Support", 6.21, 3.48, 1.16, 1.46, 14, 8, 0.112, m["steel"])
        box("Membrane", (0, 0, 2.19), (6.2, 3.45, 0.135), m["ceramic"], 0.035)
        for i in range(12):
            box("Spacer", (0, -1.54 + 0.28 * i, 2.92), (5.98, 0.048, 0.054), m["anodized"], 0.012)
        for i in range(20):
            box("Cross strand", (-2.86 + i * 0.3, 0, 2.974), (0.048, 3.27, 0.054), m["epoxy"], 0.012)
        channel_cover(m)
        sc.touch("Channel lid", "Fitting 0")
        sc.touch("Fitting 1", "Connector 1")
        sc.verify("Every drainage rib is supported by the base", 4 * 0.682 + 0.11 < 6.55 / 2)
        sc.mark("Feed port", (-2.41, -0.33, 4.42), "Connector 0", "left", 0.08)
        sc.mark("Retentate port", (2.41, -0.33, 4.42), "Connector 1", "right", 0.10)
        sc.mark(
            "Feed spacer",
            (-1.49, -1.54, 2.92),
            ["Spacer", "Cross strand.005", "Cross strand.004"],
            "left",
            0.36,
        )
        sc.mark("Membrane", (1.95, -1.69, 2.24), "Membrane", "right", 0.57)
        sc.mark("Porous support", (-2.05, -1.74, 1.31), "Support", "left", 0.74)
        sc.mark("Drainage plate", (2.12, -1.865, 0.23), "Permeate plenum", "right", 0.88)
        sc.gap("Support", "Membrane", 0.65)
        sc.gap("Membrane", "Spacer", 0.60)
        sc.gap("Cross strand", "Channel lid", 0.54)
        return
    # Discontinuous strips leave real openings in the section. Small blue spheres
    # are schematic tracers. There is no computed selectivity or yield.
    cross = view == "crossflow"
    box("Fluid above", (0, 0.34, 2.425), (6.33, 0.42, 2.65), m["pale"], 0.04)
    box("Filtrate", (0, 0.34, 0.345), (6.33, 0.42, 1.03), m["aqua"], 0.04)
    blocks("Filter", [((i * 0.485, 0, 0.98), (0.347, 1.34, 0.24)) for i in range(-6, 7)], m["steel"], 0.024)
    retained = [(-2.50, 2.57), (-1.62, 1.34), (-0.75, 1.91), (0.54, 1.36), (1.73, 1.88), (2.47, 2.43)]
    balls("Retained", [(x, -0.23, z, 0.202) for x, z in retained], m["plastic"], 26, 16)
    balls(
        "Tracers",
        [
            (x, -0.23, z, 0.059)
            for x, z in [
                (-2.21, 0.41),
                (0.30, 0.21),
                (1.73, 0.43),
                (-0.7275, 0.96),
                (-2.29, 1.69),
                (0.95, 2.13),
                (-0.7275, 2.42),
                (0.91, 0.51),
                (-1.75, 0.38),
                (2.60, 1.41),
            ]
        ],
        m["water"],
        18,
        12,
    )
    if cross:
        sc.arrow((-2.70, -0.42, 3.22), (2.74, -0.42, 3.22), "ink")
    else:
        for x in (-1.17, 0.28, 1.19):
            sc.arrow((x, -0.42, 3.50), (x, -0.42, 2.40), "ink")
    for x in (-1.21, 1.21):
        sc.arrow((x, -0.66, 1.75), (x, -0.66, 0.06), "teal")
    sc.touch("Filter", "Fluid above")
    sc.touch("Filtrate", "Filter")
    sc.verify("Tracer fits through a throat. Retained particles are wider.", 0.118 < 0.485 - 0.347 < 0.404)


def droplets(view, sc):
    m = sc.m
    focus = view != "tee"
    # View is an open chip so the channel topology is visible without a lid.
    box("Backing", (0, 0, 0.135), (8, 5.05, 0.27), m["graphite"], 0.086)
    box("Channel floor", (0, 0, 0.29), (7.94, 4.99, 0.04), m["aqua"], 0.012)
    z0, z1 = 0.31, 0.74
    if focus:
        for side in (-1, 1):
            left = [
                (-4.0, 0.294),
                (-1.58, 0.294),
                (-1.28, 0.164),
                (-0.88, 0.164),
                (-0.88, 2.49),
                (-4.0, 2.49),
            ]
            right = [
                (-0.18, 2.49),
                (-0.18, 0.67),
                (0.41, 0.208),
                (0.86, 0.208),
                (1.35, 0.584),
                (4.0, 0.584),
                (4.0, 2.49),
            ]
            for part, pts in [("Inlet wall", left), ("Outlet wall", right)]:
                profile(part, [(x, y * side) for x, y in pts], z0, z1, m["silica"], bevel=0.041)
        feed = [
            (-3.99, -0.20),
            (-1.68, -0.20),
            (-1.31, -0.127),
            (-0.71, -0.127),
            (-0.35, -0.117),
            (0.20, -0.135),
            (0.36, -0.05),
            (0.37, 0.05),
            (0.20, 0.135),
            (-0.35, 0.117),
            (-0.71, 0.127),
            (-1.31, 0.127),
            (-1.68, 0.20),
            (-3.99, 0.20),
        ]
        profile("Dispersed stream", feed, 0.312, 0.495, m["amber"], bevel=0.048)
        loc = [
            (0.72, 0, 0.46, (0.186, 0.153, 0.14)),
            (1.73, 0, 0.535, (0.332, 0.324, 0.22)),
            (2.70, 0, 0.535, (0.332, 0.324, 0.22)),
            (3.61, 0, 0.535, (0.332, 0.324, 0.22)),
        ]
    else:
        box("Lower wall", (0, -1.5375, 0.525), (8, 1.905, 0.43), m["silica"], 0.04)
        box("Upstream wall", (-2.67, 1.5375, 0.525), (2.66, 1.905, 0.43), m["silica"], 0.04)
        box("Downstream wall", (1.68, 1.5375, 0.525), (4.64, 1.905, 0.43), m["silica"], 0.04)
        box("Dispersed stream", (-0.99, 1.595, 0.445), (0.496, 1.79, 0.27), m["amber"], 0.08)
        loc = [
            (-0.99, 0.279, 0.535, (0.308, 0.342, 0.22)),
            (0.05, 0, 0.535, (0.368, 0.330, 0.22)),
            (1.26, 0, 0.535, (0.368, 0.330, 0.22)),
            (2.47, 0, 0.535, (0.368, 0.33, 0.22)),
            (3.63, 0, 0.535, (0.33, 0.330, 0.22)),
        ]
    balls("Droplets", loc, m["plastic"], 36, 18)
    if view == "chip":
        sc.mark("Inner fluid", (-2.74, 0, 0.495), "Dispersed stream", "left", 0.37)
        sc.mark("Upper inlet", (-0.52, 1.49, 0.31), "Channel floor", "left", 0.08)
        sc.mark("Lower inlet", (-0.52, -1.53, 0.31), "Channel floor", "left", 0.77)
        sc.mark("Neck", (0.09, 0, 0.46), "Dispersed stream", "right", 0.23)
        sc.mark("Droplet", (2.70, 0, 0.73), "Droplets", "right", 0.48)
        sc.mark("Outlet wall", (2.56, -1.28, 0.74), "Outlet wall", "right", 0.88)
    else:
        if focus:
            for side in (-1, 1):
                sc.arrow((-0.53, 2.23 * side, 0.48), (-0.53, 0.79 * side, 0.48), "teal")
        else:
            sc.arrow((-0.99, 2.26, 0.56), (-0.99, 0.92, 0.56), "copper")
        sc.arrow((-3.67, 0, 0.58), (-1.94, 0, 0.58), "copper" if focus else "teal")
    if focus:
        sc.touch("Channel floor", "Inlet wall")
        sc.verify("Narrow drop clears the orifice", 0.153 < 0.208)
    else:
        sc.touch("Channel floor", "Lower wall")
    sc.touch("Backing", "Channel floor")


def heatpipe(view, sc):
    m = sc.m
    full = view == "section"
    length = 6.32 if full else 3.94
    edges = (0.97 * math.pi, 2.46 * math.pi)
    ring("Cut shell", 0, 0, 0, length, 1.12, 1.28, m["copper"], 0.017, "x", edges)
    if view == "grooves":
        for i in range(23):
            a = edges[0] + i * (edges[1] - edges[0]) / 23
            ring(f"Axial rib {i}", 0, 0, 0, length, 0.929, 1.12, m["bronze"], 0.009, "x", (a, a + 0.087))
        sc.verify("Channels alternate with ribs", 0.087 < (edges[1] - edges[0]) / 23)
    else:
        ring("Wick", 0, 0, 0, length, 0.993, 1.12, m["alloy"], 0.012, "x", edges)
        pts = []
        for i in range(19 if full else 30):
            a = edges[0] + 0.055 + i * (edges[1] - edges[0] - 0.11) / (18 if full else 29)
            for j in range(-int((length - 0.19) / 0.264), int((length - 0.19) / 0.264) + 1):
                pts.append((j * 0.132, 0.947 * math.cos(a), 0.947 * math.sin(a), 0.046))
        balls("Wick texture", pts, m["steel"], 11, 6)
        sc.verify("Vapor space remains open", 0.947 - 0.046 > 0.88)
    if not full:
        return
    for side, part in [(-1, "Evaporator"), (1, "Condenser")]:
        x = side * 3.971
        ring(part, x, 0, 0, 1.622, 1.12, 1.28, m["copper"], 0.016, "x")
        ring(part + " wick", x, 0, 0, 1.622, 0.993, 1.12, m["alloy"], 0.01, "x")
        rod(part + " cap", (side * 4.782, 0, 0), (side * 4.925, 0, 0), 1.28, m["copper"], 0.028)
    box("Heater", (-3.976, 0, -1.613), (1.658, 1.63, 0.666), m["red"], 0.078)
    for j in range(5):
        ring("Fin " + str(j), 3.343 + j * 0.311, 0, 0, 0.112, 1.28, 1.68, m["steel"], 0.017, "x")
    sc.mark("Heater", (-4.04, -0.815, -1.575), "Heater", "left", 0.784)
    sc.mark("Evaporator", (-3.862, -1.28, 0), "Evaporator", "left", 0.41)
    sc.mark("Wick", (-1.828, -0.155, 0.983), ["Wick", "Wick texture"], "left", 0.123)
    sc.mark("Cooling fins", (3.96, -0.831, 1.416), ["Fin 2", "Fin 3", "Fin 4"], "right", 0.173)
    sc.mark("Condenser", (4.91, -0.538, 0.766), "Condenser cap", "right", 0.587)
    sc.mark("Copper shell", (1.53, -1.208, -0.42), "Cut shell", "right", 0.855)
    sc.arrow((-2.42, 0, 0.562), (2.42, 0, 0.562), "copper")
    sc.arrow((2.40, 0.83, -0.385), (-2.40, 0.83, -0.385), "blue")
    sc.touch("Heater", "Evaporator")
    sc.touch("Evaporator", "Cut shell", "x")
    sc.touch("Cut shell", "Condenser", "x")
    sc.gap("Fin 0", "Fin 1", 0.198, "x")
