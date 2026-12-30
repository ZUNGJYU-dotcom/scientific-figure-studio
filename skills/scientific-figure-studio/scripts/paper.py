#!/usr/bin/env python3
"""Make a single paper-ready schematic from an agent's plan or a list of steps.

Core drawing stays local. A delivery copy checks its release before drawing.
Python 3.10+. Pillow is optional for JPEG and alpha checks.
"""

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    from start import forward_if_delivery

    forward_if_delivery(__file__)

import argparse
import copy
import importlib.util
import io
import math
from pathlib import Path
import re
from xml.etree import ElementTree as ET
import zipfile

from collisions import audit, crosses, enters, distance_to_segment
from evidence import Invalid, clean, fields, fingerprint, local, read_json, records, source_for
from drawing import project, visible_text, width_estimate
from paper_shapes import Page, UNIT, wrap
from png_source import picture_png
import radial
from studio import VERSION, checked_output, serial

PRESETS = {"thesis": (150, 9), "single": (85, 8), "double": (178, 9), "defense": (305, 16)}
COLORS = {
    "teal": ("103B46", "007669", "D8F2EC", "536973"),
    "blue": ("172F51", "375BAA", "E9F0FD", "51627A"),
    "copper": ("382C27", "A64722", "FDEDE0", "6D6059"),
    "mono": ("17191B", "383E43", "EEF0F1", "404648"),
}
ART = Path(__file__).resolve().parents[1] / "assets/teaching"
EX = {
    "device": "Cantilever loading fixture",
    "pair": "Capacitive sensor under compression",
    "route": "Sensor assembly sequence",
    "plate": "Components of a capacitive sensor",
}
DEMO_CREDIT = dict(
    kind="illustration",
    credit="Scientific Figure Studio, original Blender illustration",
    locator="student_models.py. Classroom example with simplified geometry",
    rights="MIT. No measured response is implied.",
)


def num(n, a, b, field):
    if type(n) not in (float, int) or not math.isfinite(n) or not a <= n <= b:
        raise Invalid(f"{field} must be between {a} and {b}")
    return float(n)


def demos():
    lib = read_json(ART / "library.json")
    out = {}
    for kind, title in EX.items():
        d = dict(kind=kind, title=title, preset="thesis", sources={"model": DEMO_CREDIT.copy()})
        if kind == "device":
            d["caption"] = "Cantilever loading fixture and location of the strain gauge."
            d["caption_zh"] = "悬臂梁加载装置及应变片位置示意图。"
            d["panels"] = [dict(image="@beam", title=title, source="model")]
            d["labels"] = [
                dict(
                    text=v["name"],
                    at=v["at"],
                    side="left" if i < 3 else "right",
                    level=[0.233, 0.485, 0.78, 0.232, 0.357, 0.565, 0.786][i],
                )
                for i, v in enumerate(lib["beam"]["marks"])
            ]
        elif kind == "pair":
            d["caption"] = (
                "Capacitive sensor in the reference state (a) and under compression (b). Deformation is illustrative."
            )
            d["caption_zh"] = "电容式传感器的初始状态（a）与受压状态（b）。形变为示意。"
            d["panels"] = [
                dict(title=t, image="@" + key, source="model")
                for t, key in [("Reference state", "capacitor"), ("Under compression", "compressed")]
            ]
        else:
            d["caption"] = "Assembly sequence of a compliant capacitive sensor."
            d["caption_zh"] = "柔性电容传感器装配过程示意图。"
            d["panels"] = [
                dict(title=t, image="@" + key, source="model")
                for t, key in [
                    ("Bottom film", "electrode"),
                    ("Spacer array", "pillars"),
                    ("Top film", "sandwich"),
                    ("Electrical leads", "sensor"),
                ]
            ]
            if kind == "route":
                for row, detail in zip(
                    d["panels"], ["Place electrode", "Align pillars", "Close stack", "Connect wires"]
                ):
                    row["detail"] = detail
        out[kind] = d
    out.update(radial.examples())
    return out


def read_art(spec, directory):
    value = clean(spec["image"], "picture path", 480)
    alt = clean(spec.get("alt", spec["title"]), "alt text", 500)
    if value.startswith("@"):
        key = value[1:]
        if key in radial.OPTICS:
            path = radial.ART / (key + ".png")
        elif key in read_json(ART / "library.json"):
            path = ART / (key + ".png")
        else:
            raise Invalid("Unknown teaching asset " + value)
    else:
        path = local(directory, value)
    if path.suffix.lower() in (".jpg", ".jpeg"):
        try:
            from PIL import Image, ImageOps
        except ImportError as exc:
            raise Invalid("For JPEG input install Pillow, or supply a static PNG.") from exc
        if path.stat().st_size > 24 * 1024**2:
            raise Invalid("JPEG larger than 24 MiB")
        with Image.open(path, formats=["JPEG"]) as inp:
            if inp.width * inp.height > 32000000:
                raise Invalid("Reduce JPEG dimensions to 32 megapixels or less")
            pic = ImageOps.exif_transpose(inp).convert("RGB")
            pic.info.clear()
            buf = io.BytesIO()
            pic.save(buf, format="PNG")
            data = buf.getvalue()
            w, h = pic.size
        if len(data) > 24 * 1024**2:
            raise Invalid("Converted photo exceeds 24 MiB. Use a smaller original.")
    else:
        data, (w, h) = picture_png(path)
    return data, w, h, alt


