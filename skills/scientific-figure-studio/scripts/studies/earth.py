"""Cross sections through a water-table aquifer and a laminated bridge bearing."""

import math
import random

from .common import balls, blocks, box, post, profile, rod, wire


def section(name, points, front, back, mat, edge=0.012):
    return profile(name, [(x, -z) for x, z in points], front, back, mat, axis="y", bevel=edge)


def aquifer(view, sc):
    m = sc.m
    active = view != "static"
    half = 4.19
    casing = 0.266
    length = half - casing

    def water(x):
        r = (abs(x) - casing) / length
        return 2.91 - (0.94 * (1 - math.sqrt(max(0, r))) ** 2 if active else 0.0)

    box("Aquitard", (0, 0, 0.236), (half * 2, 2.38, 0.472), m["clay"], 0.022)
    rng = random.Random(245)
    saturated = []
    dry = []
    for i, sign in enumerate((-1, 1)):
        xs = [sign * (casing + length * (k / 64) ** 2) for k in range(65)]
        interface = [(x, water(x)) for x in xs]
        tag = " west" if i == 0 else " east"
        section(
            "Aquifer" + tag, [(xs[0], 0.472), (xs[-1], 0.472)] + interface[::-1], -1.19, 1.19, m["water"], 0
        )
        section("Vadose" + tag, interface + [(xs[-1], 3.97), (xs[0], 3.97)], -1.19, 1.19, m["sand"], 0)
        wire("Water table" + tag, [(x, -1.204, z) for x, z in interface], 0.036, m["cyan"])
        mx = (xs[0] + xs[-1]) / 2
        box("Soil" + tag, (mx, 0, 4.0825), (length, 2.38, 0.225), m["soil"], 0.011)
        box("Grass" + tag, (mx, 0, 4.23), (length, 2.38, 0.07), m["leaf"], 0.013)
        sc.touch("Aquitard", "Aquifer" + tag)
        sc.touch("Vadose" + tag, "Soil" + tag)
        sc.touch("Soil" + tag, "Grass" + tag)
        for _ in range(135):
            x = sign * rng.uniform(0.395, 4.08)
            z = rng.uniform(0.579, 3.884)
            if abs(z - water(x)) < 0.127:
                continue
            size = rng.uniform(0.022, 0.070)
            (dry if z > water(x) else saturated).append((x, -1.189, z, (size, 0.007, size * 0.527)))
    balls("Unsaturated grains", dry, m["bronze"], 9, 5)
    balls("Saturated grains", saturated, m["aqua"], 9, 5)
    for x in (-0.227, 0.227):
        box("Casing", (x, 0, 3.289), (0.078, 2.38, 2.80), m["steel"], 0.012)
        blocks(
            "Well screen",
            [((x, 0, 0.533 + 0.13 * i), (0.078, 2.38, 0.112)) for i in range(11)],
            m["alloy"],
            0.007,
        )
    height = water(casing)
    box("Water in well", (0, 0, (height + 0.472) / 2), (0.376, 2.38, height - 0.472), m["aqua"], 0.008)
    box("Casing interior", (0, 0.72, (4.68 + height) / 2), (0.376, 0.54, 4.68 - height), m["silica"], 0.007)
    box("Wellhead", (0, 0, 4.776), (0.782, 1.98, 0.174), m["navy"], 0.035)
    post("Pipe", 0, 0, 4.863, 5.365, 0.152, m["alloy"], 0.02)
    rod("Discharge line", (0, 0, 5.365), (1.836, 0, 5.365), 0.167, m["anodized"], 0.027)
    post("Outlet", 1.69, 0, 4.977, 5.365, 0.146, m["anodized"])
    if view == "well":
        sc.mark("Water table", (-1.56, -1.206, water(-1.56)), "Water table west", "left", 0.476)
        sc.mark(
            "Unsaturated zone", (-2.36, -1.19, 3.56), ["Vadose west", "Unsaturated grains"], "left", 0.197
        )
        sc.mark("Saturated zone", (-2.68, -1.19, 1.61), ["Aquifer west", "Saturated grains"], "left", 0.731)
        sc.mark("Well casing", (0.23, -1.19, 3.88), "Casing.001", "right", 0.138)
        sc.mark("Well screen", (0.23, -1.19, 1.313), "Well screen.001", "right", 0.627)
        sc.mark("Aquitard", (2.36, -1.19, 0.24), "Aquitard", "right", 0.87)
    if view == "pumping":
        sc.arrow((0, -1.32, 1.238), (0, -1.32, 4.35), "ink")
        sc.arrow((0.35, -0.12, 5.76), (1.86, -0.12, 5.76), "teal")
        for sign in (-1, 1):
            sc.arrow((2.52 * sign, -1.22, 1.73), (0.38 * sign, -1.22, 1.238), "white")
    sc.verify("The full screen stays below the water table", 1.889 < height < 3.97)
    sc.verify("Pumping view has drawdown toward well", not active or water(4) > height)


def bearing(view, sc):
    m = sc.m
    shear = 1.23 if view == "shear" else 0.0
    for i in (0, 1):
        z = 0.224 if not i else 4.038
        x = shear * i
        box("Top plate" if i else "Base plate", (x, 0, z), (5.562, 4.14, 0.448), m["alloy"], 0.064)
        for u in (-2.46, 2.46):
            for v in (-1.64, 1.64):
                post("Washer", u + x, v, z + 0.224, z + 0.263, 0.157, m["steel"], 0.007)
                rod("Fastener", (u + x, v, z + 0.263), (u + x, v, z + 0.401), 0.127, m["graphite"], 0.01, 6)
    pos = 0.448
    rubber = 0.441
    steel = 0.144
    n = 6
    for i in range(n):
        x0 = i * shear / n
        x1 = (i + 1) * shear / n
        z1 = pos + rubber
        pts = [(x0 - 1.98, pos), (x0 + 1.98, pos), (x1 + 1.98, z1), (x1 - 1.98, z1)]
        section(f"Rubber {i}", pts, -1.67, 1.67, m["graphite"], 0.014)
        if i:
            sc.touch(f"Shim {i - 1}", f"Rubber {i}")
        else:
            sc.touch("Base plate", "Rubber 0")
        pos = z1
        if i < n - 1:
            box(f"Shim {i}", (x1, 0, pos + steel / 2), (3.96, 3.34, steel), m["gold"], 0.019)
            sc.touch(f"Rubber {i}", f"Shim {i}")
            pos += steel
    sc.touch("Rubber 5", "Top plate")
    sc.verify("Bearing elevation equals stack height", abs(pos - 3.814) < 0.0001)
    sc.verify("Lower fasteners stay outside the rubber block", 2.46 - 0.157 > 1.98 + shear / n)
    if view == "section":
        sc.mark("Upper plate", (0.99, -0.78, 4.262), "Top plate", "right", 0.11)
        sc.mark("Fastener", (-2.46, -1.64, 4.416), "Fastener.004", "left", 0.115)
        sc.mark("Elastomer", (-1.41, -1.667, 2.42), "Rubber 3", "left", 0.43)
        sc.mark("Steel shim", (0.86, -1.67, 2.13), "Shim 2", "right", 0.568)
        sc.mark("Lower plate", (-1.25, -2.07, 0.26), "Base plate", "left", 0.855)
    elif shear:
        sc.arrow((-0.67, 0, 5.02), (shear + 1.07, 0, 5.02), "copper")
