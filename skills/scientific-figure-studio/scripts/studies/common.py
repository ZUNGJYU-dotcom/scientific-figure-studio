"""Shared Blender helpers for non-quantitative classroom illustrations."""

import math

import bpy
from spring_scene import box as box, finish, paint, post as post, rod as rod, wire as wire
from student_models import paints

TAU = math.tau


def materials():
    m = paints()
    for name, color, r, metal in [
        ("ceramic", "F4F2E9", 0.42, 0.05),
        ("clay", "AA6742", 0.51, 0.08),
        ("sand", "E9BC76", 0.45, 0.03),
        ("soil", "794632", 0.53, 0.01),
        ("cyan", "27B9CA", 0.24, 0.16),
        ("water", "3388C4", 0.26, 0.14),
        ("aqua", "8BD3DE", 0.28, 0.10),
        ("leaf", "008D78", 0.33, 0.12),
        ("amber", "F29132", 0.31, 0.24),
        ("red", "D34535", 0.25, 0.17),
        ("charcoal", "26344C", 0.33, 0.26),
        ("slate", "546887", 0.38, 0.19),
        ("sage", "97C8BB", 0.40, 0.11),
        ("pale", "D4ECE8", 0.42, 0.08),
        ("violet", "725891", 0.32, 0.18),
        ("silica", "9EBCCE", 0.29, 0.3),
        ("zinc", "D5DDE2", 0.23, 0.77),
        ("ivory", "F8E3BC", 0.44, 0.12),
        ("epoxy", "31BFAF", 0.32, 0.16),
        ("carbon", "233B49", 0.42, 0.11),
        ("silicon", "455485", 0.24, 0.44),
        ("plastic", "EF6D32", 0.34, 0.12),
        ("yellow", "FEBD33", 0.28, 0.17),
        ("navy", "142E49", 0.23, 0.42),
        ("anode", "565969", 0.56, 0.08),
        ("oxide", "33A292", 0.39, 0.18),
        ("bark", "463B38", 0.5, 0.04),
    ]:
        m[name] = paint(name, color, r, metal)
    for key in ("water", "aqua", "amber", "red"):
        shader = m[key].node_tree.nodes.get("Principled BSDF")
        shader.inputs["Coat Weight"].default_value = 0.36
        shader.inputs["Coat Roughness"].default_value = 0.14
    return m


def mesh(name, verts, faces, material, bevel=0.0, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    finish(obj, name, material, bevel)
    if not smooth and not bevel:
        for face in data.polygons:
            face.use_smooth = False
    return obj


def profile(name, pts, lo, hi, m, axis="z", bevel=0.018):
    """Extrude a simple planar polygon. Normalize its winding in the chosen frame."""
    if not hi > lo:
        raise ValueError(name + " needs positive thickness")
    n = len(pts)
    area = sum(a * d - b * c for (a, b), (c, d) in zip(pts, pts[1:] + pts[:1]))
    pts = pts if area > 0 else pts[::-1]

    def map_point(x, y, z):
        return {"z": (x, y, z), "y": (x, z, -y), "x": (z, x, y)}[axis]

    vertices = [map_point(x, y, k) for k in (lo, hi) for x, y in pts]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    return mesh(name, vertices, faces, m, bevel)


def balls(name, centers, m, segments=16, rings=10):
    """Batch ellipsoid geometry. Radii are illustrative, never particle-size data."""
    verts = []
    faces = []
    for x, y, z, size in centers:
        rx, ry, rz = (size,) * 3 if isinstance(size, (float, int)) else size
        first = len(verts)
        verts.append((x, y, z + rz))
        for j in range(1, rings):
            a = math.pi * j / rings
            for i in range(segments):
                b = TAU * i / segments
                verts.append(
                    (
                        x + rx * math.sin(a) * math.cos(b),
                        y + ry * math.sin(a) * math.sin(b),
                        z + rz * math.cos(a),
                    )
                )
        last = len(verts)
        verts.append((x, y, z - rz))
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((first, first + 1 + i, first + 1 + j))
            faces.append((last, last - segments + j, last - segments + i))
            for k in range(rings - 2):
                a = first + 1 + k * segments
                faces.append((a + i, a + i + segments, a + j + segments, a + j))
    return mesh(name, verts, faces, m, smooth=True)


def ball(name, xyz, r, m):
    return balls(name, [(*xyz, r)], m, 48, 26)


def blocks(name, parts, m, bevel=0.007):
    verts = []
    faces = []
    for (x, y, z), (a, b, c) in parts:
        base = len(verts)
        for k in [-1, 1]:
            for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                verts.append((x + i * a / 2, y + j * b / 2, z + k * c / 2))
        for face in [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
            faces.append(tuple(base + i for i in face))
    return mesh(name, verts, faces, m, bevel)


def ring(name, x, y, z, width, inside, outside, m, bevel=0.01, axis="z", limits=(0.0, TAU)):
    n = 64
    a, b = limits
    whole = abs(b - a - TAU) < 1e-6
    verts = []
    faces = []
    for i in range(n if whole else n + 1):
        t = a + (b - a) * i / n
        for rad, off in [
            (outside, -width / 2),
            (outside, width / 2),
            (inside, width / 2),
            (inside, -width / 2),
        ]:
            u, v = rad * math.cos(t), rad * math.sin(t)
            delta = {"x": (off, u, v), "y": (v, off, u), "z": (u, v, off)}[axis]
            verts.append(tuple(pos + d for pos, d in zip((x, y, z), delta)))
    for i in range(n):
        j = (i + 1) % n if whole else i + 1
        for k in range(4):
            following = (k + 1) % 4
            faces.append((4 * i + k, 4 * j + k, 4 * j + following, 4 * i + following))
    if not whole:
        faces.extend([(0, 1, 2, 3), (n * 4 + 3, n * 4 + 2, n * 4 + 1, n * 4)])
    return mesh(name, verts, faces, m, bevel, True)


class Scene:
    def __init__(self):
        self.m = materials()
        self.points = []
        self.checks = []
        self.arrows = []
        self.notes = []

    def mark(self, text, point, part, side="auto", level=None):
        parts = [part] if isinstance(part, str) else list(part)
        self.points.append((text, point, parts, side, level))

    def touch(self, a, b, axis="z"):
        self.checks.append(dict(a=a, b=b, axis=axis, rule="touch"))

    def gap(self, a, b, minimum, axis="z"):
        self.checks.append(dict(a=a, b=b, axis=axis, rule="gap", min=minimum))

    def arrow(self, start, end, color="ink", head=True):
        self.arrows.append((start, end, color, head))

    def verify(self, note, valid):
        if not valid:
            raise ValueError(note)
        self.notes.append(note)
