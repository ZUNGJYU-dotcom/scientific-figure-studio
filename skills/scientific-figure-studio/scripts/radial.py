"""Native, non-quantitative radial schematics. No rasterization of text or geometry."""

import math
from pathlib import Path

from drawing import visible_text, width_estimate
from evidence import Invalid, fields
from paper_shapes import Page, UNIT, wrap

ART = Path(__file__).resolve().parents[1] / "assets/optics"
OPTICS = (
    "pad_rest",
    "pad_pressed",
    "round_tip",
    "flat_tip",
    "rails",
    "backing",
    "straight",
    "hairpin",
    "one_core",
    "two_cores",
    "led",
    "lens",
    "diode",
    "amplifier",
)
KINDS = ("taiji", "orbit")
CREDIT = dict(
    kind="illustration",
    credit="Scientific Figure Studio, original Blender models",
    locator="fiber_models.py. Schematic geometry and illustrative positions",
    rights="MIT. No measured response is implied.",
)
SWATCHES = {
    "teal": ("0A766D", "345D90", "AA4D22", "795288"),
    "blue": ("214E82", "147478", "704A90", "A85019"),
    "copper": ("A34B23", "2F6072", "714676", "557029"),
    "mono": ("242E37", "465057", "59636A", "323F49"),
}


def layout_credit(kind):
    article, doi = {
        "taiji": (
            "Wang et al., Machine Learning-Enhanced Flexible Mechanical Sensing, Nano-Micro Letters (2023)",
            "10.1007/s40820-023-01013-9",
        ),
        "orbit": ("Hegde et al., Sensing in Soft Robotics, ACS Nano (2023)", "10.1021/acsnano.3c04089"),
    }[kind]
    return (
        "Composition",
        dict(
            kind="layout",
            credit=article,
            doi=doi,
            locator="Figure 1",
            changes="New geometric paths, labels, colors and illustrations. No article insets included",
            rights="Layout reference © 2023 The Authors, CC BY 4.0",
            url="https://creativecommons.org/licenses/by/4.0/",
        ),
    )


def examples():
    def item(title, asset):
        return {"title": title, "image": "@" + asset, "source": "model"}

    choices = [
        ("Probes", ("Round tip", "round_tip"), ("Flat tip", "flat_tip")),
        ("Support", ("Side rails", "rails"), ("Backing", "backing")),
        ("Routing", ("Straight", "straight"), ("U-bend", "hairpin")),
        ("Cores", ("Single", "one_core"), ("Dual", "two_cores")),
        ("Receiver", ("Photodiode", "diode"), ("Amplifier", "amplifier")),
        ("Source", ("LED", "led"), ("Lens", "lens")),
    ]
    out = {}
    for kind in KINDS:
        taiji = kind == "taiji"
        selected = choices if taiji else [choices[i] for i in (0, 2, 4, 5)]
        sectors = [dict(title=title, items=[item(*a), item(*b)]) for title, a, b in selected]
        centers = (
            [item("At rest", "pad_rest"), item("Indented", "pad_pressed")]
            if taiji
            else [item("Optical pad", "pad_pressed")]
        )
        plan = dict(
            kind=kind, preset="thesis", sources={"model": CREDIT.copy()}, center=centers, sectors=sectors
        )
        if taiji:
            plan.update(
                title="Optical sensing under indentation",
                bands=["Contact", "Optics", "Readout"],
                arrows=True,
                caption="Optical pad at rest and under indentation. Outer views illustrate design choices. The arrows guide reading order, with no implied cycle or quantitative scale.",
                caption_zh="光纤触觉垫的初始与压入状态。外圈展示可选结构和器件，箭头指示阅读顺序。形变量和扇区面积均为示意。",
            )
        else:
            plan.update(
                title="Elements of an optical tactile sensor",
                caption="Examples of contact probes, guide paths, detection electronics and illumination optics. The components illustrate alternatives and do not represent one tested system.",
                caption_zh="光学触觉传感示意。外围按探头、导光路径、探测电路和照明光学分组，各示例展示可选设计。",
            )
        out[kind] = plan
    return out


def rows(d):
    return d["center"] + [item for group in d["sectors"] for item in group["items"]]