def two_or_more(count, kind, numbers):
    if count not in range(numbers[0], numbers[1] + 1):
        raise Invalid(f"{kind} needs {numbers[0]} to {numbers[1]} panels, received {count}")


def panels(page, rows, images, f, columns, pad, gap, iw, ih):
    for i, (row, art) in enumerate(zip(rows, images)):
        x = pad + (i % columns) * (iw + gap)
        y = pad + (i // columns) * (ih + f * 3.52 + gap)
        letter = chr(97 + i)
        page.label(f"Panel letter {i + 1}", letter, x, y + f * 0.85, f * 1.7, f * 1.22, True, align="l")
        page.label(
            "Panel heading",
            row["title"],
            x + f * 2.04,
            y + f * 1.04,
            iw - 2.15 * f,
            f * 1.05,
            True,
            page.accent,
            "l",
        )
        page.image(art, (x, y + f * 3.24, iw, ih), "Panel " + letter)


def build_panels(W, f, pad, weight, palette, d, rows, images):
    n = len(rows)
    cols = 2 if d["kind"] == "pair" else d.get("columns", 2)
    if type(cols) is not int or not 1 <= cols <= min(n, 3):
        raise Invalid("Use one to three columns")
    if W / UNIT < 112 and "columns" not in d:
        cols = 1
    if d["kind"] == "pair" and d.get("columns") in (1, 2):
        cols = d["columns"]
    gap = f * 1.3
    aspect = max(a[2] / a[1] for a in images)
    inset = d.get("detail_box")
    if inset is not None:
        if cols != n or not isinstance(inset, list) or len(inset) != 4:
            raise Invalid("Use one row of two or three panels and a single normalized detail_box.")
        u, v = project(inset[:2], (0, 0, 1, 1))
        a, b = project(inset[2:], (0, 0, 1, 1))
        if min(a - u, b - v) < 0.025 or max(a - u, b - v) > 0.95:
            raise Invalid("Choose a visible rectangular detail within the original image.")
        if any(abs(pic[1] * images[0][2] / (pic[2] * images[0][1]) - 1) > 0.001 for pic in images[1:]):
            raise Invalid("Use registered source images of the same aspect ratio for detail views.")
    if cols == 1 and aspect < 0.40 and W / UNIT >= 115:
        # Long, thin structures read better on two aligned rows. Keep their
        # scale identical and move the headings to a left-hand margin.
        label_width = max(width_estimate(row["title"], True) for row in rows) * f * 1.05 + 0.61 * f
        rail = label_width + 2.07 * f
        iw = W - 2 * pad - rail - gap
        if iw >= 0.58 * W:
            ih = max(iw * aspect, 3.3 * f)
            page = Page(d["title"], W, 2 * pad + n * ih + (n - 1) * gap, palette, weight)
            for i, (row, art) in enumerate(zip(rows, images)):
                y = pad + i * (ih + gap)
                letter = chr(97 + i)
                page.label(
                    f"Panel letter {i + 1}", letter, pad, y + ih * 0.5, f * 1.64, f * 1.22, True, align="l"
                )
                page.label(
                    "Panel heading",
                    row["title"],
                    pad + 2.07 * f,
                    y + ih * 0.5,
                    label_width,
                    f * 1.05,
                    True,
                    page.accent,
                    "l",
                )
                page.image(art, (pad + rail + gap, y, iw, ih), "Panel " + letter)
            return page
    iw = (W - 2 * pad - (cols - 1) * gap) / cols
    ih = iw * min(1.12 if cols > 1 else 0.9, max(0.45 if cols > 1 else 0.16, aspect))
    count = math.ceil(n / cols)
    H = pad * 2 + count * (ih + 3.52 * f) + (count - 1) * gap
    extra = (0.148 * W + gap * 0.63) if inset is not None else 0.0
    page = Page(d["title"], W, H + extra, palette, weight)
    panels(page, rows, images, f, cols, pad, gap, iw, ih)
    if inset is not None:
        for j, art in enumerate(images):
            with page.group(f"Magnified view {j + 1}"):
                frame = (pad + j * (iw + gap), H - pad + gap * 0.63, iw, 0.148 * W)
                x, y, w, h = page.image(art, frame, "Detail " + chr(97 + j), detail=inset)
                if w <= (a - u) * page.frames[j][2]:
                    raise Invalid("The supplied detail window does not enlarge the subject. Tighten it.")
                page.path(
                    f"Detail frame {j + 1}",
                    [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)],
                    page.gray,
                    0.39,
                )
    return page


