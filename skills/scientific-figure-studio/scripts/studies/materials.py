"""Idealized solids, surface chemistry, composites and transistor cross sections."""

import math

from .common import ball, balls, box, profile, rod


def lattice(view, sc):
    m = sc.m
    a = 1.61
    r = 0.288
    corners = [(x, y, z) for x in (-a, a) for y in (-a, a) for z in (-a, a)]
    balls("Corner sites", [(*p, r) for p in corners], m["anodized"], 36, 20)
    for i, p in enumerate(corners):
        for q in corners[i + 1 :]:
            if abs(math.dist(p, q) - 2 * a) > 0.0001:
                continue
            start = [x + (y - x) * r / (2 * a) for x, y in zip(p, q)]
            end = [y + (x - y) * r / (2 * a) for x, y in zip(p, q)]
            rod("Boundary", start, end, 0.035, m["alloy"], 0.002, 24)
    if view == "bcc":
        ball("Body site", (0, 0, 0), r, m["amber"])
        sc.verify("Conventional BCC cell contains two lattice points", len(corners) / 8 + 1 == 2)
    else:
        faces = [tuple(k if i == j else 0.0 for i in range(3)) for k in (-a, a) for j in range(3)]
        balls("Face sites", [(*p, r) for p in faces], m["amber"], 36, 20)
        sc.verify(
            "Conventional FCC cell contains four lattice points", len(corners) / 8 + len(faces) / 2 == 4
        )
    if view == "sites":
        sc.mark("Corner site", (-a, -a, a), "Corner sites", "left", 0.12)
        sc.mark("Cell edge", (-a, -a, -0.57), ["Boundary", "Boundary.001", "Boundary.002"], "left", 0.69)
        sc.mark("Face center", (a, 0, 0), "Face sites", "right", 0.32)
    sc.verify("Lattice markers do not overlap", 2 * r < a * math.sqrt(2))


def strand(angle, offset):
    theta = math.radians(angle)
    cx, cy = math.cos(theta), math.sin(theta)
    x, y = -offset * cy, offset * cx
    lower, upper = -100.0, 100.0
    for p, v, h in ((x, cx, 2.68), (y, cy, 1.605)):
        if abs(v) < 1e-9:
            if abs(p) > h:
                return None
            continue
        t, u = sorted([(-h - p) / v, (h - p) / v])
        lower = max(lower, t)
        upper = min(upper, u)
    if upper - lower < 0.13:
        return None
    return (x + lower * cx, y + lower * cy), (x + upper * cx, y + upper * cy)


def laminate(view, sc):
    m = sc.m
    angles = {"expanded": [0, 45, -45, 90], "cross": [0, 90, 90, 0], "angle": [45, -45, -45, 45]}[view]
    pitch = 1.28 if view == "expanded" else 1.15
    for i, a in enumerate(angles):
        z = i * pitch
        name = f"Ply {i}"
        face = "anodized" if a in (0, 90) else "alloy"
        box(name, (0, 0, z + 0.081), (5.65, 3.48, 0.162), m[face], 0.026)
        coords = []
        for n in range(-16, 17):
            line = strand(a, n * 0.20)
            if line is None:
                continue
            p, q = line
            coords.extend((p, q))
            rod(
                "Fiber",
                (*p, z + 0.233),
                (*q, z + 0.233),
                0.071,
                m["carbon" if n % 2 else "graphite"],
                0.008,
                20,
            )
        sc.verify(
            f"Ply {i} fibers stay within the layer",
            all(abs(x) + 0.071 < 2.825 and abs(y) + 0.071 < 1.74 for x, y in coords),
        )
        if i:
            sc.gap(f"Ply {i - 1}", name, pitch - 0.17)
        if view == "expanded":
            label = ["0° ply", "+45° ply", "−45° ply", "90° ply"][i]
            side = "left" if i % 2 == 0 else "right"
            x = -1.13 if side == "left" else 1.30
            sc.mark(label, (x, -1.74, z + 0.08), name, side, [0.90, 0.652, 0.392, 0.105][i])
    sc.verify("All plies use the same reference axes", angles[0] in (0, 45))


