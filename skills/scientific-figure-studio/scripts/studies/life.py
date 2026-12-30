"""Original anatomical teaching views, with schematic proportions and colors."""

import math

from .common import TAU, ball, box, mesh, paint, profile, ring, rod, wire


def stomata(view, sc):
    m = sc.m
    m.update(
        lime=paint("Cell interior", "ADD66E", 0.43, 0.02),
        cuticle=paint("Cuticle", "418C58", 0.46, 0.02),
        wall=paint("Cell wall", "217456", 0.42, 0.02),
        chlorophyll=paint("Chloroplast", "358637", 0.33, 0.05),
        grass=paint("Pavement", "A6CFB3", 0.43, 0.02),
        mint=paint("Green surface", "C2DCAE", 0.41, 0.01),
    )
    # A section through a patch of epidermis. The dark field is below the pore.
    box("Air space", (0, 0, -0.36), (7.92, 5.52, 0.28), m["graphite"], 0.092)
    n = 18

    def seam(j, t):
        j = j % n
        a = TAU * j / n
        b = a + (0.027 * math.sin(j * 4 * TAU / n) + 0.036 * math.sin(t * TAU * 1.36 + j)) * t
        x, y = 2.68 * math.cos(a), 1.76 * math.sin(a)
        u, v = math.cos(b), math.sin(b)
        length = min(3.97 / max(abs(u), 1.0e-9), 2.77 / max(abs(v), 1.0e-9))
        return (x * (1 - t) + t * u * length, y * (1 - t) + t * v * length)

    for k in range(n):
        sides = [seam(k, j / 12) for j in range(13)]
        a, b = seam(k, 1), seam(k + 1, 1)
        if abs(abs(a[0]) - 3.97) < 0.001 and abs(abs(b[1]) - 2.77) < 0.001:
            sides.append((a[0], b[1]))
        elif abs(abs(b[0]) - 3.97) < 0.001 and abs(abs(a[1]) - 2.77) < 0.001:
            sides.append((b[0], a[1]))
        sides += [seam(k + 1, j / 12) for j in range(12, -1, -1)]
        sides += [
            (2.68 * math.cos(TAU * (k + 1 - j / 9) / n), 1.76 * math.sin(TAU * (k + 1 - j / 9) / n))
            for j in range(1, 9)
        ]
        profile(
            "Pavement %02d" % k,
            sides,
            -0.22,
            0.096 + 0.015 * (k % 3),
            m[("grass", "mint", "sage")[k % 3]],
            bevel=0.042,
        )
    gap = 0.64 if view != "closed" else 0.012

    def edges(x):
        q = max(0, 1 - (x / 2.68) ** 2)
        return gap * q**1.35, 1.76 * math.sqrt(q)

    for j, side in enumerate((1, -1)):

        def plate(radius, offset):
            top = []
            lower = []
            for k in range(97):
                a = math.pi * k / 96
                x = radius * math.cos(a)
                inner, outer = edges(x)
                if offset:
                    w = (1 - math.cos(a) ** 2) ** 0.5
                    mid = (outer + inner) / 2
                    h = max(0.0, (outer - inner) / 2 - offset) * min(1.0, w * 2.3)
                    high, low = mid + h, mid - h
                else:
                    high, low = outer, inner
                top.append((x, side * high))
                lower.append((x, side * low))
            return [(x, min(y, z), max(y, z)) for (x, y), (_, z) in zip(top, lower)]

        def crescent(name, coords, lo, hi, material):
            # Tessellate each strip so a cap can never bridge the concave pore.
            verts = []
            faces = []
            for x, y0, y1 in reversed(coords[1:-1]):
                verts.extend([(x, y0, lo), (x, y1, lo), (x, y1, hi), (x, y0, hi)])
            for n in range(len(verts) // 4 - 1):
                for k in range(4):
                    a = 4 * n + k
                    b = 4 * n + (k + 1) % 4
                    faces.append((a, b, b + 4, a + 4))
            faces.extend([(3, 2, 1, 0), tuple(range(len(verts) - 4, len(verts)))])
            mesh(name, verts, faces, material, 0.012)

        name = "Upper guard cell" if j == 0 else "Lower guard cell"
        crescent(name, plate(2.68, 0), -0.22, 0.42, m["wall"])
        crescent("Interior " + str(j), plate(2.55, 0.115), 0.42, 0.515, m["lime"])
        for i, x in enumerate([-2.02, -1.59, -1.11, -0.66, 0.61, 1.12, 1.61, 2.04]):
            lo, hi = edges(x)
            y = ((hi + lo) / 2 + (hi - lo) * (0.096 if (i + j) % 2 else -0.096)) * side
            ball("Chloroplast %d %d" % (j, i), (x, y, 0.547), (0.177, 0.114, 0.065), m["chlorophyll"])
            for d in (-0.064, 0, 0.064):
                box("Granum", (x + d, y, 0.602), (0.025, 0.095, 0.014), m["cuticle"], 0.005)
            if view == "anatomy" and j == 0 and i == 5:
                sc.mark("Chloroplast", (x, y + 0.060, 0.602), "Chloroplast 0 5", "right", 0.18)
        i, o = edges(0.0)
        y = side * (i + o) / 2
        ball("Nucleus " + str(j), (0, y, 0.576), (0.383, 0.255, 0.135), m["violet"])
        ball("Nucleolus " + str(j), (-0.08, y - 0.033, 0.703), (0.10, 0.087, 0.041), m["navy"])
        if view == "anatomy" and j == 1:
            sc.mark("Nucleus", (0.18, y, 0.687), "Nucleus 1", "right", 0.79)
    if view == "anatomy":
        sc.mark("Guard cell", (-1.42, 1.31, 0.503), "Interior 0", "left", 0.22)
        sc.mark("Stomatal pore", (-0.72, 0, -0.22), "Air space", "left", 0.53)
        sc.mark(
            "Epidermis", (-2.94, -1.96, 0.103), ["Pavement 10", "Pavement 11", "Pavement 12"], "left", 0.81
        )
        sc.mark("Cell wall", (2.36, -0.795, 0.395), "Lower guard cell", "right", 0.55)
    sc.touch("Air space", "Upper guard cell")
    sc.touch("Upper guard cell", "Interior 0")
    sc.verify(
        "Two guard cell margins remain ordered",
        all(edges(j * 0.01)[0] < edges(j * 0.01)[1] for j in range(-267, 268)),
    )


def axon(view, sc):
    m = sc.m
    rod("Axon", (-4.45, 0, 0), (4.45, 0, 0), 0.395, m["amber"], 0.031)
    ring("Axolemma", 0, 0, 0, 8.88, 0.395, 0.431, m["copper"], 0.01, "x")
    if view != "bare":
        for i, x in enumerate((-2.78, 0, 2.78)):
            for layer in range(5):
                r = 0.448 + layer * 0.084
                key = "pale" if layer % 2 == 0 else "rubber"
                length = 2.29 - 0.014 * layer - 0.010 * layer**2
                if view == "section" and i == 2:
                    length -= 0.16 * layer
                ring(f"Wrap {i} {layer}", x, 0, 0, length, r, r + 0.083, m[key], 0.011, "x")
            if view == "section":
                ball(f"Glial nucleus {i}", (x, -0.68, 0.60), (0.39, 0.142, 0.141), m["violet"])
        sc.gap("Wrap 0 4", "Wrap 1 4", 0.43, "x")
        sc.gap("Wrap 1 4", "Wrap 2 4", 0.43, "x")
    if view in ("bare", "wrapped"):
        sites = [-1.39, 1.39] if view == "wrapped" else [-3.80 + i * 0.755 for i in range(11)]
        for x in sites:
            for deg in (45, 88, 131):
                a = math.radians(deg)
                u, v = -math.sin(a), math.cos(a)
                rod(
                    "Membrane channel",
                    (x, u * 0.428, v * 0.428),
                    (x, u * 0.508, v * 0.508),
                    0.070,
                    m["violet"],
                    0.015,
                    24,
                )
    if view == "section":
        sc.mark("Myelin sheath", (-3.24, -0.78, 0.354), "Wrap 0 4", "left", 0.25)
        sc.mark("Node of Ranvier", (-1.476, -0.426, 0.03), "Axolemma", "left", 0.72)
        sc.mark("Glial nucleus", (0, -0.749, 0.657), "Glial nucleus 1", "right", 0.14)
        sc.mark("Myelin layers", (3.77, -0.505, 0.312), [f"Wrap 2 {j}" for j in range(5)], "right", 0.54)
        sc.mark("Axon", (4.45, -0.04, 0.07), "Axon", "right", 0.84)
    else:
        stops = (
            [-4.18, -1.39, 1.39, 4.18] if view == "wrapped" else [-4.18 + i * 8.36 / 8 for i in range(9)]
        )
        for a, b in zip(stops, stops[1:]):
            sc.arrow((a + 0.095, 0, 1.18), (b - 0.095, 0, 1.18), "teal")
    sc.verify("Axon and sheath share a longitudinal axis", 0.395 < 0.431 < 0.448)


def section(name, profiles, y, thickness, m, bevel=0.018):
    return profile(name, [(x, -z) for x, z in profiles], y, y + thickness, m, axis="y", bevel=bevel)


def eye(view, sc):
    m = sc.m
    # A didactic sagittal section with cut faces. The pupil is an aperture in the iris.
    edge = 0.993
    for name, inside, outside, key in [
        ("Sclera", 2.29, 2.52, "white"),
        ("Choroid", 2.16, 2.29, "clay"),
        ("Retina", 2.02, 2.16, "amber"),
    ]:
        ring(name, 0, 0, 0, 0.62, inside, outside, m[key], 0.022, "y", (-edge, math.pi + edge))
    front = -2.52 * math.sin(edge)
    zedge = 2.52 * math.cos(edge)
    arc = [(front - 0.68 * (1 - (i / 36) ** 2), zedge * i / 36) for i in range(-36, 37)]
    inner = [(x + 0.142, z) for x, z in arc]
    section("Cornea", arc + inner[::-1], -0.31, 0.62, m["cyan"], 0.023)
    # A back plane tints the otherwise open cavity. It is behind the iris and lens.
    boundary = [
        (2.02 * math.sin(t), 2.02 * math.cos(t))
        for t in [-edge + (math.pi + 2 * edge) * k / 128 for k in range(129)]
    ]
    section("Vitreous", boundary + inner, 0.302, 0.19, m["pale"])
    near = view == "near"
    width = 0.453 if near else 0.295
    height = 0.955 if near else 1.036
    ball("Lens", (-1.188, 0, 0), (width, 0.282, height), m["aqua"])
    for sign in (-1, 1):
        iris = [(-1.922, 0.486), (-1.754, 0.48), (-1.562, 1.154), (-1.756, 1.344), (-1.90, 1.07)]
        section("Iris", [(x, sign * z) for x, z in iris], -0.296, 0.44, m["anodized"], 0.023)
        muscle = [
            (-1.78, 1.167),
            (-1.424, 1.17 if near else 1.34),
            (-0.98, 1.704),
            (-0.96, 1.775),
            (-1.39, 1.452),
        ]
        section("Ciliary body", [(x, sign * z) for x, z in muscle], -0.295, 0.53, m["red"], 0.026)
        for ox in (-0.084, 0.0, 0.084):
            wire(
                "Zonule",
                [
                    (-1.188 + ox, 0, sign * height * 0.985),
                    (-1.41 + ox, -0.02, sign * (1.234 if near else 1.387)),
                ],
                0.020,
                m["gold"],
            )
    rod("Optic nerve", (2.34, 0.12, -0.715), (3.64, 0.12, -1.24), 0.286, m["sand"], 0.041)
    if view == "anatomy":
        sc.mark("Cornea", (-2.72, -0.295, 0.10), "Cornea", "left", 0.46)
        sc.mark("Iris", (-1.79, -0.29, -0.91), ["Iris", "Iris.001"], "left", 0.81)
        sc.mark("Lens", (-1.19, -0.276, 0.20), "Lens", "left", 0.24)
        sc.mark("Retina", (1.33, -0.295, 1.62), "Retina", "right", 0.18)
        sc.mark("Vitreous body", (0.38, 0.31, -0.15), "Vitreous", "right", 0.48)
        sc.mark("Optic nerve", (3.12, -0.14, -1.03), "Optic nerve", "right", 0.84)
    else:
        # Only central paraxial directions are illustrated. There is no optical simulation.
        axial = -1.188
        for side in (-1, 1):
            a = 0.098 if near else 0.31
            sc.arrow((-3.88, -0.46, side * a), (-2.79, -0.46, side * 0.31), "copper", False)
            sc.arrow(
                (-2.79, -0.46, side * 0.31),
                (axial, -0.46, side * (0.399 if near else 0.27)),
                "copper",
                False,
            )
            sc.arrow((axial, -0.46, side * (0.399 if near else 0.27)), (2.022, -0.46, 0), "copper", False)
    sc.verify("Anterior surface is clear of the lens", front < -1.188 - width)
    sc.gap("Lens", "Optic nerve", 2.9, "x")


def ultrasound(view, sc):
    m = sc.m
    if view == "probe":
        box("Backing", (0, 0, 4.46), (5.48, 2.22, 1.12), m["charcoal"], 0.075)
        box("Flex circuit", (0, 0, 3.56), (5.52, 2.27, 0.094), m["copper"], 0.028)
        for j in range(16):
            x = (j - 7.5) * 0.338
            box(f"Element {j}", (x, 0, 2.74), (0.304, 2.148, 0.89), m["sage" if j % 2 else "epoxy"], 0.018)
            box("Electrode", (x, 0, 3.214), (0.3, 2.14, 0.058), m["gold"], 0.012)
            box("Return pad", (x, 0, 2.266), (0.3, 2.14, 0.058), m["gold"], 0.012)
        box("Matching layer", (0, 0, 1.815), (5.48, 2.24, 0.23), m["ivory"], 0.027)
        section(
            "Acoustic lens",
            [(-2.79, 1.18), (2.79, 1.18)]
            + [(i * 2.79 / 48, 0.548 + 0.35 * (i / 48) ** 2) for i in range(48, -49, -1)],
            -1.16,
            2.32,
            m["silicon"],
            0.036,
        )
        sc.mark("Backing", (-1.48, -1.11, 4.37), "Backing", "left", 0.149)
        sc.mark("Flex circuit", (1.05, -1.13, 3.56), "Flex circuit", "right", 0.239)
        sc.mark("Piezoelectric array", (-1.182, -1.07, 2.78), "Element 4", "left", 0.472)
        sc.mark("Matching layer", (1.63, -1.09, 1.857), "Matching layer", "right", 0.67)
        sc.mark("Acoustic lens", (-0.99, -1.16, 0.855), "Acoustic lens", "left", 0.85)
        sc.gap("Acoustic lens", "Matching layer", 0.51)
        sc.gap("Matching layer", "Element 4", 0.36)
        sc.gap("Flex circuit", "Backing", 0.28)
        return
    box("Tissue A", (0, 0, 1.98), (6.21, 1.27, 2.62), m["ivory"], 0.036)
    box("Tissue B", (0, 0, 0.325), (6.21, 1.27, 0.69), m["clay"], 0.036)
    box("Gel", (0, 0, 3.365), (3.43, 1.28, 0.15), m["aqua"], 0.04)
    box("Probe", (0, 0, 3.85), (3.38, 1.29, 0.82), m["navy"], 0.074)
    for i in range(8):
        x = (i - 3.5) * 0.396
        box(f"Element {i}", (x, -0.662, 3.706), (0.348, 0.034, 0.286), m["green"], 0.012)
    transmit = view == "send"
    x = -0.42 if transmit else 0.42
    sign = -1 if transmit else 1
    sc.arrow(
        (x, -0.83, 3.218 if transmit else 0.692),
        (x, -0.83, 0.702 if transmit else 3.213),
        "teal" if transmit else "copper",
    )
    for k in range(3):
        lines = []
        for n in range(-17, 18):
            u = n / 17
            z = (2.05 if transmit else 1.80) + sign * (k * 0.156 - 0.148 * u * u)
            lines.append((-x + 0.611 * u, -0.692, z))
        wire("Wave crest", lines, 0.038, m["leaf" if transmit else "plastic"])
    sc.touch("Tissue B", "Tissue A")
    sc.touch("Tissue A", "Gel")
    sc.touch("Gel", "Probe")
