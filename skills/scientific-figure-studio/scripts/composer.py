"""Populate the native schematic templates."""

import copy

from drawing import area, leader, line_path, motion, place_image, project, set_text
from evidence import Invalid, clean, fields, records, reference, safe_id, source_for
from parts import NS, NOTES, SLIDE, archive, child, pack, q, read_zip, relation, relname, xml


def notes(pkg, cues, credits):
    root = xml(pkg[NOTES])
    rel = xml(pkg[relname(NOTES)])
    for record in list(rel):
        if record.get("Type", "").endswith("/hyperlink"):
            rel.remove(record)
    body = next(n.find("p:txBody", NS) for n in root.findall(".//p:sp", NS)
                if n.find(".//p:ph[@type='body']", NS) is not None)
    for para in body.findall("a:p", NS):
        body.remove(para)
    urls = {}

    def para(text, title=False, url=None):
        p = child(body, "a:p")
        if not title:
            fmt = child(p, "a:pPr", marL=228600, indent=-114300)
            child(fmt, "a:buChar", char="•")
        run = child(p, "a:r")
        child(run, "a:rPr", b=int(title))
        child(run, "a:t").text = text
        if url:
            if url not in urls:
                urls[url] = "rIdCite"+str(len(urls)+1)
                relation(rel, urls[url], "hyperlink", url, True)
            link = child(p, "a:r")
            child(child(link, "a:rPr"), "a:hlinkClick").set(q("r:id"), urls[url])
            child(link, "a:t").text = " "+url

    para("Notes", True)
    for text in cues:
        para(text)
    child(body, "a:p")
    child(body, "a:p")
    para("Sources", True)
    for key, source in credits:
        base = {k: v for k, v in source.items() if k not in ("doi", "url")}
        target = "https://doi.org/"+source["doi"] if "doi" in source else source.get("url")
        para(f'{key} [{source["kind"]}]  '+reference(base), url=target)
        if "doi" in source and source.get("url"):
            para(key+"  Additional record", url=source["url"])
    pkg[NOTES], pkg[relname(NOTES)] = pack(root), pack(rel)


LAYOUTS = ("wheel", "pair", "assembly", "route", "atlas", "catalog", "taxonomy")
REQUIRED = {"wheel": ["center", "sectors"], "pair": ["panels"],
            "assembly": ["image", "labels"], "route": ["steps"],
            "atlas": ["center", "processes", "domains", "items"],
            "catalog": ["families"],
            "taxonomy": ["classes", "topics", "key_heading", "key"]}


def fixed(values, size, what):
    if not isinstance(values, list) or len(values) != size:
        raise Invalid(f"This template needs exactly {size} entries for {what}")
    return values


def project_config(plan):
    fields(plan, ["version", "sources", "figures"], ["example"], "project")
    if type(plan["version"]) is not int or plan["version"] != 1:
        raise Invalid("Expected project version 1")
    if type(plan.get("example", False)) is not bool:
        raise Invalid("example should be a JSON boolean")
    figs = plan["figures"]
    if not isinstance(figs, list) or not figs:
        raise Invalid("Add at least one figure")
    ids = set()
    for f in figs:
        layout = f.get("layout") if isinstance(f, dict) else None
        if layout not in LAYOUTS:
            raise Invalid(f"Unknown schematic layout. Choose from {LAYOUTS}")
        fields(f, ["id", "layout", "title", "caption"]+REQUIRED[layout],
               ["note", "refs", "credit"] + (["guides"] if layout == "assembly" else []), layout)
        key = safe_id(f["id"])
        if key in ids:
            raise Invalid(f"Duplicate figure ID {key}")
        ids.add(key)
    return records(plan["sources"])


