"""Combine Studio's freshly built, single-slide figures without flattening them."""

import hashlib
from xml.etree import ElementTree as ET

from evidence import Invalid
from parts import NS, SLIDE, NOTES, archive, child, override, pack, q, read_zip, relation, relname, resolve, xml

PRES = "ppt/presentation.xml"


def canvas(pres):
    size = pres.find("p:sldSz", NS)
    return int(size.get("cx")), int(size.get("cy"))


def collect(files):
    """Only for this package's shared-master templates, never arbitrary PPTX imports."""
    if not files:
        raise Invalid("Empty collection")
    base = read_zip(files[0])
    pres = xml(base[PRES])
    rootlinks = xml(base[relname(PRES)])
    types = xml(base["[Content_Types].xml"])
    ids = pres.find("p:sldIdLst", NS)
    ids.clear()
    for rel in list(rootlinks):
        if rel.get("Type", "").endswith("/slide"):
            rootlinks.remove(rel)
    keep = {k: v for k, v in base.items() if not k.startswith(
        ("ppt/slides/", "ppt/media/", "ppt/notesSlides/"))}
    for entry in list(types):
        if entry.get("PartName", "").startswith(("/ppt/slides/", "/ppt/media/", "/ppt/notesSlides/")):
            types.remove(entry)
    if not any(e.get("Extension") == "png" for e in types):
        types.insert(0, ET.Element(q("ct:Default"), Extension="png", ContentType="image/png"))
    dimensions = [canvas(xml(read_zip(f)[PRES])) for f in files]
    ww, hh = map(max, zip(*dimensions))
    pres.find("p:sldSz", NS).attrib.update(cx=str(ww), cy=str(hh))
    for index, (filename, (w, h)) in enumerate(zip(files, dimensions), 1):
        data = read_zip(filename)
        sl, notes = xml(data[SLIDE]), xml(data[NOTES])
        page = f"ppt/slides/slide{index}.xml"
        annotation = f"ppt/notesSlides/notesSlide{index}.xml"
        rid = "rIdPlate"+str(index)
        child(ids, "p:sldId", id=255+index).set(q("r:id"), rid)
        relation(rootlinks, rid, "slide", "/"+page)
        override(types, page, "presentationml.slide+xml")
        override(types, annotation, "presentationml.notesSlide+xml")
        # Translate only top-level transforms. Native children retain local coordinates.
        for shape in sl.find("p:cSld/p:spTree", NS):
            if shape.tag not in (q("p:grpSp"), q("p:sp"), q("p:pic"), q("p:cxnSp")):
                continue
            xfrm = shape.find("p:grpSpPr/a:xfrm", NS) if shape.tag == q("p:grpSp") else shape.find("p:spPr/a:xfrm", NS)
            off = xfrm.find("a:off", NS)
            off.attrib.update(x=str(int(off.get("x"))+(ww-w)//2),
                              y=str(int(off.get("y"))+(hh-h)//2))
        link = xml(data[relname(SLIDE)])
        for r in link:
            kind = r.get("Type").rsplit("/", 1)[-1]
            if kind == "image":
                blob = data[resolve(SLIDE, r.get("Target"))]
                name = "ppt/media/"+hashlib.sha256(blob).hexdigest()[:32]+".png"
                keep[name] = blob
                r.set("Target", "/"+name)
            elif kind == "notesSlide":
                r.set("Target", "/"+annotation)
            elif kind != "slideLayout":
                raise Invalid(f"Unexpected template relation {kind}")
        back = xml(data[relname(NOTES)])
        for rel in back:
            if rel.get("Type").endswith("/slide"):
                rel.set("Target", "/"+page)
        for number in notes.findall(".//a:fld[@type='slidenum']/a:t", NS):
            number.text = str(index)
        keep[page], keep[relname(page)] = pack(sl), pack(link)
        keep[annotation], keep[relname(annotation)] = pack(notes), pack(back)
    keep["[Content_Types].xml"] = pack(types)
    keep[PRES], keep[relname(PRES)] = pack(pres), pack(rootlinks)
    app = xml(keep["docProps/app.xml"])
    for tag in ("Slides", "Notes"):
        val = app.find("{*}"+tag)
        if val is not None:
            val.text = str(len(files))
    keep["docProps/app.xml"] = pack(app)
    dc = xml(keep["docProps/core.xml"])
    dc.find("{*}title").text = "Scientific schematics"
    keep["docProps/core.xml"] = pack(dc)
    return archive(keep)
