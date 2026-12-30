"""Cross-check a single native slide against its saved paper.py source plan."""

from collections import defaultdict
import io
import math

from callouts import label_text
from evidence import Invalid
from parts import NS, q, relationships


def lettering(tree, visible_ids=None):
    result = defaultdict(list)
    for sp in tree.findall(".//p:sp", NS):
        header = sp.find("p:nvSpPr/p:cNvPr", NS)
        if header is None or (visible_ids is not None and header.get("id") not in visible_ids):
            continue
        name = header.get("name", "")
        if name.startswith("Leader label "):
            continue  # Checked with its numbered anchor and leader in callouts.py.
        text = label_text(sp)
        if text:
            result[name].append(text)
    return dict(result)


def specification(d, page):
    """Capture only the generated requirements. Never open a linked PowerPoint object."""
    spec = {
        "title": d["title"],
        "layout": "paper",
        "kind": d["kind"],
        "width": page.width * 4 / 3,
        "height": page.height * 4 / 3,
        "lettering": lettering(page.tree),
        "artwork": {},
        "regions": region_assignments(d),
        "paths": [],
        "crops": {},
    }
    for i, panel in enumerate(d.get("panels", [])):
        for j, path in enumerate(panel.get("arrows", [])):
            spec["paths"].append((f"Path {i + 1}-{j + 1}", page.pix[i]["role"], path))
    for node in page.tree.findall(".//p:pic", NS):
        header = node.find("p:nvPicPr/p:cNvPr", NS)
        key = "ppt/media/paper-" + header.get("id") + ".png"
        spec["artwork"][header.get("name")] = page.data[key]
        crop = node.find("p:blipFill/a:srcRect", NS)
        spec["crops"][header.get("name")] = [
            int(crop.get(k, "0")) / 100000 if crop is not None else 0 for k in "ltrb"
        ]
    if d["kind"] == "device":
        spec.update(layout="assembly", image=d["panels"][0], labels=d["labels"])
    return spec


def compare_image(expected, actual):
    """Allow lossless repacking by Office. Keep the exact-byte path dependency-free."""
    if actual == expected:
        return True
    if len(actual) > 24 * 1024**2:
        return False
    try:
        from PIL import Image

        with (
            Image.open(io.BytesIO(expected), formats=["PNG"]) as a,
            Image.open(io.BytesIO(actual), formats=["PNG"]) as b,
        ):
            if a.size != b.size or a.width * a.height > 8_000_000 or getattr(b, "is_animated", False):
                return False
            return a.convert("RGBA").tobytes() == b.convert("RGBA").tobytes()
    except (ImportError, OSError, ValueError):
        return False


def compare(spec, pkg, part, tree, objects, page, width, height):
    """Report overwritten text, replaced pictures and changed page size after hand edits."""
    findings = []

    def fail(code, **details):
        findings.append(dict(page=page, code=code, **details))

    if abs(width - spec["width"]) > 0.25 or abs(height - spec["height"]) > 0.25:
        fail(
            "paper-size-mismatch",
            expected_mm=[round(spec[k] * 25.4 / 96, 2) for k in ("width", "height")],
            actual_mm=[round(val * 25.4 / 96, 2) for val in (width, height)],
        )
    expected = spec["lettering"]
    found = lettering(tree, {o.uid for o in objects if o.kind == "text"})
    for role in sorted(set(expected) | set(found)):
        if expected.get(role) != found.get(role):
            fail(
                "paper-text-mismatch",
                objects=[role],
                expected=expected.get(role, []),
                actual=found.get(role, []),
            )
    links = relationships(pkg, part)
    nodes = {
        p.find("p:nvPicPr/p:cNvPr", NS).get("id"): p
        for p in tree.findall(".//p:pic", NS)
        if p.find("p:nvPicPr/p:cNvPr", NS) is not None
    }
    by_name = defaultdict(list)
    for item in objects:
        if item.kind == "picture":
            by_name[item.name].append(item)
    for role in sorted(set(spec["artwork"]) | set(by_name)):
        if role not in spec["artwork"] or len(by_name[role]) != 1:
            fail(
                "paper-picture-count",
                objects=[role],
                expected=int(role in spec["artwork"]),
                actual=len(by_name[role]),
            )
            continue
        pic = by_name[role][0]
        node = nodes[pic.uid]
        blip = node.find("p:blipFill/a:blip", NS)
        key = None if blip is None else blip.get(q("r:embed"))
        kind, path, external = links.get(key, ("", "", True))
        image = spec["artwork"][role]
        if external or kind != "image" or path not in pkg or not compare_image(image, pkg[path]):
            fail(
                "paper-picture-mismatch",
                objects=[pic.print_id()],
                detail="Embedded image differs from the plan. Check its identity and any Office compression.",
            )
        # Derive the intended aspect ratio directly from the validated PNG header.
        # A crop changes the effective height and width but must not stretch the result.
        crop = node.find("p:blipFill/a:srcRect", NS)
        left, t, r, b = [int(crop.get(c, "0")) / 100000 if crop is not None else 0 for c in "ltrb"]
        iw = int.from_bytes(image[16:20], "big") * (1 - left - r)
        ih = int.from_bytes(image[20:24], "big") * (1 - t - b)
        w = math.dist(pic.rect[0], pic.rect[1])
        h = math.dist(pic.rect[0], pic.rect[3])
        if min(w, h, iw, ih) <= 0 or abs(w * ih / (h * iw) - 1) > 0.005:
            fail("stretched-picture", objects=[pic.print_id()])
        if any(abs(a - b) > 1.1e-5 for a, b in zip((left, t, r, b), spec["crops"][role])):
            fail(
                "paper-crop-changed",
                objects=[pic.print_id()],
                detail="Check the original crop and scale bars before rebuilding.",
            )
    if spec["regions"]:
        findings.extend(verify_regions(spec, objects, page))
    if spec["paths"]:
        findings.extend(verify_directions(spec["paths"], objects, nodes, page))
    return findings