def build_route(W, f, pad, weight, palette, d, rows, images):
    n = len(rows)
    direction = d.get("flow", "auto")
    if direction not in ("auto", "row", "column", "snake"):
        raise Invalid("flow must be auto, row, column or snake")
    available = W - 2 * pad
    cols = {"column": 1, "row": n, "snake": math.ceil(n / 2)}.get(direction, n)
    if direction == "auto":
        # Use the widest readable arrangement without dropping steps or reducing type.
        choices = [n, math.ceil(n / 2), 1]
        if n > 4 or (n == 4 and W / UNIT < 140):
            choices = choices[1:]
        if n >= 3 and W / UNIT < 112:
            choices = [1]
        cols = 1
        for option in choices:
            if option == 1:
                break
            width = available / option - 1.2 * f
            if width < 2.6 * f:
                continue
            try:
                for item in rows:
                    wrap(item["title"], f, width, True)
                    if item.get("detail"):
                        wrap(item["detail"], round(f * 1.9) / 2, width)
            except Invalid:
                continue
            cols = option
            break
    if cols == 1:
        imw = min(available * 0.34, f * 11) if images else 0
        plain = not images and not any(row.get("detail") for row in rows)
        line = max(imw * 0.68, f * (4.8 if plain else 6.2))
        page = Page(d["title"], W, 2 * pad + n * line, palette, weight)
        page.flow = "column"
        # Center the entire column, keeping the stage names flush left.
        used = max(
            [0.0]
            + [width_estimate(item["title"], True) * f for item in rows]
            + [width_estimate(item.get("detail", "")) * round(f * 1.88) / 2 for item in rows]
        )
        shift = max(0, (available - 3.2 * f - imw - used - f * 0.42) / 2)
        x = pad + f * 1.1 + shift
        tx = x + f * 2.1 + imw
        for j, row in enumerate(rows):
            y = pad + line * (j + 0.5)
            r = f * 1.02
            if j < n - 1:
                page.arrow((x, y + r + f * 0.56), (x, y + line - r - f * 0.56), f)
            page.dot(f"Step {j + 1}", x, y, r, page.light, page.accent, weight)
            page.label(f"Number {j + 1}", str(j + 1), x - r * 0.45, y, 0.9 * r, f, True)
            if images:
                page.image(images[j], (x + f * 1.48, y - line * 0.46, imw, line * 0.92), f"Stage {j + 1}")
            detail = row.get("detail")
            page.label(
                f"Stage name {j + 1}",
                row["title"],
                tx,
                y - (f * 1.39 if detail else 0),
                W - pad - tx,
                f,
                True,
                align="l",
            )
            if detail:
                page.label(
                    f"Stage detail {j + 1}",
                    detail,
                    tx,
                    y + f * 1.38,
                    W - pad - tx,
                    f * 0.94,
                    False,
                    page.gray,
                    "l",
                )
        return page
    stride = available / cols
    width = stride - 1.2 * f
    if width < 2.6 * f:
        raise Invalid("Use a column or a folded route instead of this many steps per row.")
    rows_n = math.ceil(n / cols)
    art_h = stride * 0.65 if images else 0
    step = f * (9.9 if any(p.get("detail") for p in rows) else 6.5) + art_h
    page = Page(d["title"], W, 2 * pad + rows_n * step, palette, weight)
    page.flow = "row" if cols == n else "snake"
    for j, row in enumerate(rows):
        level = j // cols
        sign = -1 if level % 2 else 1
        column = j % cols if sign == 1 else cols - j % cols - 1
        x = pad + stride * (column + 0.5)
        y = pad + level * step
        if images:
            page.image(images[j], (x - 0.47 * stride, y, stride * 0.94, art_h), f"Stage {j + 1}")
        y += f * 1.46 + art_h
        r = f * 1.02
        if j != n - 1:
            dx = r + f * 0.56
            if (j + 1) % cols:
                page.arrow((x + sign * dx, y), (x + sign * (stride - dx), y), f)
            else:
                turn = x + sign * (stride * 0.5 + pad * 0.47)
                point = (x + sign * (dx + f), y + step)
                page.path(
                    "Stage turn",
                    [(x + sign * dx, y), (turn, y), (turn, y + step), point],
                    page.accent,
                    weight * 1.25,
                )
                page.arrow(point, (x + sign * (r + f * 0.36), y + step), f)
        page.dot(f"Step {j + 1}", x, y, r, page.light, page.accent, weight)
        page.label(f"Number {j + 1}", str(j + 1), x - r * 0.45, y, 0.9 * r, f, True)
        top = y + r + f * 0.64
        for key, sz, bold, color in [
            ("title", f, True, page.ink),
            ("detail", round(f * 1.9) / 2, False, page.gray),
        ]:
            if not row.get(key):
                continue
            lines = wrap(row[key], sz, width, bold)
            top += (
                page.label(
                    f"Stage {key} {j + 1}",
                    row[key],
                    x - width / 2,
                    top + sz * 0.625 * len(lines),
                    width,
                    sz,
                    bold,
                    color,
                )
                + 0.47 * f
            )
    return page