def catalysis(view, sc):
    m = sc.m
    a = 0.793
    row = a * math.sqrt(3) / 2
    # The second close-packed plane is offset into threefold hollows.
    for level in (0, 1):
        sites = []
        for i in range(-4, 5):
            for j in range(-3, 4):
                x = (i + (j % 2) * 0.5) * a + level * a * 0.5
                if abs(x) > 3.32:
                    continue
                sites.append((x, j * row + level * row / 3, -level * math.sqrt(2.0 / 3) * a, 0.386))
        balls(
            "Pt top" if not level else "Pt sublayer", sites, m["steel" if level == 0 else "alloy"], 22, 14
        )
    if view == "release":
        position = (0, 0, 2.44)
        ball("Carbon", position, 0.352, m["black"])
        for side in [-1, 1]:
            endpoint = (1.04 * side, 0, 2.44 + 0.296 * side)
            rod("Bond", position, endpoint, 0.103, m["graphite"], 0.045)
            ball("Oxygen", endpoint, 0.335, m["red"])
        sc.gap("Pt top", "Carbon", 1.68)
        sc.verify(
            "Oxygen atoms on opposite sides of carbon",
            abs((2.44 + 0.296) + (2.44 - 0.296) - 2 * position[2]) < 1e-7,
        )
    else:
        carbon_x = 0.0 if view == "adjacent" else -2 * a
        oxygen_x = 0.5 * a if view == "adjacent" else 1.5 * a
        # Colored spheres are site markers, not covalent or van der Waals radii.
        oz = math.sqrt((0.386 + 0.328) ** 2 - (a / math.sqrt(3)) ** 2)
        ball("Carbon", (carbon_x, 0, 1.066), 0.338, m["black"])
        ball("Oxygen bound to carbon", (carbon_x, 0, 2.046), 0.323, m["red"])
        rod("CO bond", (carbon_x, 0, 1.385), (carbon_x, 0, 1.742), 0.113, m["navy"])
        rod("Adsorption axis", (carbon_x, 0, 0.375), (carbon_x, 0, 0.747), 0.072, m["alloy"])
        ball("O adatom", (oxygen_x, row / 3, oz), 0.328, m["red"])
        sc.gap("Carbon", "Oxygen bound to carbon", 0.29)
        sc.verify(
            "The adatom does not intersect carbon",
            math.dist((carbon_x, 0, 1.066), (oxygen_x, row / 3, oz)) > 0.338 + 0.328,
        )
        if view == "surface":
            sc.mark("Adsorbed CO", (carbon_x, 0, 1.023), "Carbon", "left", 0.165)
            sc.mark("O adatom", (oxygen_x, row / 3, oz), "O adatom", "right", 0.32)
            sc.mark("Pt(111)", (-a, -2 * row, 0.10), "Pt top", "left", 0.77)
            sc.mark("Second layer", (2.80, -2.75 * row, -0.615), "Pt sublayer", "right", 0.904)
    sc.verify("No overlap between nearest Pt site markers", 2 * 0.386 < a)


def mosfet(view, sc):
    m = sc.m
    edge = 1.36
    pts = [
        (-3.54, 0),
        (3.54, 0),
        (3.54, 1.67),
        (3.01, 1.67),
        (3.01, 0.983),
        (edge, 0.983),
        (edge, 1.574),
        (-edge, 1.574),
        (-edge, 0.983),
        (-3.01, 0.983),
        (-3.01, 1.67),
        (-3.54, 1.67),
    ]
    profile("Body", [(x, -z) for x, z in pts], -1.66, 1.66, m["silicon"], axis="y", bevel=0.014)
    for i, x in enumerate((-2.185, 2.185)):
        doped = "Source region" if i == 0 else "Drain region"
        box(doped, (x, 0, 1.3265), (1.65, 3.32, 0.687), m["green"], 0.012)
        box("Contact " + str(i), (x, 0, 1.956), (1.05, 2.97, 0.572), m["steel"], 0.045)
        sc.touch(doped, "Contact " + str(i))
    box(
        "Channel region",
        (0, 0, 1.622),
        (edge * 2, 3.32, 0.096),
        m["yellow" if view == "on" else "silicon"],
        0.002,
    )
    box("Gate oxide", (0, 0, 1.77), (2.972, 3.32, 0.20), m["ivory"], 0.012)
    box("Gate", (0, 0, 2.188), (2.89, 3.24, 0.636), m["copper"], 0.036)
    if view == "structure":
        sc.mark("Gate", (0.10, -0.85, 2.506), "Gate", "right", 0.072)
        sc.mark("Source contact", (-2.14, -0.82, 2.242), "Contact 0", "left", 0.154)
        sc.mark("Drain contact", (2.26, -0.55, 2.242), "Contact 1", "right", 0.336)
        sc.mark("Gate oxide", (-0.658, -1.66, 1.77), "Gate oxide", "left", 0.409)
        sc.mark("n+ source", (-2.27, -1.66, 1.30), "Source region", "left", 0.68)
        sc.mark("n+ drain", (2.18, -1.66, 1.30), "Drain region", "right", 0.694)
        sc.mark("p-type body", (0.22, -1.66, 0.47), "Body", "right", 0.909)
    elif view == "on":
        balls("Electrons", [((j - 5) * 0.236, -1.69, 1.62, 0.048) for j in range(11)], m["navy"], 14, 8)
    sc.touch("Gate oxide", "Gate")
    sc.touch("Channel region", "Gate oxide")
    sc.touch("Source region", "Channel region", "x")
    sc.gap("Contact 0", "Gate oxide", 0.15, "x")