def region_assignments(plan):
    """Relate editable labels and insets to their actual, named curved regions."""
    regions = []
    if plan["kind"] not in ("taiji", "orbit"):
        return regions
    paired = plan["kind"] == "taiji"
    if paired:
        # The white disk runs behind the S-shaped half. An inset must be inside
        # the disk and on the correct side of the dividing curve.
        for role in ("Center picture", "Center label"):
            for i in (1, 2):
                regions.extend([(f"{role} {i}", "Light half", True), (f"{role} {i}", "Dark half", i == 2)])
    for i in range(1, (3 if paired else len(plan["sectors"])) + 1):
        regions.append((f"Band label {i}", f"Band {i}", True))
    number = 0
    for i, sector in enumerate(plan["sectors"], 1):
        if paired:
            regions.append((f"Rim label {i}", f"Rim {i}", True))
        for _ in sector["items"]:
            number += 1
            boundary = f"Field {i}" if paired else f"Item ring {number}"
            regions.append((f"Item picture {number}", boundary, True))
            if paired:
                regions.append((f"Item label {number}", boundary, True))
    return regions


def contains_point(path, point):
    """Even-odd test, also valid for the concave S-shaped half."""
    x, y = point
    odd = False
    for (x1, y1), (x2, y2) in path:
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            odd = not odd
    return odd


def verify_regions(spec, objects, page):
    from collisions import enters, issue

    by_name = defaultdict(list)
    for item in objects:
        by_name[item.name].append(item)
    findings = []
    absent = set()
    for name, boundary, inside in spec["regions"]:
        outlines = by_name[boundary]
        if len(outlines) != 1 or not outlines[0].path:
            if boundary not in absent:
                findings.append(dict(page=page, code="missing-sector", objects=[boundary]))
                absent.add(boundary)
            continue
        if len(by_name[name]) != 1:
            continue  # Other checks identify missing or duplicated content.
        obj, outline = by_name[name][0], outlines[0]
        center = tuple(sum(k) / 4 for k in zip(*obj.rect))
        if contains_point(outline.path, center) != inside:
            findings.append(issue(page, "wrong-sector", obj, outline))
        elif obj.kind == "picture" and any(
            enters(e, obj.rect, outline.radius + 0.01) for e in outline.path
        ):
            findings.append(issue(page, "picture-crosses-sector", obj, outline))
    return findings


def verify_directions(paths, objects, nodes, page):
    """An arrow on a published diagram must still agree with its direction in the plan."""
    from guards import area_of_interest

    by_name = defaultdict(list)
    for obj in objects:
        by_name[obj.name].append(obj)
    result = []
    for name, owner, spec in paths:
        has_head = spec.get("head", True)
        line = by_name[name + " shaft"]
        tip = by_name[name + " tip"]
        image = by_name[owner]

        def flag(code):
            result.append(dict(page=page, code=code, objects=[owner, name]))

        if (
            len(line) != 1
            or not line[0].path
            or len(image) != 1
            or image[0].uid not in nodes
            or len(tip) != int(has_head)
            or has_head
            and len(tip[0].path) < 2
        ):
            flag("incomplete-path")
            continue
        pic = image[0]
        coords = []
        try:
            for which in ("start", "end"):
                x, y = spec[which]
                coords.append(area_of_interest(nodes[pic.uid], pic, (x, y, x, y))[0])
        except Invalid:
            flag("path-cropped")
            continue
        start, end = line[0].path[0][0], line[0].path[-1][1]
        if has_head:
            head = tip[0].path
            base = tuple((a + b) / 2 for a, b in zip(head[0][1], head[1][1]))
            if math.dist(base, end) > 0.75:
                flag("disconnected-arrowhead")
            end = head[0][0]
        if max(math.dist(coords[0], start), math.dist(coords[1], end)) > 0.75:
            flag("direction-drift")
    return result