def allocate_rails(d, W, f, pad, weight, image, labels):
    """Place both text rails in physical points, preserving source-image positions."""
    gap = max(7.0, f / 3 + weight / 2 + 3.8)
    rails = []
    for side in ["left", "right"]:
        marks = [(i, v) for i, v in enumerate(labels) if v["side"] == side]
        marks.sort(key=lambda iv: iv[1].get("level", iv[1]["at"][1]))
        wide = max([0] + [width_estimate(m["text"]) * f + 2.0 for _, m in marks])
        width = min(W * 0.225, max(W * 0.115, wide)) if marks else 0
        heights = [len(wrap(m["text"], f, width)) * f * 1.25 for _, m in marks]
        span = width + gap + 1.3 * f if marks else 0
        rails.append((side, marks, width, heights, span))
    iw = W - 2 * pad - rails[0][-1] - rails[1][-1]
    if iw < W * 0.29:
        raise Invalid("The two label rails need a wider figure.")
    H = max(
        0.52 * W,
        min(iw * image[2] / image[1] + 2 * pad, W * 1.15),
        *(sum(ht) + len(ht) * f * 0.82 + 2 * pad for _, _, _, ht, _ in rails),
    )
    if d.get("preset") == "defense":
        H = max(H, W * 9 / 16)
    available = H - 2 * pad
    scale = min(iw / image[1], available / image[2])
    w, h = image[1] * scale, image[2] * scale
    frame = (pad + rails[0][-1] + (iw - w) / 2, pad + (available - h) / 2, w, h)
    paths = []
    for side, items, width, heights, _ in rails:
        left = side == "left"
        x = pad if left else W - pad - width
        baseline = pad
        rows = []
        for j, (index, mark) in enumerate(items):
            tx, ty = project(mark["at"], frame)
            y = mark["level"] * H if "level" in mark else 0.56 * ty + 0.44 * H * (j + 1) / (len(items) + 1)
            y = max(y, baseline + 0.5 * heights[j])
            baseline = y + heights[j] / 2 + 0.82 * f
            rows.append((index, mark, tx, ty, y, heights[j]))
        cap = H - pad
        for index, mark, tx, ty, y, ht in reversed(rows):
            y = min(y, cap - ht / 2)
            cap = y - ht / 2 - 0.82 * f
            edge = x + width + gap if left else x - gap
            pts = [(tx, ty), (edge + (f if left else -f), y), (edge, y)]
            paths.append((index, mark, x, y, width, pts))
    return H, frame, sorted(paths)


def penalty(paths, d, frame):
    score = 0
    radius = 2.8
    for _, _, _, _, _, pts in paths:
        a, b, c = pts
        score += math.dist(a, b) + 0.36 * abs(a[1] - b[1])
        for region in d["panels"][0].get("keep_clear", []):
            left, t, r, bt = region["box"]
            polygon = [project([x, y], frame) for x, y in [(left, t), (r, t), (r, bt), (left, bt)]]
            if enters((a, b), polygon, radius):
                score += 1.0e5
    for j, (_, _, _, _, _, p) in enumerate(paths):
        for _, _, _, _, _, r in paths[:j]:
            if crosses(p[:2], r[:2]):
                score += 1.0e5
            if min(distance_to_segment(p[0], r[:2]), distance_to_segment(r[0], p[:2])) < radius:
                score += 1.0e5
    return score


def device(W, f, pad, weight, palette, d, image):
    fixed = copy.deepcopy(d.get("labels", []))
    if not isinstance(fixed, list) or not 1 <= len(fixed) <= 12:
        raise Invalid("Supply 1 to 12 label points. Never invent positions for an unseen picture.")
    variable = []
    for i, mark in enumerate(fixed):
        fields(mark, ["text", "at"], ["side", "level"], "label")
        mark["text"] = visible_text(mark["text"], "label")
        u, v = project(mark["at"], (0, 0, 1, 1))
        if "level" in mark:
            num(mark["level"], 0, 1, "level")
        side = mark.get("side", "auto")
        if side not in ("left", "right", "auto"):
            raise Invalid("Use left, right or auto for side")
        if side == "auto":
            variable.append(i)
            mark["side"] = "left" if u < 0.5 else "right"
    limits = d["panels"][0].get("keep_clear", [])
    if not isinstance(limits, list) or len(limits) > 40:
        raise Invalid("Use at most 40 keep_clear entries.")
    for guard in limits:
        fields(guard, ["name", "box"], where="keep_clear")
        if not isinstance(guard["box"], list) or len(guard["box"]) != 4:
            raise Invalid("Invalid keep_clear box")
        left, t, r, b = guard["box"]
        project([left, t], (0, 0, 1, 1))
        project([r, b], (0, 0, 1, 1))
        if not left < r or not t < b:
            raise Invalid("Reversed guard rectangle")

    def fit(marks):
        h, frame, paths = allocate_rails(d, W, f, pad, weight, image, marks)
        return penalty(paths, d, frame), h, frame, paths

    best = fit(fixed)
    for repeat in range(3):
        changed = False
        for i in variable:
            alternative = copy.deepcopy(fixed)
            n = alternative[i]
            n["side"] = "right" if n["side"] == "left" else "left"
            trial = fit(alternative)
            if trial[0] < best[0] - 0.01:
                best, fixed = trial, alternative
                changed = True
        if not changed:
            break
    _, H, frame, paths = best
    if best[0] >= 1.0e5:
        raise Invalid(
            "A leader crosses an anchor, another leader or a protected area. Adjust side or level and recheck."
        )
    page = Page(d["title"], W, H, palette, weight)
    page.image(image, frame, "Picture 1")
    for index, mark, x, y, width, pts in paths:
        tag = "1-" + str(index + 1)
        page.label(
            "Leader label " + tag,
            mark["text"],
            x,
            y,
            width,
            f,
            align="r" if mark["side"] == "left" else "l",
        )
        if d.get("halo"):
            with page.group("Line and contrast underlay " + tag):
                page.path("Guide halo " + tag, pts, "FFFFFF", weight + 1.16)
                page.path("Leader " + tag, pts, page.ink, weight)
        else:
            page.path("Leader " + tag, pts, page.ink, weight)
        radius = max(weight * 1.65, f * 0.201, 1.6)
        page.dot("Anchor " + tag, *pts[0], radius, page.accent, "FFFFFF", max(0.58, radius * 0.36))
    return page


