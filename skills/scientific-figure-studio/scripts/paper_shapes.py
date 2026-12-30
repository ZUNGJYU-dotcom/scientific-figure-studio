"""Shared physical drawing for paper.py. Writes native Office parts and static SVG."""

import base64
from contextlib import contextmanager
import math
from pathlib import Path
from xml.etree import ElementTree as ET

from composer import notes
from drawing import lines_for, visible_text, width_estimate
from evidence import Invalid
from parts import NS, SLIDE, archive, child, pack, q, read_zip, relation, relname, xml

UNIT = 72 / 25.4  # points per millimeter
SV = "http://www.w3.org/2000/svg"
XL = "http://www.w3.org/1999/xlink"
ET.register_namespace("svg", SV)
ET.register_namespace("xlink", XL)


def emu(points):
    return str(round(points * 12700))


def paint(owner, color):
    if color:
        child(child(owner, "a:solidFill"), "a:srgbClr", val=color)
    else:
        child(owner, "a:noFill")


def border(owner, color="", weight=0):
    line = child(owner, "a:ln", w=emu(weight), cap="rnd")
    paint(line, color)
    if color:
        child(line, "a:prstDash", val="solid")
        child(line, "a:round")


def preset(owner, shape):
    child(child(owner, "a:prstGeom", prst=shape), "a:avLst")


def paragraph(container, text, size, color, align, bold):
    para = child(container, "a:p")
    pp = child(para, "a:pPr", algn=align, marL=0, marR=0, indent=0)
    child(child(pp, "a:lnSpc"), "a:spcPts", val=round(size * 125))
    for name in ["a:spcBef", "a:spcAft"]:
        child(child(pp, name), "a:spcPts", val=0)
    child(pp, "a:buNone")
    run = child(para, "a:r")
    props = child(run, "a:rPr", sz=round(size * 100), lang="en-US", b=int(bold))
    paint(props, color)
    for k in ("a:latin", "a:ea"):
        child(props, k, typeface="Arial")
    child(run, "a:t").text = text
    child(para, "a:endParaRPr", sz=round(size * 100))


def wrap(text, size, width, bold=False, limit=2):
    text = visible_text(text, "figure lettering")
    lines = lines_for(text, (width - 1) / size, bold)
    if len(lines) > limit or any(width_estimate(ln, bold) * size > width - 0.2 for ln in lines):
        raise Invalid(f"Shorten '{text}' or use a wider figure. Check the caption for detail.")
    return lines


