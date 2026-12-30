"""Conservative PowerPoint geometry check without opening Office or following URLs.

All transforms are in slide pixels (96 per inch). Text and pictures reserve
their full rectangles. Optional PowerPoint bounds only enlarge that envelope.
"""

import itertools
import math
from dataclasses import dataclass
from pathlib import Path

from drawing import right_end_allowance, width_estimate
from evidence import Invalid, clean
from parts import NS, internal, q, read_zip, relationships, xml

PIXEL = 9525
IDENTITY = (1., 0., 0., 1., 0., 0.)
MAX_FINDINGS = 250


def mul(a, b):
    """Compose affine maps a(b(point))."""
    p, q0, r, s, x, y = a
    j, k, l, m, u, v = b
    return (p*j+r*k, q0*j+s*k, p*l+r*m, q0*l+s*m, p*u+r*v+x, q0*u+s*v+y)


def xy(m, pt):
    a, b, c, d, e, f = m
    x, y = pt
    return (a*x+c*y+e, b*x+d*y+f)


def shift(x, y):
    return (1., 0., 0., 1., x, y)


def rotate(deg, sx=1., sy=1.):
    t = math.radians(deg)
    a, b = math.cos(t), math.sin(t)
    return (sx*a, sx*b, -sy*b, sy*a, 0., 0.)


def dimensions(e, off, ext):
    p, z = e.find("a:"+off, NS), e.find("a:"+ext, NS)
    if p is None or z is None:
        raise Invalid("Incomplete drawing transform")
    return tuple(int(obj.get(k))/PIXEL for obj, k in [(p, "x"), (p, "y"), (z, "cx"), (z, "cy")])


def transform(node, parent, group=False):
    x, y, w, h = dimensions(node, "off", "ext")
    sx = -1 if node.get("flipH") in ("true", "1") else 1
    sy = -1 if node.get("flipV") in ("true", "1") else 1
    rotation = int(node.get("rot", "0"))/60000
    matrix = mul(parent, mul(shift(x+w/2, y+h/2), rotate(rotation, sx, sy)))
    if group:
        a, b, dw, dh = dimensions(node, "chOff", "chExt")
        if not dw or not dh:
            raise Invalid("Degenerate group transform")
        matrix = mul(matrix, (w/dw, 0, 0, h/dh, 0, 0))
        return mul(matrix, shift(-a-dw/2, -b-dh/2)), w, h
    return mul(matrix, shift(-w/2, -h/2)), w, h


def rectangle(mat, w, h, gap=0.):
    return [xy(mat, v) for v in [(-gap, -gap), (w+gap, -gap), (w+gap, h+gap), (-gap, h+gap)]]


def edges(poly):
    return zip(poly, poly[1:]+poly[:1])


def bounds(poly):
    x, y = zip(*poly)
    return min(x), min(y), max(x), max(y)


def overlap(a, b, padding=0):
    """Separating axes for convex quadrilaterals, including rotated labels."""
    for p, r in itertools.chain(edges(a), edges(b)):
        u, v = r[1]-p[1], p[0]-r[0]
        norm = math.hypot(u, v)
        if norm < 1e-8:
            continue
        lhs = [u*x+v*y for x, y in a]
        rhs = [u*x+v*y for x, y in b]
        if max(min(lhs), min(rhs)) >= min(max(lhs), max(rhs)) + (padding-1e-5)*norm:
            return False
    return True