def check_demo_marks(d):
    """Compare a named demonstration anchor with a ray map of that exact camera."""
    if d["kind"] != "device":
        return []
    image = d["panels"][0]["image"]
    if not image.startswith("@"):
        return []
    key = image[1:]
    lib = read_json(ART / "library.json")
    if key not in lib or not lib[key]["marks"]:
        return []
    hit = read_json(ART / (key + ".hit.json"))
    expected = {m["name"].casefold(): m["first_hit"].split(".")[0] for m in lib[key]["marks"]}
    alternatives = {
        "Meander": {"Foil gauge", "Contact pad"},
        "Mass": {"Mass edge", "Hub"},
        "Loading pad": {"Hanger", "Hanger cheek"},
        "Foot": {"Foot rim"},
        "Plunger": {"Plunger trim", "Loading head", "Loading collar"},
    }
    results = []
    for label in d["labels"]:
        text = label["text"].strip().casefold()
        if text not in expected:
            continue
        u, v = project(label["at"], (0, 0, 1, 1))
        row = hit["rows"][min(int(v * hit["height"]), hit["height"] - 1)]
        x = min(int(u * hit["width"]), hit["width"] - 1)
        actual = ""
        for length, code in zip(row[::2], row[1::2]):
            if x < length:
                actual = hit["names"][code]
                break
            x -= length
        part = expected[text]
        if actual != part and actual not in alternatives.get(part, set()):
            raise Invalid(
                f"Check {text}: the supplied model shows {actual or 'empty space'} at that point."
            )
        results.append({"label": label["text"], "first_hit": actual})
    return results


def decorate(page, d, rows, W, f, colors, weight):
    """Put vector annotations on source images, then add optional editorial text."""
    palette = {
        "ink": colors[0],
        "teal": "00675C",
        "blue": "225791",
        "copper": "A33F16",
        "white": "FFFFFF",
        "red": "A4362B",
        "gray": "586572",
    }
    for i, panel in enumerate(rows):
        if "arrows" not in panel:
            continue
        arrows = panel["arrows"]
        if not isinstance(arrows, list) or len(arrows) > 24 or "image" not in panel:
            raise Invalid("Use a list of up to 24 paths with an image.")
        for j, a in enumerate(arrows):
            fields(a, ["start", "end"], ["color", "head"], "image arrow")
            if type(a.get("head", True)) is not bool:
                raise Invalid("head must be true or false")
            color = palette.get(a.get("color", "ink"))
            if not color:
                raise Invalid("Unknown arrow color. Choose " + ", ".join(palette))
            box = page.frames[i]
            pos = [project(a[k], box) for k in ("start", "end")]
            if any(not 0.001 <= v <= 0.999 for key in ("start", "end") for v in a[key]):
                raise Invalid("Move arrow endpoints inside the image.")
            role = f"Path {i + 1}-{j + 1}"
            with page.group(role):
                width = min(2.4, weight * 1.38)
                if color != "FFFFFF":
                    page.path(role + " casing", pos, "FFFFFF", width + 1.02)
                page.arrow(*pos, f, color, role, width, a.get("head", True))
    if type(d.get("heading", False)) is not bool:
        raise Invalid("heading must be a boolean")
    title = visible_text(d["title"], "figure heading") if d.get("heading") else ""
    legend = visible_text(d["legend"], "figure key") if "legend" in d else ""
    if title or legend:
        page.frame(title, legend, f)


