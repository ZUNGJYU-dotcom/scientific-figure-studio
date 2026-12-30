"""Optional read-only alpha tests for the named callouts in the Studio layouts."""

import io
import math
import re

from evidence import Invalid
from parts import NS, q, relationships


def uv(rect, pt):
    """Inverse affine coordinates in a transformed picture rectangle."""
    origin, right, _, bottom = rect
    a, c = right[0]-origin[0], right[1]-origin[1]
    b, d = bottom[0]-origin[0], bottom[1]-origin[1]
    det = a*d-b*c
    if abs(det) < 1e-6:
        raise Invalid("Zero-area picture")
    x, y = pt[0]-origin[0], pt[1]-origin[1]
    return (d*x-b*y)/det, (a*y-c*x)/det


def alpha_for(pkg, part, node, picture):
    try:
        from PIL import Image
    except ImportError as exc:
        raise Invalid("The optional --silhouettes check needs Pillow. Install it in your project environment.") from exc
    blip = node.find("p:blipFill/a:blip", NS)
    if blip is None or not blip.get(q("r:embed")):
        raise Invalid("No local image")
    kind, key, ext = relationships(pkg, part)[blip.get(q("r:embed"))]
    if kind != "image" or ext or not key.lower().endswith(".png"):
        raise Invalid("Requires an embedded transparent PNG")
    crop = node.find("p:blipFill/a:srcRect", NS)
    left, top, right, bottom = [int(crop.get(k, "0"))/100000 if crop is not None else 0.
                                 for k in "ltrb"]
    if min(left, top, right, bottom) < 0 or left+right >= 1 or top+bottom >= 1:
        raise Invalid("Unsupported crop")
    with Image.open(io.BytesIO(pkg[key]), formats=["PNG"]) as im:
        if im.width * im.height > 32_000_000:
            raise Invalid("Use a smaller picture for silhouette testing")
        alpha = im.convert("RGBA").getchannel("A")
        if alpha.getextrema()[0] >= 32:
            raise Invalid("No transparent background")

    def ink(x, y):
        u, v = uv(picture.rect, (x, y))
        if not (0 <= u < 1 and 0 <= v < 1):
            return False
        i = int((left+u*(1-left-right))*alpha.width)
        j = int((top+v*(1-top-bottom))*alpha.height)
        return alpha.getpixel((min(i, alpha.width-1), min(j, alpha.height-1))) >= 32

    return ink


def near(ink, point, radius):
    rr = math.ceil(radius)
    if rr > 96:
        raise Invalid("Inspect exceptionally large markers by hand")
    x, y = point
    for dx in range(-rr, rr+1):
        for dy in range(-rr, rr+1):
            if dx*dx+dy*dy <= radius*radius and ink(x+dx, y+dy):
                return True
    return False


def on_arrow(ink, obj):
    if not obj.path:
        raise Invalid("Arrow path unavailable")
    for a, b in obj.path:
        count = max(1, math.ceil(math.dist(a, b)*2))
        if count > 32000:
            raise Invalid("Excessive arrow length")
        for i in range(count+1):
            t = i/count
            pt = ((1-t)*a[0]+t*b[0], (1-t)*a[1]+t*b[1])
            if near(ink, pt, max(2., obj.radius+1.)):
                return True
    return False


def test_art(pkg, part, tree, objects, page, make_issue, totals):
    """Report misses and possible arrow collisions. No semantic identification."""
    pics = {node.find("p:nvPicPr/p:cNvPr", NS).get("id"): node
            for node in tree.findall(".//p:pic", NS) if node.find("p:nvPicPr/p:cNvPr", NS) is not None}
    issues, warnings, masks = [], set(), {}
    for obj in objects:
        if obj.kind not in ("line", "edge"):
            continue
        match = re.fullmatch(r"(?:Anchor (\d+)-\d+|Motion (\d+))", obj.name)
        if not match:
            continue
        slot = "Picture "+(match[1] or match[2])
        candidates = [p for p in objects if p.name == slot and p.kind == "picture"]
        if len(candidates) != 1:
            warnings.add(f"Page {page}: {obj.name} has no unique target named {slot}.")
            continue
        picture = candidates[0]
        try:
            if slot not in masks:
                masks[slot] = alpha_for(pkg, part, pics[picture.uid], picture)
            ink = masks[slot]
            if match[1]:
                center = tuple(sum(x)/4 for x in zip(*obj.rect))
                radius = max(2., math.dist(obj.rect[0], obj.rect[1])/2+.5)
                if not ink(*center):
                    # A marker edge touching a spring does not imply that its center
                    # is on the wire. Distinguish that miss from a floating label.
                    code = "anchor-center-clear" if near(ink, center, radius) else "anchor-off-object"
                    issues.append(make_issue(page, code, obj, picture))
                totals["anchors"] += 1
            else:
                if on_arrow(ink, obj):
                    issues.append(make_issue(page, "motion-on-object", obj, picture))
                totals["motion_arrows"] += 1
        except (Invalid, OSError, KeyError, IndexError) as exc:
            warnings.add(f"Page {page}: inspect {slot} manually. {exc}")
    return issues, warnings