def build_figure(f, plan, sources, base, templates, padding=3.):
    layout = f["layout"]
    pkg = read_zip(templates/(layout+".pptx"))
    page = xml(pkg[SLIDE])
    title = clean(f["title"], "title", 150)
    page.find("p:cSld", NS).set("name", title)
    info = dict(id=f["id"], layout=layout, title=title, pictures=[], source_keys={})
    nodes, parents = {}, {}
    for el in page.iter():
        for kid in el:
            parents[kid] = el
        if el.tag in (q("p:sp"), q("p:pic")):
            name = el.find(".//p:cNvPr", NS).get("name")
            if name in nodes:
                raise Invalid("Duplicated template name "+name)
            nodes[name] = el
    touched, references = set(), {}

    def label(name, text, lines=1):
        set_text(nodes[name], text, lines)
        touched.add(name)

    def cite(key, role):
        item = source_for(sources, key)
        references.setdefault(key, []).append(clean(role, "source mapping", 90))
        return item

    def image(field, spec, role, rect, crop=(0, 0, 0, 0)):
        if not isinstance(spec, dict):
            raise Invalid(f"{field} requires an image record")
        if "keep_clear" in spec and layout not in ("assembly", "pair"):
            raise Invalid("keep_clear is available on pair and assembly images")
        record = cite(spec.get("source"), role)
        if spec.get("path") == "@template" and record["kind"] != "illustration":
            raise Invalid("Embedded example pictures require kind illustration")
        if record["kind"] not in {"original", "model", "illustration", "reuse", "adaptation"}:
            raise Invalid(f"{field} needs an original or explicitly cleared image source")
        return place_image(pkg, nodes[field], spec, base, plan.get("example"),
                           info["pictures"], rect, crop)

    def annotate(j, marks, box, origin=None):
        capacity = 8 if origin is None else 4
        if not isinstance(marks, list) or len(marks) > capacity:
            raise Invalid(f"Provide a list of up to {capacity} callouts per view")
        for i in range(capacity):
            mark = marks[i] if i < len(marks) else None
            if i < len(marks) and not isinstance(mark, dict):
                raise Invalid("Each supplied callout must be an object")
            drop = leader(nodes, f"{j}-{i+1}", mark, box, origin, padding)
            for node in drop:
                parents[node].remove(node)

    cues = [title, clean(f["caption"], "caption", 2200)]
    if "note" in f:
        cues.append(clean(f["note"], "note", 2200))
    if layout == "wheel":
        label("Title", title)
        image("Center", f["center"], "Center", (612, 426, 216, 254), (.12, .075, .12, .03))
        if not isinstance(f["sectors"], list) or len(f["sectors"]) != 6:
            raise Invalid("The wheel needs six sectors")
        for j, s in enumerate(f["sectors"], 1):
            fields(s, ["term", "label", "detail", "image"], where=f"sector {j}")
            label(f"Term {j}", s["term"])
            label(f"Label {j}", s["label"])
            label(f"Detail {j}", s["detail"], 2)
            image(f"Picture {j}", s["image"], s["term"], area(nodes[f"Picture {j}"]), (.04, .04, .04, .04))
    elif layout == "pair":
        if not isinstance(f["panels"], list) or len(f["panels"]) != 2:
            raise Invalid("A state pair needs two panels")
        for j, p in enumerate(f["panels"], 1):
            fields(p, ["title", "image", "labels"], ["motion"], where="state")
            label(f"Panel {j}", p["title"])
            origin = 18+(j-1)*708
            box = image(f"Picture {j}", p["image"], "ab"[j-1],
                        (origin+141, 120, 412, 542), (.14, 0, .10, 0))
            tag = f"Motion {j}"
            if tag not in nodes and "motion" in p:
                original = nodes["Motion 2"]
                arrow = copy.deepcopy(original)
                attr = arrow.find(".//p:cNvPr", NS)
                attr.set("id", str(max(int(n.get("id")) for n in page.findall(".//p:cNvPr", NS))+1))
                attr.set("name", tag)
                for ext in attr.findall("a:extLst", NS):
                    attr.remove(ext)
                parents[arrow] = parents[nodes[f"Picture {j}"]]
                parents[arrow].append(arrow)
                nodes[tag] = arrow
            if tag in nodes:
                for node in motion(nodes[tag], p.get("motion"), box):
                    parents[node].remove(node)
            annotate(j, p["labels"], box, origin)
    elif layout == "assembly":
        box = image("Picture 1", f["image"], "Assembly", (293, 43, 854, 1071))
        parent = parents[nodes["Picture 1"]]
        for item in list(parent):
            marker = item.find(".//p:cNvPr", NS)
            if marker is not None and marker.get("name", "").startswith("Registration "):
                parent.remove(item)
        guides = f.get("guides", [])
        if not isinstance(guides, list) or len(guides) > 24:
            raise Invalid("Provide up to 24 registration segments")
        for i, guide in enumerate(guides, 1):
            if not isinstance(guide, list) or len(guide) != 2:
                raise Invalid("Registration guide needs two [u,v] pairs")
            node = copy.deepcopy(nodes["Leader 1-1"])
            desc = node.find(".//p:cNvPr", NS)
            desc.set("name", "Registration "+str(i))
            desc.set("id", str(max(int(k.get("id")) for k in page.findall(".//p:cNvPr", NS))+1))
            for ext in list(desc):
                desc.remove(ext)
            line_path(node, [project(g, box) for g in guide])
            line = node.find("p:spPr/a:ln", NS)
            line.set("w", "13600")
            line.find("a:solidFill/a:srgbClr", NS).set("val", "7A9EAC")
            dash = line.find("a:prstDash", NS)
            if dash is None:
                dash = child(line, "a:prstDash")
            dash.set("val", "dash")
            parent.insert(list(parent).index(nodes["Picture 1"]), node)
        annotate(1, f["labels"], box)
    elif layout == "route":
        if not isinstance(f["steps"], list) or len(f["steps"]) != 4:
            raise Invalid("The illustrated route uses four stages")
        for i, stage in enumerate(f["steps"], 1):
            fields(stage, ["title", "detail", "image"], where="stage")
            label(f"Step {i}", stage["title"])
            label(f"Detail {i}", stage["detail"], 2)
            image(f"Picture {i}", stage["image"], stage["title"], (36+(i-1)*353, 81, 283, 283))
    elif layout == "atlas":
        label("Title", title)
        image("Center", f["center"], "Center", (627, 492, 186, 220),
              (.12, .06, .12, .041))
        for field, name, count in [("processes", "Process", 3), ("domains", "Domain", 6)]:
            for i, v in enumerate(fixed(f[field], count, field), 1):
                label(f"{name} {i}", v)
        for i, item in enumerate(fixed(f["items"], 12, "atlas items"), 1):
            fields(item, ["label", "image"], where=f"item {i}")
            label(f"Item {i}", item["label"])
            tag = f"Picture {i}"
            box = area(nodes[tag])
            image(tag, item["image"], item["label"], box,
                  (0., 0., 0., 0.))
    elif layout == "catalog":
        for j, family in enumerate(fixed(f["families"], 4, "families"), 1):
            fields(family, ["title", "items"], where="family")
            label(f"Family {j}", family["title"], 2)
            for l, item in enumerate(fixed(family["items"], 4, "family items"), 1):
                idx = 4*(j-1)+l
                fields(item, ["name", "role", "image"], where=f"item {idx}")
                label(f"Item {idx}", item["name"])
                label(f"Role {idx}", item["role"])
                tag = f"Picture {idx}"
                x, y, w, h = 229+300*(l-1)+32, 4+277*(j-1)+58, 233, 155
                crop = (0, 0, 0, 0)
                if item["image"].get("path") == "@template":
                    if idx in (1, 2, 5, 7):
                        x, w, crop = x+23.5, 186, (0, .08, 0, 1-.08-155/186)
                    else:
                        top = .132 if idx not in (11, 13, 14, 15, 16) else .212
                        crop = (0, top, 0, 1-top-155/233)
                image(tag, item["image"], item["name"], (x, y, w, h), crop)
    elif layout == "taxonomy":
        label("Title", title, 2)
        for j, text in enumerate(fixed(f["classes"], 2, "classes"), 1):
            label(f"Class {j}", text)
        for j, group in enumerate(fixed(f["topics"], 6, "topics"), 1):
            fields(group, ["title", "terms"], where=f"topic {j}")
            label(f"Topic {j}", group["title"], 2)
            for m, text in enumerate(fixed(group["terms"], 6, "terms"), 1):
                label(f"Term {j}-{m}", text)
        label("Key heading", f["key_heading"])
        for j, record in enumerate(fixed(f["key"], 4, "key"), 1):
            fields(record, ["title", "detail"], where="key entry")
            label(f"Key {j}", record["title"])
            label(f"Value {j}", record["detail"])
    extra = f.get("refs", {})
    if not isinstance(extra, dict):
        raise Invalid("refs must map role names to source IDs")
    for role, key in extra.items():
        cite(key, role)
    info["source_keys"] = references
    info["example"] = any(t.get("example") for t in info["pictures"])
    if "credit" in f:
        label("Credit", f["credit"])
    else:
        parents[nodes["Credit"]].remove(nodes["Credit"])
        touched.add("Credit")
    for name, node in nodes.items():
        if node.tag == q("p:sp") and node.find("p:txBody", NS) is not None:
            if name not in touched and not name.startswith(("Letter ", "Leader label ")):
                raise Invalid("An unbound text object remains: "+name)
    if not references:
        raise Invalid(f"Add a source in {f['id']}.refs for the terminology")
    credits = [(", ".join(parts), sources[key]) for key, parts in references.items()]
    if layout in ("atlas", "taxonomy"):
        if layout == "atlas":
            authors = "Wang et al. Nano-Micro Letters, 2023"
            doi = "10.1007/s40820-023-01013-9"
        else:
            authors = "Yuan et al. Advanced Science, 2026"
            doi = "10.1002/advs.202514499"
        credits.append(("Composition", dict(kind="layout", credit=authors, doi=doi,
                       locator="Figure 1. Adapted layout with new labels, colors and arrangement",
                       rights="Copyright the original authors. CC BY 4.0",
                       url="https://creativecommons.org/licenses/by/4.0/")))
    notes(pkg, cues, credits)
    pkg[SLIDE] = pack(page)
    core = xml(pkg["docProps/core.xml"])
    for element in core:
        if element.tag.endswith("}title"):
            element.text = title
    pkg["docProps/core.xml"] = pack(core)
    app = xml(pkg["docProps/app.xml"])
    for tag, text in (("Slides", "1"), ("Notes", "1"), ("Application", "Scientific Figure Studio"),
                      ("PresentationFormat", "Scientific schematic")):
        element = app.find("{*}"+tag)
        if element is not None:
            element.text = text
    pkg["docProps/app.xml"] = pack(app)
    return archive(pkg), info