def render(d, base):
    kind = d.get("kind")
    common = [
        "caption",
        "caption_zh",
        "sources",
        "preset",
        "font_pt",
        "width_mm",
        "line_pt",
        "palette",
        "source_note",
        "heading",
        "legend",
        "refs",
    ]
    circular = kind in radial.KINDS
    if circular:
        keys = ["kind", "title", "center", "sectors"]
        common.append("arrows")
        if kind == "taiji":
            keys.append("bands")
        fields(d, keys, common + ["key"], "radial plan")
        rows = radial.validate(d)
    else:
        fields(
            d,
            ["kind", "title", "panels"],
            common + ["labels", "flow", "columns", "halo", "detail_box"],
            "paper plan",
        )
        if kind not in EX:
            raise Invalid("Choose device, route, pair, plate, taiji or orbit")
        rows = d["panels"]
        if not isinstance(rows, list):
            raise Invalid("panels must be a list")
        limits = {"device": (1, 1), "pair": (2, 2), "route": (2, 8), "plate": (2, 6)}
        two_or_more(len(rows), kind, limits[kind])
    d["title"] = clean(d["title"], "title", 150)
    if d.get("preset", "thesis") not in PRESETS:
        raise Invalid("Unknown paper size preset")
    size, standard = PRESETS[d.get("preset", "thesis")]
    W = num(d.get("width_mm", size), 70, 340, "width_mm") * UNIT
    f = num(d.get("font_pt", standard), 6, 26, "font_pt")
    if round(f * 2) != f * 2:
        raise Invalid("Use whole or half-point type")
    weight = num(d.get("line_pt", 0.8), 0.35, 2.5, "line_pt")
    colors = COLORS.get(d.get("palette", "teal"))
    if not colors:
        raise Invalid("Choose teal, blue, mono or copper")
    pad = max(6, W * 0.029)
    if "halo" in d and (kind != "device" or type(d["halo"]) is not bool):
        raise Invalid("Use a boolean halo with a device only")
    if kind != "device" and "labels" in d:
        raise Invalid("Only device accepts component labels")
    if "flow" in d and kind != "route":
        raise Invalid("Only a route specifies flow")
    if ("columns" in d or "detail_box" in d) and kind not in ("pair", "plate"):
        raise Invalid("Columns and detail windows apply to panel layouts only")
    if kind == "pair" and d.get("columns", 1) not in (1, 2):
        raise Invalid("Choose 1 or 2 columns")
    catalog = records(d["sources"]) if "sources" in d else {}
    images = []
    credits = []
    warnings = []
    for i, p in enumerate(rows, 1):
        extra = ["image", "alt", "source"]
        if not circular:
            extra.append("arrows")
        if kind == "route":
            extra.append("detail")
        if kind == "device":
            extra.append("keep_clear")
        fields(p, ["title"], extra, "panel " + str(i))
        p["title"] = visible_text(p["title"], "panel name")
        if p.get("detail"):
            p["detail"] = visible_text(p["detail"], "stage description")
        if p.get("source") is not None:
            record = catalog.get(p["source"])
            if not record:
                raise Invalid("Missing source " + str(p["source"]))
            credits.append((str(i) + " " + p["title"], record))
        elif "image" in p:
            raise Invalid("Provide a source ID for panel " + str(i))
        if "image" in p:
            if not p.get("source"):
                raise Invalid("Missing artwork source")
            if record["kind"] not in ("original", "model", "reuse", "adaptation", "illustration"):
                raise Invalid("A context citation cannot authorize an image")
            if p["image"].startswith("@") and record["kind"] != "illustration":
                raise Invalid("Do not present the teaching models as research data")
            images.append(read_art(p, base))
        if sum(len(a[0]) for a in images) > 96 * 1024**2:
            raise Invalid("Image budget exceeded")
    if (kind != "route" or images) and len(images) != len(rows):
        raise Invalid("Give every panel an image, or supply a text-only route")
    if kind == "pair" and abs(images[0][2] / images[0][1] - images[1][2] / images[1][1]) > 0.024:
        warnings.append("Different aspect ratios. Confirm the original framing and physical scale.")
    if circular:
        page = radial.build(d, images, W, f, weight, colors)
    elif kind == "device":
        page = device(W, f, pad, weight, colors, d, images[0])
    elif kind == "route":
        page = build_route(W, f, pad, weight, colors, d, rows, images)
    else:
        page = build_panels(W, f, pad, weight, colors, d, rows, images)
    decorate(page, d, rows, W, f, colors, weight)
    if len(images) and min(r["ppi"] for r in page.pix) < 300:
        warnings.append("A source image has less than 300 ppi at this width. Confirm at final size.")
    if any(r.get("image", "").startswith("@") for r in rows):
        if any(not r.get("image", "").startswith("@") for r in rows):
            raise Invalid("Keep teaching examples separate from research images")
        credits = []
        optical = [r["image"][1:] in radial.OPTICS for r in rows]
        if any(optical):
            credits.append(("Optical teaching models", radial.CREDIT))
        if not all(optical):
            credits.append(("Original teaching models", DEMO_CREDIT))
    if circular:
        credits.append(radial.layout_credit(kind))
    if "refs" in d:
        if not isinstance(d["refs"], list) or len(d["refs"]) > 50:
            raise Invalid("refs must be a list of up to 50 IDs")
        for n, ref in enumerate(d["refs"], 1):
            credits.append((f"Background {n}", source_for(catalog, ref)))
    if "source_note" in d:
        credits.append(
            (
                "Context",
                dict(
                    kind="original",
                    credit=clean(d["source_note"], "source_note", 750),
                    locator="Input to this figure",
                ),
            )
        )
    if not credits:
        warnings.append("No publication reference supplied. Verify whether this workflow needs a citation.")
        credits.append(
            (
                "Workflow",
                dict(
                    kind="original",
                    credit="Steps supplied in this figure plan",
                    locator="Verify the order and terminology before publication",
                ),
            )
        )
    caps = [clean(d[k], k, 1600) for k in ("caption_zh", "caption") if d.get(k)]
    if not caps:
        warnings.append("Draft caption needed. Keep interpretations in the manuscript.")
    return page, caps, credits, warnings