def validate(d):
    paired = d["kind"] == "taiji"
    centers = d["center"]
    groups = d["sectors"]
    n = 2 if paired else 1
    if not isinstance(centers, list) or len(centers) != n:
        raise Invalid(f"{d['kind']} needs {n} center views")
    allowed = (6,) if paired else (2, 3, 4)
    if not isinstance(groups, list) or len(groups) not in allowed:
        raise Invalid("Use six sectors in taiji or two to four in orbit.")
    for group in groups:
        fields(group, ["title", "items"], where="sector")
        group["title"] = visible_text(group["title"], "sector heading")
        if not isinstance(group["items"], list) or len(group["items"]) not in (1, 2):
            raise Invalid("Use one or two items per sector. Preserve the actual number of examples.")
    if not paired and d.get("arrows", False) is not False:
        raise Invalid("Orbit groups are non-directional. Omit arrows or set arrows to false.")
    if paired:
        if not isinstance(d["bands"], list) or len(d["bands"]) != 3:
            raise Invalid("Give three band names in clockwise order. Each names two neighboring sectors.")
        d["bands"] = [visible_text(t, "inner band") for t in d["bands"]]
        if type(d.get("arrows", False)) is not bool:
            raise Invalid("Set arrows to a boolean.")
    if d.get("key", "auto") not in ("auto", "inline", "below"):
        raise Invalid("Use auto, inline or below for key.")
    return rows(d)


def point(c, r, angle):
    a = math.radians(angle)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))


def arc(c, r, a, b):
    """Split at quadrant boundaries, using cubic segments no longer than 45 degrees."""
    result = []
    limits = [k * 45 for k in range(math.floor(min(a, b) / 45) + 1, math.ceil(max(a, b) / 45))]
    if b < a:
        limits.reverse()
    for end in limits + [b]:
        d = 4 * r * math.tan(math.radians(end - a) / 4) / 3
        p, q = point(c, r, a), point(c, r, end)
        result.append(("C", [point(p, d, a + 90), point(q, d, end - 90), q]))
        a = end
    return result


def ring(page, name, c, inner, outer, a, b, fill, arrow=False):
    """Build a true annular sector with an optional interlocking arrowhead."""
    mid = (outer + inner) / 2
    path = [("M", [point(c, outer, a)])] + arc(c, outer, a, b)
    if arrow:
        path.append(("L", [point(c, mid, b + 5.5)]))
    path.append(("L", [point(c, inner, b)]))
    path.extend(arc(c, inner, b, a))
    if arrow:
        path.append(("L", [point(c, mid, a + 5.5)]))
    page.curve_fill(name, path, fill)


def pale(code, amount):
    rgb = [int(code[i : i + 2], 16) for i in (0, 2, 4)]
    return "".join(f"{round(255 - (255 - c) * amount):02X}" for c in rgb)


def band_box(title, r0, r1, f):
    size = round(f * 2) / 2
    thick = size * 1.25
    # Center-aligned PowerPoint text includes the paragraph terminator in its
    # measured bounds. Reserve space for that mark at the tangent, not radially.
    width = width_estimate(title, True) * size + max(2.8, 0.67 * size)
    outer = math.sqrt(max(0.0, (r1 - 0.56) ** 2 - (width / 2) ** 2)) - thick / 2
    radius = min((r0 + r1) * 0.5, outer)
    if radius < r0 + thick / 2 + 0.56:
        raise Invalid(f"'{title}' extends past its band. Shorten the heading or increase figure width.")
    return width, radius, size


def tangent(page, name, title, c, a, r0, r1, f, color):
    """One editable text box tangent to an arc, with lower-hemisphere text upright."""
    width, radius, size = band_box(title, r0, r1, f)
    x, y = point(c, radius, a)
    rotation = ((a + 180) % 180) - 90
    if abs(rotation + 90) < 0.0001 and math.cos(math.radians(a)) > 0:
        rotation = 90
    page.label(name, title, x - width / 2, y, width, size, True, color, limit=1, rotation=rotation)


