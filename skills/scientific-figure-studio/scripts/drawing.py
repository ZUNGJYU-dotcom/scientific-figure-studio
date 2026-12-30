"""Replace named elements in the seven native schematic templates."""

import copy
import math
import re
import unicodedata
from xml.etree import ElementTree as ET

from evidence import Invalid, clean, fields, fingerprint, local
from parts import NS, SLIDE, child, q, relationships
from png_source import picture_png


def px(n):
    return str(round(n*9525))


def area(node):
    f = node.find("p:spPr/a:xfrm", NS)
    a, b = f.find("a:off", NS), f.find("a:ext", NS)
    return tuple(int(obj.get(k))/9525 for obj, k in [(a, "x"), (a, "y"), (b, "cx"), (b, "cy")])


def position(node, box):
    x, y, w, h = box
    f = node.find("p:spPr/a:xfrm", NS)
    f.find("a:off", NS).attrib.update(x=px(x), y=px(y))
    f.find("a:ext", NS).attrib.update(cx=px(w), cy=px(h))


def width_estimate(text, bold=False):
    # Approximate advances without a system font dependency. Rendering remains necessary.
    result = 0.
    for c in text:
        if unicodedata.east_asian_width(c) in ("W", "F"):
            result += 1.02
        elif c in " ,.;:'!ilI[]|":
            result += .281
        elif c in "frtj()/°-":
            result += .365
        elif c in "wmMW@%":
            result += .896
        elif c.isupper():
            result += .705
        elif unicodedata.combining(c):
            continue
        else:
            result += .57
    return result * (1.055 if bold else 1.)


def lines_for(text, limit, bold):
    """Break at word boundaries and keep a terminal number with its unit."""
    tokens = re.findall(r"\S+|\s+", text)
    lines, current = [], ""
    for token in tokens:
        if not token.strip():
            current += token
            continue
        combined = current+token
        if current.strip() and width_estimate(combined, bold) > limit:
            if re.fullmatch(r"[%μµa-zA-Z°²³]+[.,]?", token) and re.search(
                    r"\d\s+$", current) and len(current.split()) > 1:
                left, value = current.rstrip().rsplit(None, 1)
                lines.append(left.rstrip())
                current = value+" "+token
            else:
                lines.append(current.rstrip())
                current = token
        else:
            current = combined
    if current.strip():
        lines.append(current.rstrip())
    return lines


def font_node(p, points, bold):
    p.set("sz", str(round(points*100)))
    p.set("b", "1" if bold else "0")
    for tag, face in [("latin", "Arial"), ("ea", "Arial")]:
        node = p.find("a:"+tag, NS)
        if node is None:
            node = child(p, "a:"+tag)
        node.set("typeface", face)


def set_text(shape, value, max_lines=1, align=None, pt=None, low=None):
    """Preserve text as native runs. Fail instead of hiding an overlong label."""
    role = shape.find(".//p:cNvPr", NS).get("name")
    text = visible_text(value, role)
    _, _, w, h = area(shape)
    tx = shape.find("p:txBody", NS)
    template = tx.find("a:p", NS)
    rp = template.find("a:r/a:rPr", NS)
    bold = rp.get("b") in ("1", "true")
    size = pt or int(rp.get("sz"))/100
    low = low if low is not None else max(11., size*.775)
    while size >= low-.001:
        limit = (w-2)/(size*4/3)
        ls = [text] if max_lines == 1 else lines_for(text, limit, bold)
        if (len(ls) <= max_lines and max(width_estimate(t, bold) for t in ls) <= limit
                and len(ls)*size*1.52 <= h+.5):
            break
        size -= .5
    else:
        raise Invalid(f"Shorten the {role} label to fit: {text[:65]}")
    for para in tx.findall("a:p", NS):
        tx.remove(para)
    for t in ls:
        para = copy.deepcopy(template)
        pp = para.find("a:pPr", NS)
        if align is not None:
            pp.set("algn", align)
        for rp in para.findall(".//a:rPr", NS)+para.findall(".//a:defRPr", NS):
            font_node(rp, size, bold)
        para.find("a:r/a:t", NS).text = t
        tx.append(para)


def visible_text(value, where):
    text = clean(value, where, 850)
    if re.search(r"[\u3000-\u30ff\u3400-\u9fff\uf900-\ufaff\uff01-\uff60]", text):
        raise Invalid(f"Use an English on-figure label for {where}. Put translations in notes.")
    return text