def sample_targets(rgba, labels):
    """Sample the untouched source before drawing markers. Never assign part identity."""
    w, h = rgba.size
    samples = []
    for mark in labels:
        u, v = project(mark["at"], (0, 0, 1, 1))
        x = min(int(u * w), w - 1)
        y = min(int(v * h), h - 1)
        r, g, b, a = rgba.getpixel((x, y))
        samples.append(dict(text=mark["text"], pixel_xy=[x, y], rgb=f"#{r:02X}{g:02X}{b:02X}", alpha=a))
    return samples


def build_one(plan, base, path, revision=None):
    d = copy.deepcopy(plan)
    page, caps, credits, warnings = render(d, base)
    verified = check_demo_marks(d)
    if d["kind"] == "device" and len(verified) < len(d["labels"]):
        warnings.append("Confirm all unverified component names and landmarks against the source.")
    refs = {}
    image_keys = [k for k in page.data if k.startswith("ppt/media/paper-")]
    inputs = radial.rows(d) if d["kind"] in radial.KINDS else d["panels"]
    for j, p in enumerate(inputs, 1):
        if "image" in p and not p["image"].startswith("@"):
            original = local(base, p["image"])
            target = f"artwork-{j:02}.png"
            # Preserve an editable project with stable, sanitized filenames.
            (path / target).write_bytes(page.data[image_keys[j - 1]])
            refs[target] = fingerprint(original)
            p["image"] = target
    page.save(path, caps, credits)
    from paper_check import specification

    fig = specification(d, page)
    use_masks = False
    samples = []
    if d["kind"] == "device":
        if importlib.util.find_spec("PIL") is None:
            warnings.append("Install Pillow for the optional PNG silhouette check.")
        else:
            from PIL import Image

            picture = next(v for k, v in page.data.items() if k.startswith("ppt/media/"))
            with Image.open(io.BytesIO(picture)) as im:
                if im.width * im.height <= 32000000:
                    rgba = im.convert("RGBA")
                    samples = sample_targets(rgba, d["labels"])
                    use_masks = rgba.getchannel("A").getextrema()[0] < 32
                else:
                    warnings.append(
                        "Image too large for source sampling. Inspect targets at full resolution."
                    )
            if not use_masks:
                warnings.append("No usable alpha mask. Inspect the photo and callout targets manually.")
    out = path / "figure.pptx"
    result = audit(out, padding=3.0, require_notes=True, silhouettes=use_masks, figures=[fig])
    if result["issues"] or result["review"]:
        raise Invalid("Reposition labels or change the layout. " + serial(result))
    (path / "figure.json").write_text(serial(d), encoding="utf8")
    report = {
        "version": VERSION,
        "kind": d["kind"],
        "width_mm": round(page.width / UNIT, 2),
        "height_mm": round(page.height / UNIT, 2),
        "images": page.pix,
        "source_hashes": refs,
        "matched_demo_parts": verified,
        "sha256": fingerprint(out),
        "preflight": result,
        "inspect": warnings,
    }
    if d["kind"] in radial.KINDS:
        report["label_mode"] = page.label_mode
        report["sectors"] = len(d["sectors"])
    if d["kind"] == "device":
        report["anchor_samples"] = samples
    if d["kind"] == "route":
        report["steps"] = len(d["panels"])
        report["flow"] = page.flow
    report["files"] = {
        name: fingerprint(path / name)
        for name in ("figure.pptx", "figure.svg", "figure.json", "caption.txt", *refs)
    }
    if revision is not None:
        report["revision"] = revision
        if revision["review"]:
            warnings.append(
                "Review the unchanged caption fields after renaming: " + ", ".join(revision["review"])
            )
    (path / "report.json").write_text(serial(report), encoding="utf8")
    return report


def route_file(path, title, flow):
    if path.stat().st_size > 16384:
        raise Invalid("Keep the step outline under 16 KiB")
    panels = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = re.sub(r"^(?:[-*]\s+|\d+[.)]\s+)", "", line.strip())
        if not line:
            continue
        name, _, detail = line.partition("|")
        panel = {"title": name.strip()}
        if detail.strip():
            panel["detail"] = detail.strip()
        panels.append(panel)
    return dict(title=title, kind="route", panels=panels, flow=flow)