def turn(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def crosses(segment, other):
    a, b = segment
    c, d = other
    return turn(a, b, c)*turn(a, b, d) < -1e-7 and turn(c, d, a)*turn(c, d, b) < -1e-7


def distance_to_segment(pt, edge):
    a, b = edge
    dx, dy = b[0]-a[0], b[1]-a[1]
    den = dx*dx+dy*dy
    if den < 1e-12:
        return math.dist(pt, a)
    t = ((pt[0]-a[0])*dx+(pt[1]-a[1])*dy)/den
    t = min(1., max(0., t))
    return math.dist(pt, (a[0]+dx*t, a[1]+dy*t))


def distance(a, b):
    if crosses(a, b):
        return 0.
    return min(distance_to_segment(p, other)
               for s, other in ((a, b), (b, a)) for p in s)


def enters(edge, rect, margin=0.):
    if any(crosses(edge, other) or (margin > 0 and distance(edge, other) < margin-1e-5)
           for other in edges(rect)):
        return True
    for p in edge:
        sides = [turn(a, b, p) for a, b in edges(rect)]
        if min(sides) > 1e-6 or max(sides) < -1e-6:
            return True
    return False


def curve(points, count=20):
    for i in range(1, count+1):
        t = i/count
        level = points
        while len(level) > 1:
            level = [((1-t)*a[0]+t*b[0], (1-t)*a[1]+t*b[1])
                     for a, b in zip(level, level[1:])]
        yield level[0]


def segments(geo, mat, w, h):
    """Trace numeric freeforms. Unsupported Office formulas remain explicit."""
    for path in geo.findall("a:pathLst/a:path", NS):
        fw, fh = float(path.get("w", w*PIXEL)), float(path.get("h", h*PIXEL))
        if not fw or not fh:
            raise Invalid("Zero path length")
        last, first = None, None
        for cmd in path:
            op = cmd.tag.split("}")[-1]
            pts = [xy(mat, (w*float(k.get("x"))/fw, h*float(k.get("y"))/fh))
                   for k in cmd.findall("a:pt", NS)]
            if op == "moveTo":
                first = last = pts[0]
                continue
            if last is None:
                raise Invalid("Path without moveTo")
            if op == "close":
                pts = [first]
            elif op in ("cubicBezTo", "quadBezTo"):
                pts = list(curve([last]+pts))
            elif op != "lnTo":
                raise Invalid("Unsupported freeform segment "+op)
            for pt in pts:
                yield last, pt
                last = pt


@dataclass
class Object:
    kind: str
    uid: str
    name: str
    rect: list
    path: list
    leader: bool = False
    radius: float = 0.

    def print_id(self):
        return f"{self.name} (id {self.uid})"


def terminal_space(tbox):
    """Estimate only the local right-side overhang of right-aligned text.

    Prefer the last explicit size, then paragraph and local level defaults.
    The allowance rotates/scales with the shape. Once PowerPoint has supplied
    physical measurements, its bounds replace this estimate.
    """
    body = tbox.find("a:bodyPr", NS)
    if body is not None and body.get("vert", "horz") != "horz":
        return 0.
    default = tbox.find("a:lstStyle/a:defPPr", NS)
    extra = 0.
    for para in tbox.findall("a:p", NS):
        pp = para.find("a:pPr", NS)
        level = int(pp.get("lvl", "0")) if pp is not None else 0
        local = tbox.find(f"a:lstStyle/a:lvl{level+1}pPr", NS)
        styles = [n for n in (pp, local, default) if n is not None]
        align = next((n.get("algn") for n in styles if n.get("algn")), None)
        if align != "r":
            continue
        marks = [para.find("a:endParaRPr", NS)]
        marks.extend(run.find("a:rPr", NS) for run in reversed(list(para))
                     if run.tag in (q("a:r"), q("a:fld")))
        marks.extend(n.find("a:defRPr", NS) for n in styles)
        pt = next((int(n.get("sz"))/100 for n in marks if n is not None and n.get("sz")), 0.)
        extra = max(extra, right_end_allowance(pt))
    return extra


def collect(tree, parent, findings, warnings, page, measured, depth=0):
    if depth > 32:
        raise Invalid("Excessive group nesting")
    shapes = []
    for node in tree:
        kind = node.tag.split("}")[-1]
        if kind not in {"sp", "pic", "graphicFrame", "grpSp", "cxnSp"}:
            if kind == "AlternateContent":
                warnings.add(f"Page {page}: check fallback content in the target editor.")
            continue
        meta = node.find(".//p:cNvPr", NS)
        if meta is None or meta.get("hidden") in ("1", "true"):
            continue
        uid, name = meta.get("id", ""), meta.get("name", "Unnamed")
        if kind == "grpSp":
            tr = node.find("p:grpSpPr/a:xfrm", NS)
            new = transform(tr, parent, True)[0] if tr is not None else parent
            shapes.extend(collect(node, new, findings, warnings, page, measured, depth+1))
            continue
        sp = node.find("p:spPr", NS)
        tr = sp.find("a:xfrm", NS) if sp is not None else node.find("p:xfrm", NS)
        if tr is None:
            warnings.add(f"Page {page}: {name} inherits geometry. Inspect it in Office.")
            continue
        mat, w, h = transform(tr, parent)
        rect = rectangle(mat, w, h)
        if kind in ("pic", "graphicFrame"):
            shapes.append(Object("picture" if kind == "pic" else "object", uid, name, rect, []))
            continue
        tbox = node.find("p:txBody", NS)
        if tbox is not None and "".join(tbox.itertext()).strip():
            warp = tbox.find(".//a:prstTxWarp", NS)
            if warp is not None and warp.get("prst") not in (None, "textNoShape"):
                warnings.add(f"Page {page}: inspect curved lettering in {name}.")
                continue
            item = Object("text", uid, name, rect, [])
            bodies = tbox.find("a:bodyPr", NS)
            rows = tbox.findall("a:p", NS)
            if bodies is not None and bodies.get("wrap") == "none" and bodies.get("vert", "horz") == "horz":
                for para in rows:
                    width = 0
                    for run in para.findall("a:r", NS):
                        pr = run.find("a:rPr", NS)
                        if pr is not None:
                            size = int(pr.get("sz", "0"))/100
                            width += width_estimate(run.findtext("a:t", "", NS),
                                                    pr.get("b") in ("true", "1"))*size*4/3
                    if width > w*1.05 + 1:
                        findings.append(issue(page, "text-width", item))
                        break
            bound = measured.get((page, uid))
            if bound is None:
                overhang = terminal_space(tbox)
                if overhang:
                    item.rect = rectangle(mat, w+overhang, h)
            else:
                left, top, right, bottom = bounds(rect)
                x0, y0 = bound["left"], bound["top"]
                x1, y1 = x0+bound["width"], y0+bound["height"]
                if abs(mat[1])+abs(mat[2]) < .0001 and not bound.get("rotation"):
                    left, top = min(left, x0), min(top, y0)
                    right, bottom = max(right, x1), max(bottom, y1)
                    item.rect = rectangle(shift(left, top), right-left, bottom-top)
                elif max(left-x0, top-y0, x1-right, y1-bottom) > .5:
                    findings.append(issue(page, "rotated-text-overflow", item))
            shapes.append(item)
            continue
        if sp is None:
            continue
        path = []
        geom = sp.find("a:custGeom", NS)
        preset = sp.find("a:prstGeom", NS)
        prst = preset.get("prst") if preset is not None else ""
        if geom is not None:
            try:
                path = list(segments(geom, mat, w, h))
            except (ValueError, TypeError, IndexError):
                warnings.add(f"Page {page}: inspect unsupported path in {name}.")
        elif prst in ("line", "straightConnector1") or (kind == "cxnSp" and not prst):
            path = [(xy(mat, (0., 0.)), xy(mat, (w, h)))]
        elif prst == "ellipse":
            pts = [xy(mat, ((1+math.cos(math.tau*i/64))*w/2,
                             (1+math.sin(math.tau*i/64))*h/2)) for i in range(64)]
            path = list(edges(pts))
        elif prst in ("rect", "roundRect"):
            path = list(edges(rect))
        else:
            warnings.add(f"Page {page}: inspect preset {prst or name}.")
        leader = kind == "cxnSp" or name.lower().startswith(("leader ", "motion ", "arrow ", "connector "))
        ln = sp.find("a:ln", NS)
        radius = 0.
        if ln is not None and ln.find("a:noFill", NS) is None:
            radius = int(ln.get("w", "0"))/(2*PIXEL)
            radius *= max(math.hypot(mat[0], mat[1]), math.hypot(mat[2], mat[3]))
        shapes.append(Object("line" if leader else "edge", uid, name, rect, path, leader, radius))
    return shapes


def issue(page, code, *objs):
    return {"page": page, "code": code, "objects": [v.print_id() for v in objs],
            "boxes_px": [[round(a, 2) for a in bounds(v.rect)] for v in objs]}


def inspect_page(tree, w, h, page, padding, metrics):
    finds, warnings = [], set()
    objs = collect(tree, IDENTITY, finds, warnings, page, metrics)
    boxes = [s for s in objs if s.kind in ("picture", "text", "object")]
    marks = [s for s in objs if s.kind in ("line", "edge")]
    leaders = [s for s in marks if s.leader]
    for obj in objs:
        x, y, r, b = bounds(obj.rect)
        if x < -.25 or y < -.25 or r > w+.25 or b > h+.25:
            finds.append(issue(page, "off-canvas", obj))
    for a, b in itertools.combinations(boxes, 2):
        gutter = padding if "text" in (a.kind, b.kind) else 0.
        if overlap(a.rect, b.rect, gutter):
            code = "-".join(sorted((a.kind, b.kind), reverse=True))
            finds.append(issue(page, code, a, b))
    for item in boxes:
        if item.kind != "text":
            continue
        for obj in marks:
            clearance = obj.radius+(padding if obj.leader else 0.)
            if not overlap(item.rect, obj.rect, clearance+.01):
                continue
            if any(enters(edge, item.rect, clearance) for edge in obj.path):
                finds.append(issue(page, "line-text" if obj.leader else "edge-text", item, obj))
    for a, b in itertools.combinations(leaders, 2):
        margin = max(.1, a.radius+b.radius)
        if overlap(a.rect, b.rect, margin) and any(distance(e, f) < margin
                                                  for e in a.path for f in b.path):
            finds.append(issue(page, "crossed-leaders", a, b))
    keys = [(page, s.uid) for s in boxes if s.kind == "text"]
    if len(set(keys)) != len(keys):
        finds.append({"page": page, "code": "duplicate-text-id"})
    return finds, warnings, objs, set(keys)


def audit(path, padding=3., metrics=None, require_notes=False, silhouettes=False, figures=None):
    """Return a machine-readable list of layout candidates and package integrity errors."""
    if not math.isfinite(padding) or padding < 0:
        raise Invalid("padding must be a finite, nonnegative number of pixels")
    measured, expected = {}, set()
    ink = {"anchors": 0, "motion_arrows": 0} if silhouettes else None
    if metrics is not None:
        if not isinstance(metrics, list):
            raise Invalid("Office text metrics must be a list")
        for item in metrics:
            key = int(item["page"]), str(item["id"])
            if key in measured:
                raise Invalid("Duplicate object in Office metrics")
            for v in ("left", "top", "width", "height", "rotation"):
                if type(item[v]) not in (int, float) or not math.isfinite(item[v]):
                    raise Invalid("Non-numeric Office text measurement")
            if item["width"] < 0 or item["height"] < 0:
                raise Invalid("Negative Office text size")
            measured[key] = item
    data = read_zip(path)
    issues, warnings = [], set()
    if b"<Types" not in data["[Content_Types].xml"]:
        issues.append({"page": 0, "code": "nonstandard-content-types"})
    if "docProps/core.xml" in data:
        core = data["docProps/core.xml"]
        if b"dcterms:W3CDTF" in core and b"xmlns:dcterms=" not in core:
            issues.append({"page": 0, "code": "undeclared-date-type"})
    for key in data:
        if key.endswith(".rels"):
            owner = key.replace("_rels/", "")[:-5]
            for tag, dest, external in relationships(data, owner).values():
                if external and tag != "hyperlink":
                    warnings.add("An external object is linked. Check access before sharing.")
                if not external and dest not in data:
                    issues.append({"page": 0, "code": "broken-link", "part": key})
    pres = xml(data["ppt/presentation.xml"])
    rels = relationships(data, "ppt/presentation.xml")
    size = pres.find("p:sldSz", NS)
    width, height = (int(size.get(k))/PIXEL for k in ("cx", "cy"))
    order = pres.findall("p:sldIdLst/p:sldId", NS)
    if not order:
        raise Invalid("No slides found")
    if figures is not None and len(figures) != len(order):
        raise Invalid("The project selection must match the slide count")
    from callouts import trace
    total, zones, trios, registered, placements, paths = 0, 0, 0, 0, 0, 0
    notes_count = 0
    for i, ref in enumerate(order, 1):
        typ, part, outside = rels[ref.get(q("r:id"))]
        if typ != "slide" or outside:
            raise Invalid("Broken presentation order")
        root = xml(data[part])
        tree = root.find("p:cSld/p:spTree", NS)
        if tree is None:
            raise Invalid(f"No drawing tree on page {i}")
        note_parts = internal(data, part, "notesSlide")
        if note_parts and note_parts[0] in data:
            notes_root = xml(data[note_parts[0]])
            text = ["".join(t.itertext()).strip() for t in notes_root.findall(".//p:sp", NS)
                    if t.find(".//p:ph[@type='body']", NS) is not None]
            if any(text):
                notes_count += 1
            elif require_notes:
                issues.append({"page": i, "code": "blank-notes"})
        elif require_notes:
            issues.append({"page": i, "code": "missing-notes"})
        problems, limits, objects, ids = inspect_page(tree, width, height, i, padding, measured)
        expected.update(ids)
        total += len(objects)
        if figures is not None:
            from guards import check_regions, protected_regions
            f = figures[i-1]
            if root.find("p:cSld", NS).get("name") != clean(f["title"], "title", 150):
                raise Invalid(f"Page {i} name does not match the supplied project. Check the slide order.")
            protected = protected_regions(f)
            zones += len(protected)
            problems.extend(check_regions(tree, objects, i, protected))
            if "artwork" in f:
                from paper_check import compare
                placements += len(f["regions"])
                paths += len(f["paths"])
                problems.extend(compare(f, data, part, tree, objects, i, width, height))
        extra, count, matches = trace(tree, objects, i, figures[i-1] if figures else None)
        problems.extend(extra)
        trios += count
        registered += matches
        if silhouettes:
            from silhouette import test_art
            failures, extra = test_art(data, part, tree, objects, i, issue, ink)
            problems.extend(failures)
            limits.update(extra)
        warnings.update(limits)
        issues.extend(problems)
    if metrics is not None and set(measured) != expected:
        issues.append(dict(page=0, code="incomplete-metrics", missing=len(expected-measured.keys()),
                           unmatched=len(measured.keys()-expected)))
    measurement = "geometry-only" if metrics is None else (
        "complete" if set(measured) == expected else "incomplete")
    return dict(file=Path(path).name, ok=not issues, slides=len(order), notes=notes_count,
                text_metrics=measurement,
                labels=len(expected), measured=len(expected & measured.keys()), silhouettes=ink,
                callouts={"inspected": trios, "matched_landmarks": registered if figures is not None else None},
                sector_checks=placements if figures is not None else None,
                path_checks=paths if figures is not None else None,
                protected_zones=zones if figures is not None else None,
                objects=total, padding_px=padding, issue_count=len(issues),
                issues=issues[:MAX_FINDINGS], review=sorted(warnings)[:MAX_FINDINGS])