def center_pair(page, origin, views, images, f):
    c = origin
    R = 0.207 * page.width
    with page.group("Paired center"):
        page.dot("Light half", *c, R, "FFFFFF", "FFFFFF", 0)
        left, right = point(c, R / 2, 180), point(c, R / 2, 0)
        path = (
            [("M", [point(c, R, 180)])]
            + arc(left, R / 2, 180, 0)
            + arc(right, R / 2, 180, 360)
            + arc(c, R, 0, 180)
        )
        page.curve_fill("Dark half", path, page.ink)
        for i, sign in enumerate((-1, 1)):
            title = views[i]["title"]
            pt = f
            w = min(R * 1.18, width_estimate(title, True) * pt + 0.42 * pt)
            h = 1.25 * pt
            if math.hypot(w / 2, 0.666 * R + h / 2) > R - 0.45 or 0.666 * R - h / 2 < 0.505 * R:
                raise Invalid("The two center labels need a wider page or a smaller font.")
            x = c[0] + sign * R * 0.5
            a = images[i]
            factor = R * 0.465 / math.hypot(a[1] / 2, a[2] / 2)
            iw, ih = a[1] * factor, a[2] * factor
            page.image(a, (x - iw / 2, c[1] - ih / 2, iw, ih), f"Center picture {i + 1}")
            page.label(
                f"Center label {i + 1}",
                title,
                c[0] - w / 2,
                c[1] + sign * R * 0.666,
                w,
                pt,
                True,
                page.ink if i == 0 else "FFFFFF",
                limit=1,
            )


def compact(W, f):
    return f / W > 0.0335


def annuli(W, f):
    # At a fixed type size a narrow page needs more space for the bands.
    return (0.280, 0.425) if compact(W, f) else (0.274, 0.432)


def fits(rect, direction, half, W, f):
    """Test the complete rectangle in the annular slice, not just its center."""
    x, y, w, h = rect
    inset = max(0.004 * W, 1.38)
    inner, outer = annuli(W, f)
    if math.hypot(max(0, abs(x) - w / 2), max(0, abs(y) - h / 2)) < (inner + 0.003) * W + inset:
        return False
    if math.hypot(abs(x) + w / 2, abs(y) + h / 2) > outer * W - inset:
        return False
    ax, ay = direction
    for a in (x - w / 2, x + w / 2):
        for b in (y - h / 2, y + h / 2):
            if abs(a * ay - b * ax) > (a * ax + b * ay) * half - inset:
                return False
    return True


def item_box(W, angle, count, title, image, size):
    """Prefer a larger image and a single line. Never shrink text to clear an edge."""
    direction = point((0, 0), 1, angle)
    half = math.tan(math.radians(30 / count))
    text_width = width_estimate(title, True) * size + max(0.48 * size, 2.6)
    max_w = 0.225 * W if count == 1 else 0.152 * W
    widths = [text_width]
    if len(title.split()) > 1:
        widths.append(min(max_w, text_width * 0.69))
    candidates = []
    for tw in widths:
        if tw > max_w:
            continue
        try:
            n = len(wrap(title, size, tw, True))
        except Invalid:
            continue
        th = 1.25 * size * n
        gap = max(0.007 * W, 2.68)
        xlim = W * (0.17 if count == 1 else 0.14)
        for k in range(22):
            scale = min(xlim / image[1], 0.122 * W / image[2]) * (1 - k * 0.03)
            iw, ih = image[1] * scale, image[2] * scale
            if max(iw, ih) < 0.067 * W:
                break
            won = False
            for shift in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5):
                for delta in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5):
                    x, y = point((0, 0), W * (0.353 + delta * 0.004), angle + shift)
                    pic = (x, y - (th + gap) / 2, iw, ih)
                    cap = (x, y + (ih + gap) / 2, tw, th)
                    if fits(pic, direction, half, W, size) and fits(cap, direction, half, W, size):
                        # If there is room for more than one placement, stay near the center.
                        rank = max(iw, ih) / W - 0.0015 * (abs(delta) + abs(shift)) - 0.009 * (n - 1)
                        candidates.append((rank, pic, cap))
                        won = True
            if won:
                break
    if not candidates:
        raise Invalid(f"The sector label '{title}' needs more room. Try key=below or increase the width.")
    return max(candidates, key=lambda x: x[0])[1:]


def key_rows(W, f, items):
    cols = 2 if W / UNIT < 142 else 3
    rows = math.ceil(len(items) / cols)
    unit = (W - 0.05 * W) / cols
    band = []
    y = 0
    for ri in range(rows):
        entries = []
        for ci in range(cols):
            j = ri * cols + ci
            if j >= len(items):
                break
            w = unit - 2.85 * f
            n = len(wrap(items[j][0], f, w, False, 3))
            entries.append((j, ci, w, n))
        h = max(row[-1] for row in entries) * 1.25 * f
        for j, ci, w, n in entries:
            band.append((j, 0.025 * W + ci * unit, y + 1.25 * f * n / 2, w))
        y += h + max(3.8, 0.55 * f)
    return band, y + 0.015 * W