class Page:
    """Re-use the shipped layout master, discarding every old slide object and bitmap."""

    def __init__(self, title, width, height, colors, weight):
        self.data = read_zip(Path(__file__).resolve().parents[1] / "assets/templates/pair.pptx")
        self.title = title
        self.width = width
        self.height = max(height, 73)
        if self.height > 2100:
            raise Invalid("Design is too tall. Use fewer panels or a different size.")
        self.ink, self.accent, self.light, self.gray = colors
        self.weight = weight
        self.svg = ET.Element(
            "{" + SV + "}svg",
            {
                "width": f"{width / UNIT:.3f}mm",
                "height": f"{self.height / UNIT:.3f}mm",
                "viewBox": f"0 0 {width:.4f} {self.height:.4f}",
                "font-family": "Arial, Helvetica, sans-serif",
            },
        )
        self.element("title").text = self.title
        self.element("rect", x=0, y=0, width=width, height=self.height, fill="white")
        self.pix = []
        self.frames = []
        self.key = 1
        self.slide = xml(self.data[SLIDE])
        self.slide.find("p:cSld", NS).set("name", title)
        self.tree = self.slide.find("p:cSld/p:spTree", NS)
        for shape in list(self.tree):
            if shape.tag not in (q("p:nvGrpSpPr"), q("p:grpSpPr")):
                self.tree.remove(shape)
        self.links = xml(self.data[relname(SLIDE)])
        for link in list(self.links):
            if link.get("Type").endswith("/image"):
                self.links.remove(link)
        for k in list(self.data):
            if k.startswith("ppt/media/"):
                del self.data[k]
        pres = xml(self.data["ppt/presentation.xml"])
        pres.find("p:sldSz", NS).attrib.update(cx=emu(width), cy=emu(self.height))
        self.data["ppt/presentation.xml"] = pack(pres)
        core = xml(self.data["docProps/core.xml"])
        core.find("{*}title").text = title
        self.data["docProps/core.xml"] = pack(core)

    def element(self, tag, **attrs):
        return ET.SubElement(
            self.svg, "{" + SV + "}" + tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()}
        )

    def shape(self, role, box, ispic=False, desc=""):
        self.key += 1
        node = child(self.tree, "p:pic" if ispic else "p:sp")
        nv = child(node, "p:nvPicPr" if ispic else "p:nvSpPr")
        p = child(nv, "p:cNvPr", id=self.key, name=role)
        if ispic:
            p.set("descr", desc)
            child(child(nv, "p:cNvPicPr"), "a:picLocks", noChangeAspect=1)
        else:
            child(nv, "p:cNvSpPr")
        child(nv, "p:nvPr")
        props = child(node, "p:spPr")
        tr = child(props, "a:xfrm")
        x, y, w, h = box
        child(tr, "a:off", x=emu(x), y=emu(y))
        child(tr, "a:ext", cx=max(1, int(emu(w))), cy=max(1, int(emu(h))))
        return node, props

    def image(self, record, box, role, detail=None):
        x, y, w, h = box
        png, iw, ih, alt = record
        left, top, right, bottom = detail if detail is not None else (0.0, 0.0, 1.0, 1.0)
        vw, vh = iw * (right - left), ih * (bottom - top)
        factor = min(w / vw, h / vh)
        xx, yy = x + (w - vw * factor) / 2, y + (h - vh * factor) / 2
        w, h = vw * factor, vh * factor
        new = (xx, yy, w, h)
        self.frames.append(new)
        node, pr = self.shape(role, new, True, alt)
        imgpath = f"ppt/media/paper-{self.key}.png"
        rid = f"rIdPicture{self.key}"
        relation(self.links, rid, "image", "/" + imgpath)
        self.data[imgpath] = png
        blip = ET.Element(q("p:blipFill"))
        child(blip, "a:blip").set(q("r:embed"), rid)
        if detail is not None:
            child(
                blip,
                "a:srcRect",
                l=round(left * 100000),
                t=round(top * 100000),
                r=round((1 - right) * 100000),
                b=round((1 - bottom) * 100000),
            )
        child(child(blip, "a:stretch"), "a:fillRect")
        node.insert(1, blip)
        preset(pr, "rect")
        if detail is None:
            e = self.element("image", x=xx, y=yy, width=w, height=h, preserveAspectRatio="none")
        else:
            view = self.element(
                "svg",
                x=xx,
                y=yy,
                width=w,
                height=h,
                overflow="hidden",
                viewBox=f"{left * iw:.4f} {top * ih:.4f} {vw:.4f} {vh:.4f}",
            )
            e = ET.SubElement(view, "{" + SV + "}image", x="0", y="0", width=str(iw), height=str(ih))
        e.set("{" + XL + "}href", "data:image/png;base64," + base64.b64encode(png).decode("ascii"))
        ET.SubElement(e, "{" + SV + "}title").text = alt
        self.pix.append(dict(role=role, px=[iw, ih], width_mm=round(w / UNIT, 2), ppi=round(72 / factor)))
        if detail is not None:
            self.pix[-1].update(detail_box=detail, visible_px=[round(vw), round(vh)])
        return new

    def label(
        self, role, text, x, cy, width, pt, bold=False, color=None, align="ctr", limit=2, rotation=0.0
    ):
        pt = round(pt * 2) / 2
        lines = wrap(text, pt, width, bold, limit)
        h = len(lines) * pt * 1.25
        color = color or self.ink
        node, sp = self.shape(role, (x, cy - h / 2, width, h))
        if rotation:
            sp.find("a:xfrm", NS).set("rot", str(round(rotation * 60000)))
        preset(sp, "rect")
        paint(sp, "")
        border(sp)
        node.find("p:nvSpPr/p:cNvSpPr", NS).set("txBox", "1")
        tx = child(node, "p:txBody")
        child(
            child(tx, "a:bodyPr", wrap="none", lIns=0, tIns=0, rIns=0, bIns=0, anchor="ctr"), "a:noAutofit"
        )
        child(tx, "a:lstStyle")
        for i, line in enumerate(lines):
            paragraph(tx, line, pt, color, align, bold)
            anchor = x + {"ctr": 0.5, "l": 0, "r": 1}[align] * width
            t = self.element(
                "text",
                x=anchor,
                y=cy - h / 2 + (i + 0.5) * pt * 1.25 + 0.342 * pt,
                font_size=pt,
                font_weight=700 if bold else 400,
                fill="#" + color,
                text_anchor={"ctr": "middle", "l": "start", "r": "end"}[align],
            )
            if rotation:
                t.set("transform", f"rotate({rotation:.6f} {x + width / 2:.6f} {cy:.6f})")
            t.text = line
        return h

    @contextmanager
    def group(self, role):
        """Group the just-drawn children, preserving slide coordinates in both files."""
        from collisions import IDENTITY, PIXEL, rectangle, transform

        first, begin = len(self.tree), len(self.svg)
        yield
        children = list(self.tree)[first:]
        if not children:
            return
        self.key += 1
        branch = ET.Element(q("p:grpSp"))
        nv = child(branch, "p:nvGrpSpPr")
        child(nv, "p:cNvPr", id=self.key, name=role)
        child(nv, "p:cNvGrpSpPr")
        child(nv, "p:nvPr")
        xf = child(child(branch, "p:grpSpPr"), "a:xfrm")
        corners = []
        for node in children:
            tr = node.find("p:spPr/a:xfrm", NS)
            if tr is None:
                tr = node.find("p:grpSpPr/a:xfrm", NS)
            mat, w, h = transform(tr, IDENTITY)
            corners.extend(rectangle(mat, w, h))
            self.tree.remove(node)
            branch.append(node)
        xx, yy = zip(*corners)
        ox, oy = round(min(xx) * PIXEL), round(min(yy) * PIXEL)
        w, h = max(1, round(max(xx) * PIXEL) - ox), max(1, round(max(yy) * PIXEL) - oy)
        for pre in ("", "ch"):
            child(xf, "a:" + ("chOff" if pre else "off"), x=ox, y=oy)
            child(xf, "a:" + ("chExt" if pre else "ext"), cx=w, cy=h)
        self.tree.append(branch)
        items = list(self.svg)[begin:]
        group = self.element("g", id="group-" + str(self.key), aria_label=role)
        for item in items:
            self.svg.remove(item)
            group.append(item)

    def curve_fill(self, role, commands, color):
        """A closed editable path made of lines and cubic arcs in PowerPoint and SVG."""
        coords = [point for _, points in commands for point in points]
        xx, yy = zip(*coords)
        x, y = min(xx), min(yy)
        width, height = max(xx) - x, max(yy) - y
        _, sp = self.shape(role, (x, y, width, height))
        g = child(sp, "a:custGeom")
        for key in ("avLst", "gdLst", "ahLst", "cxnLst"):
            child(g, "a:" + key)
        child(g, "a:rect", l="l", t="t", r="r", b="b")
        path = child(child(g, "a:pathLst"), "a:path", w=emu(width), h=emu(height), fill="norm", stroke="0")
        parts = []
        for op, pts in commands:
            tag = {"M": "moveTo", "L": "lnTo", "C": "cubicBezTo"}[op]
            element = child(path, "a:" + tag)
            parts.append(op)
            for u, v in pts:
                child(element, "a:pt", x=emu(u - x), y=emu(v - y))
                parts.append(f"{u:.5f},{v:.5f}")
        child(path, "a:close")
        paint(sp, color)
        border(sp)
        self.element("path", d=" ".join(parts) + " Z", fill="#" + color)

    def dot(self, role, x, y, r, fill, stroke, weight):
        _, sp = self.shape(role, (x - r, y - r, 2 * r, 2 * r))
        preset(sp, "ellipse")
        paint(sp, fill)
        border(sp, stroke, weight)
        self.element("circle", cx=x, cy=y, r=r, fill="#" + fill, stroke="#" + stroke, stroke_width=weight)

    def path(self, role, pts, color, weight, closed=False):
        xs, ys = zip(*pts)
        x, y = min(xs), min(ys)
        w, h = max(xs) - x, max(ys) - y
        _, sp = self.shape(role, (x, y, w, h))
        g = child(sp, "a:custGeom")
        for tag in ("avLst", "gdLst", "ahLst", "cxnLst"):
            child(g, "a:" + tag)
        child(g, "a:rect", l="l", t="t", r="r", b="b")
        p = child(
            child(g, "a:pathLst"),
            "a:path",
            w=max(1, int(emu(w))),
            h=max(1, int(emu(h))),
            fill="norm" if closed else "none",
            stroke=int(not closed),
        )
        for i, (u, v) in enumerate(pts):
            child(child(p, "a:lnTo" if i else "a:moveTo"), "a:pt", x=emu(u - x), y=emu(v - y))
        if closed:
            child(p, "a:close")
        paint(sp, color if closed else "")
        border(sp, "" if closed else color, 0 if closed else weight)
        self.element(
            "polygon" if closed else "polyline",
            points=" ".join(f"{u:.4f},{v:.4f}" for u, v in pts),
            fill="#" + color if closed else "none",
            stroke="none" if closed else "#" + color,
            stroke_width=weight,
            stroke_linecap="round",
            stroke_linejoin="round",
        )

    def arrow(self, a, b, f, color=None, role=None, weight=None, head=True):
        length = math.dist(a, b)
        if length < 3:
            raise Invalid("Too little room for an arrow. Use fewer stages per line.")
        u, v = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        r = min(f * 0.66, length * 0.39)
        x, y = b[0] - u * r, b[1] - v * r
        col = color or self.accent
        self.path(
            (role + " shaft") if role else "Direction",
            [a, (x, y) if head else b],
            col,
            weight if weight is not None else self.weight * 1.25,
        )
        if head:
            self.path(
                (role + " tip") if role else "Arrowhead",
                [b, (x - v * r * 0.48, y + u * r * 0.48), (x + v * r * 0.48, y - u * r * 0.48)],
                col,
                0,
                True,
            )

    def frame(self, title, foot, f):
        """Add optional native figure text without rescaling the scientific content."""
        width = self.width
        left = 0.033 * width
        usable = width - 2 * left
        fs = round(f * 2.65) / 2
        foot_pt = round(f * 2) / 2
        top = len(wrap(title, fs, usable, True)) * fs * 1.25 + 1.45 * f if title else 0
        end = len(wrap(foot, foot_pt, usable)) * foot_pt * 1.25 + 1.4 * f if foot else 0
        self.height += top + end
        if self.height > 2100:
            raise Invalid("Shorten this figure or split it into separate plates.")
        pres = xml(self.data["ppt/presentation.xml"])
        pres.find("p:sldSz", NS).set("cy", emu(self.height))
        self.data["ppt/presentation.xml"] = pack(pres)
        self.svg.set("height", f"{self.height / UNIT:.3f}mm")
        self.svg.set("viewBox", f"0 0 {width:.4f} {self.height:.4f}")
        background = self.svg.find("{" + SV + "}rect")
        background.set("height", str(self.height))
        if top:
            for node in self.tree:
                if node.tag not in (q("p:sp"), q("p:pic"), q("p:grpSp")):
                    continue
                off = node.find("./*/a:xfrm/a:off", NS)
                if off is None:
                    raise Invalid("A translated drawing cannot omit the shape position.")
                off.set("y", str(int(off.get("y")) + int(emu(top))))
            items = list(self.svg)[2:]
            group = self.element("g", transform=f"translate(0,{top:.6f})")
            for item in items:
                self.svg.remove(item)
                group.append(item)
            self.label("Figure heading", title, left, top / 2 + 0.19 * f, usable, fs, True, align="l")
        if end:
            self.label(
                "Figure key",
                foot,
                left,
                self.height - end / 2 - 0.12 * f,
                usable,
                foot_pt,
                False,
                self.gray,
                "l",
            )

    def save(self, directory, captions, sources):
        notes(self.data, [self.title] + captions, sources)
        self.data[SLIDE] = pack(self.slide)
        self.data[relname(SLIDE)] = pack(self.links)
        (directory / "figure.pptx").write_bytes(archive(self.data))
        (directory / "figure.svg").write_bytes(
            ET.tostring(self.svg, encoding="utf-8", xml_declaration=True)
        )
        (directory / "caption.txt").write_text("\n".join(captions or [self.title]) + "\n", encoding="utf8")