def unpack_examples(d, directory):
    """Make every demonstration illustration a project-relative file before building."""
    items = radial.rows(d) if d.get("kind") in radial.KINDS else d["panels"]
    demo = [p for p in items if p.get("image", "").startswith("@")]
    if not demo:
        return False
    if len(demo) != len(items):
        raise Invalid("Replace all teaching images together before using your own data.")
    check_demo_marks(d)
    for j, panel in enumerate(items, 1):
        source = source_for(d["sources"], panel["source"])
        if source["kind"] != "illustration":
            raise Invalid("Packaged images must retain their teaching credit.")
        data, _, _, _ = read_art(panel, directory)
        name = f"artwork-{j:02}.png"
        with (directory / name).open("xb") as stream:
            stream.write(data)
        panel["image"] = name
    return True


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--version", action="version", version=VERSION)
    commands = cli.add_subparsers(dest="command", required=True)
    for key, description in [
        ("demo", "Create classroom schematics with supplied models"),
        ("init", "Start a single editable plan"),
        ("build", "Build from figure.json"),
        ("route", "Read one English workflow step per line"),
        ("revise", "Reflow or rename labels in a new copy of a saved figure"),
    ]:
        opt = commands.add_parser(key, help=description)
        opt.add_argument("--out", type=Path, required=True, help="New local output directory")
        opt.add_argument("--preset", choices=PRESETS)
        opt.add_argument("--width-mm", type=float)
        opt.add_argument("--font-pt", type=float)
        opt.add_argument("--palette", choices=COLORS)
        opt.add_argument(
            "--heading",
            action=argparse.BooleanOptionalAction,
            default=None,
            help="Show or hide the optional in-figure title",
        )
        keyline = opt.add_mutually_exclusive_group()
        keyline.add_argument("--legend", help="Short English key below the artwork")
        keyline.add_argument(
            "--no-legend",
            action="store_const",
            const="",
            dest="legend",
            help="Omit the key when it has been moved to the manuscript",
        )
        opt.add_argument(
            "--portable",
            action="store_true",
            help="Copy bundled image aliases to the output and use relative paths",
        )
        available = list(EX) + list(radial.KINDS)
        if key == "init":
            opt.add_argument("kind", choices=available)
        if key == "demo":
            opt.add_argument("--kind", choices=available, help="Only this example")
        if key in ("init", "build", "revise"):
            opt.add_argument("--key", choices=("inline", "below", "auto"))
            opt.add_argument("--flow", choices=("auto", "row", "snake", "column"))
        if key in ("build", "route", "revise"):
            opt.add_argument("input", type=Path)
        if key == "revise":
            opt.add_argument(
                "--rename",
                nargs=2,
                metavar=("OLD", "NEW"),
                action="append",
                help="Replace one unique visible label. Repeat for several changes.",
            )
        if key == "route":
            opt.add_argument("--title", default="Experimental workflow")
            opt.add_argument("--flow", default="auto", choices=("auto", "row", "snake", "column"))
        opt.add_argument("--caption", help="English caption kept outside the artwork")
        opt.add_argument("--caption-zh", help="Optional Chinese caption kept outside the artwork")
        opt.add_argument("--source-note", help="Plain context for author-supplied wording")
    args = cli.parse_args(argv)
    try:
        base = Path.cwd()
        revision = None
        if args.command == "demo":
            plans = [demos()[args.kind]] if args.kind else list(demos().values())
        elif args.command == "init":
            plans = [demos()[args.kind]]
        elif args.command == "revise":
            from revisions import revise

            source = args.input.resolve(strict=True)
            base = source if source.is_dir() else source.parent
            plan, revision = revise(source, args)
            plans = [plan]
        else:
            base = args.input.resolve().parent
            plans = [
                read_json(args.input)
                if args.command == "build"
                else route_file(args.input, args.title, args.flow)
            ]

        def generate(directory):
            for d in plans:
                if getattr(args, "key", None):
                    if d.get("kind") not in radial.KINDS:
                        raise Invalid("--key is for taiji and orbit only")
                    d["key"] = args.key
                if getattr(args, "flow", None) is not None:
                    if d["kind"] != "route":
                        raise Invalid("--flow is for routes only")
                    d["flow"] = args.flow
                if args.preset:
                    for field in ("width_mm", "font_pt"):
                        d.pop(field, None)
                if args.legend is not None:
                    if args.legend:
                        d["legend"] = args.legend
                    else:
                        d.pop("legend", None)
                for field in (
                    "width_mm",
                    "font_pt",
                    "palette",
                    "preset",
                    "caption",
                    "caption_zh",
                    "source_note",
                    "heading",
                ):
                    if getattr(args, field, None) is not None:
                        d[field] = getattr(args, field)
                if args.command == "init":
                    if args.portable:
                        unpack_examples(d, directory)
                    (directory / "figure.json").write_text(serial(d), encoding="utf8")
                    continue
                dest = directory
                if args.command == "demo":
                    dest = directory / d["kind"]
                    dest.mkdir()
                local_base = dest if args.portable and unpack_examples(d, dest) else base
                report = build_one(d, local_base, dest, revision)
                for message in report["inspect"]:
                    print(message, file=sys.stderr)

        checked_output(args.out, generate)
        print(f"Saved {len(plans)} plan(s) to {args.out}. Inspect at the final print size.")
        return 0
    except (
        OSError,
        ValueError,
        KeyError,
        AttributeError,
        TypeError,
        IndexError,
        OverflowError,
        RecursionError,
        ET.ParseError,
        zipfile.BadZipFile,
    ) as exc:
        print("Paper figure stopped: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