def add_key(page, W, f, top, items, lines):
    if not lines:
        return
    with page.group("Illustration key"):
        for j, x, y, width in lines:
            num = j + 1
            title, accent, code = items[j]
            page.label(f"Key letter {num}", code, x, top + y, 1.74 * f, f, True, accent)
            page.label(
                f"Key label {num}", title, x + 2.24 * f, top + y, width, f, False, align="l", limit=3
            )


def short_titles(titles, colors, codes, check, legend, mode):
    """Move all peers of a long heading together. Keep the full wording in reading order."""
    try:
        for title in titles:
            check(title)
    except Invalid:
        if mode == "inline":
            raise
        for title, accent, code in zip(titles, colors, codes):
            check(code)
            legend.append((title, accent, code))
        return codes
    return titles


def taiji(d, images, W, f, weight, colors, palette):
    c = W / 2, W / 2
    flat = []
    for i, group in enumerate(d["sectors"]):
        count = len(group["items"])
        step = 60 / count
        for j, panel in enumerate(group["items"]):
            angle = -210 + 60 * i + step * (j + 0.5)
            flat.append((i, angle, count, panel["title"]))
    labels = []
    mode = d.get("key", "auto")
    inner, outer = annuli(W, f)
    centers = short_titles(
        [v["title"] for v in d["center"]],
        [colors[0]] * 2,
        ["S1", "S2"],
        lambda t: wrap(t, f, 0.244 * W, True, 1),
        labels,
        mode,
    )
    bands = short_titles(
        d["bands"], palette, list("ABC"), lambda t: band_box(t, 0.211 * W, inner * W, f), labels, mode
    )
    headings = short_titles(
        [g["title"] for g in d["sectors"]],
        [palette[k // 2] for k in range(6)],
        list("123456"),
        lambda t: band_box(t, (outer + 0.003) * W, 0.491 * W, f),
        labels,
        mode,
    )
    below = mode == "below" or (mode == "auto" and W / UNIT < 115)

    def arrange(use_key):
        boxes = []
        for j, (_, angle, count, title) in enumerate(flat):
            text = chr(97 + j) if use_key else title
            boxes.append((text, item_box(W, angle, count, text, images[j + 2], f)))
        return boxes

    try:
        boxes = arrange(below)
    except Invalid:
        if below or mode != "auto":
            raise
        below = True
        boxes = arrange(True)
    if below:
        labels.extend((title, palette[i // 2], chr(97 + j)) for j, (i, _, _, title) in enumerate(flat))
    lines, extra = key_rows(W, f, labels) if labels else ([], 0)
    page = Page(d["title"], W, W + extra, colors, weight)
    page.label_mode = "below" if below else ("headings" if labels else "inline")
    center_pair(page, c, [{"title": t} for t in centers], images, f)
    arrow = d.get("arrows", False)
    for i, title in enumerate(bands):
        a = -210 + i * 120
        with page.group(f"Inner phase {i + 1}"):
            offset = -2.75 if arrow else 0.0
            ring(
                page,
                f"Band {i + 1}",
                c,
                0.211 * W,
                inner * W,
                a + 0.56 + offset,
                a + 119.44 + offset,
                palette[i],
                arrow,
            )
            tangent(page, f"Band label {i + 1}", title, c, a + 60, 0.211 * W, inner * W, f, "FFFFFF")
    k = 0
    for i, sector in enumerate(d["sectors"]):
        a = -210 + 60 * i
        accent = palette[i // 2]
        with page.group(f"Sector {i + 1}"):
            ring(
                page,
                f"Field {i + 1}",
                c,
                (inner + 0.003) * W,
                outer * W,
                a + 0.25,
                a + 59.75,
                pale(accent, 0.105 + 0.035 * (i % 2)),
            )
            ring(
                page,
                f"Rim {i + 1}",
                c,
                (outer + 0.003) * W,
                0.491 * W,
                a + 0.19,
                a + 59.81,
                pale(page.ink, 0.059),
            )
            tangent(
                page,
                f"Rim label {i + 1}",
                headings[i],
                c,
                a + 30,
                (outer + 0.003) * W,
                0.491 * W,
                f,
                page.ink,
            )
            for _ in sector["items"]:
                text, ((x, y, iw, ih), (tx, ty, tw, _)) = boxes[k]
                with page.group(f"Item {k + 1}"):
                    page.image(
                        images[k + 2],
                        (c[0] + x - iw / 2, c[1] + y - ih / 2, iw, ih),
                        f"Item picture {k + 1}",
                    )
                    page.label(
                        f"Item label {k + 1}", text, c[0] + tx - tw / 2, c[1] + ty, tw, f, True, accent
                    )
                k += 1
    add_key(page, W, f, W, labels, lines)
    return page


def orbit(d, images, W, f, weight, colors, palette):
    H = 0.765 * W
    c = (W / 2, H / 2)
    pairs = []
    for i, sector in enumerate(d["sectors"]):
        start = -180 + 360 * i / len(d["sectors"])
        extent = 360 / len(d["sectors"])
        for j, item in enumerate(sector["items"]):
            a = start + extent * (j + 0.5) / len(sector["items"])
            which = 1 if math.cos(math.radians(a)) >= 0 else -1
            x, y = point(c, 0.299 * W, a)
            gap = max(0.009 * W, 0.52 * f)
            edge = x + which * (0.073 * W + gap)
            width = (edge if which < 0 else W - edge) - 0.013 * W
            pairs.append((i, item["title"], x, y, which, edge, width))
    labels = []
    mode = d.get("key", "auto")
    inner, outer = (0.148, 0.221) if compact(W, f) else (0.154, 0.218)
    text_width = 0.222 * W if compact(W, f) else 0.206 * W
    text_size = f
    title = short_titles(
        [d["center"][0]["title"]],
        [colors[0]],
        ["S1"],
        lambda t: wrap(t, text_size, text_width, True, 1),
        labels,
        mode,
    )[0]
    headings = short_titles(
        [g["title"] for g in d["sectors"]],
        palette,
        list("ABCD")[: len(d["sectors"])],
        lambda t: band_box(t, inner * W, outer * W, f),
        labels,
        mode,
    )
    below = mode == "below"
    if mode == "auto":
        for _, item_title, x, y, sign, edge, width in pairs:
            try:
                wrap(item_title, f, width, True)
            except Invalid:
                below = True
    if below:
        labels.extend((text, palette[i], chr(97 + j)) for j, (i, text, *_) in enumerate(pairs))
    lines, extra = key_rows(W, f, labels) if labels else ([], 0)
    page = Page(d["title"], W, H + extra, colors, weight)
    page.label_mode = "below" if below else ("headings" if labels else "inline")
    with page.group("Center view"):
        ix, iy, iw, ih, ty = (
            (0.384, 0.031, 0.232, 0.110, 0.069) if compact(W, f) else (0.372, 0.052, 0.256, 0.132, 0.089)
        )
        page.image(images[0], (ix * W, c[1] - iy * W, iw * W, ih * W), "Center picture 1")
        page.label(
            "Center label 1",
            title,
            c[0] - text_width / 2,
            c[1] - ty * W,
            text_width,
            text_size,
            True,
            limit=1,
        )
    for i, sector in enumerate(d["sectors"]):
        start = -180 + 360 * i / len(d["sectors"])
        extent = 360 / len(d["sectors"])
        with page.group(f"Family {i + 1}"):
            ring(
                page,
                f"Band {i + 1}",
                c,
                inner * W,
                outer * W,
                start + 0.7,
                start + extent - 0.7,
                palette[i],
            )
            tangent(
                page,
                f"Band label {i + 1}",
                headings[i],
                c,
                start + extent / 2,
                inner * W,
                outer * W,
                f,
                "FFFFFF",
            )
    for j, (i, title, x, y, side, edge, w) in enumerate(pairs):
        with page.group(f"Item {j + 1}"):
            page.dot(
                f"Item ring {j + 1}",
                x,
                y,
                0.073 * W,
                pale(palette[i], 0.08),
                pale(palette[i], 0.65),
                weight * 0.63,
            )
            _, iw, ih, _ = images[j + 1]
            k = 0.138 * W / math.hypot(iw, ih)
            page.image(
                images[j + 1], (x - iw * k / 2, y - ih * k / 2, iw * k, ih * k), f"Item picture {j + 1}"
            )
            value = chr(97 + j) if below else title
            page.label(
                f"Item label {j + 1}",
                value,
                edge - w if side < 0 else edge,
                y,
                w,
                f,
                True,
                palette[i],
                align="r" if side < 0 else "l",
            )
    add_key(page, W, f, H, labels, lines)
    return page


def build(d, images, W, f, weight, colors):
    palette = SWATCHES[d.get("palette", "teal")]
    return (taiji if d["kind"] == "taiji" else orbit)(d, images, W, f, weight, colors, palette)