def place_image(pkg, node, spec, base, example, ledger, rect, crop=(0, 0, 0, 0)):
    """Return the coordinate system of the original image, including cropped margins."""
    fields(spec, ["path", "source", "alt"], ["keep_clear"], where="image")
    alt = clean(spec["alt"], "image description", 500)
    attr = node.find(".//p:cNvPr", NS)
    attr.set("descr", alt)
    name = attr.get("name")
    fill = node.find("p:blipFill", NS)
    key = fill.find("a:blip", NS).get(q("r:embed"))
    tag, part, ext = relationships(pkg, SLIDE)[key]
    if ext or tag != "image" or not part.endswith(".png"):
        raise Invalid("Template requires a local PNG picture")
    for n in fill.findall("a:srcRect", NS):
        fill.remove(n)
    x, y, w, h = rect
    if spec["path"] == "@template":
        if not example:
            raise Invalid("Supply your artwork for a real figure. @template belongs to the example.")
        ledger.append(dict(slot=name, example=True))
        l, t, r, b = crop
        if any(crop):
            fill.insert(1, ET.Element(q("a:srcRect"), {
                k: str(round(v*100000)) for k, v in zip("ltrb", crop)}))
        uw, uh = w/(1-l-r), h/(1-t-b)
        position(node, rect)
        return x-uw*l, y-uh*t, uw, uh
    path = local(base, spec["path"])
    png, (iw, ih) = picture_png(path)
    scale = min(w/iw, h/ih)
    uw, uh = iw*scale, ih*scale
    box = (x+(w-uw)/2, y+(h-uh)/2, uw, uh)
    position(node, box)
    pkg[part] = png
    ledger.append(dict(slot=name, sha256=fingerprint(path), width=iw, height=ih))
    return box


def project(pair, box):
    if not (isinstance(pair, list) and len(pair) == 2 and
            all(type(n) in (int, float) and 0 <= n <= 1 for n in pair)):
        raise Invalid("A landmark needs two numbers in [0,1] from the image top left")
    x, y, w, h = box
    return x+w*pair[0], y+h*pair[1]


def line_path(shape, points):
    xx, yy = zip(*points)
    x0, y0 = min(xx), min(yy)
    ww, hh = max(.1, max(xx)-x0), max(.1, max(yy)-y0)
    position(shape, (x0, y0, ww, hh))
    path = shape.find(".//a:path", NS)
    path.clear()
    path.attrib.update(w=px(ww), h=px(hh), fill="none")
    for i, (a, b) in enumerate(points):
        step = child(path, "a:lnTo" if i else "a:moveTo")
        child(step, "a:pt", x=px(a-x0), y=px(b-y0))


def right_end_allowance(font_pt):
    """A conservative fraction of an em for Office's terminal paragraph mark.

    BoundWidth on right-aligned text sometimes extends past the box. The
    estimate is used until a matching PowerPoint measurement is available.
    """
    return font_pt * (96 / 72) / 3


def leader_offset(font_pt, line_width, padding=3.):
    """Native slide pixels. Include the half-stroke, reading gap and rounding."""
    if not math.isfinite(padding) or padding < 0:
        raise Invalid("padding must be finite and nonnegative")
    return max(14., math.ceil(right_end_allowance(font_pt) + line_width/2 + padding + 1.5))


def leader(nodes, key, spec, box, pair_origin=None, padding=3.):
    label, trace, spot = [nodes[tag+" "+key] for tag in ("Leader label", "Leader", "Anchor")]
    if spec is None:
        return label, trace, spot
    fields(spec, ["text", "at", "side", "level"], where="callout")
    side, level = spec["side"], spec["level"]
    if side not in ("left", "right") or type(level) not in (float, int) or not 0 <= level <= 1:
        raise Invalid("A callout needs side left or right and level in [0,1]")
    tx, ty = project(spec["at"], box)
    before = side == "left"
    if pair_origin is None:
        cx, cy, width, pt = (17 if before else 1171), 96+level*962, 252, 18.
    else:
        cx = pair_origin+(2 if before else 570)
        cy, width, pt = 129+level*515, 122, 16.
    position(label, (cx, cy-30, width, 60))
    set_text(label, spec["text"], 2, "r" if before else "l", pt=pt, low=13.)
    stroke = trace.find("p:spPr/a:ln", NS)
    stroke_px = int(stroke.get("w", "0"))/9525 if stroke is not None else 0.
    gap = leader_offset(pt, stroke_px, padding)
    u = cx+width+gap if before else cx-gap
    if (tx-u)*(1 if before else -1) < 7:
        raise Invalid(f"Move callout {key} to the other side or adjust its target.")
    bend = u+math.copysign(min(35, .42*abs(u-tx)), tx-u)
    line_path(trace, [(u, cy), (bend, cy), (tx, ty)])
    position(spot, (tx-5, ty-5, 10, 10))
    return ()


def motion(line, spec, box):
    if spec is None:
        return (line,)
    fields(spec, ["start", "end"], where="motion arrow")
    a, b = project(spec["start"], box), project(spec["end"], box)
    if math.dist(a, b) < 21:
        raise Invalid("Use a motion arrow long enough to show its direction")
    line_path(line, (a, b))
    return ()
