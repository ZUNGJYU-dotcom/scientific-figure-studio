"""Project-defined regions that must stay free of callout ink."""

from drawing import project
from evidence import Invalid, clean, fields
from parts import NS


def protected_regions(figure):
    """Map picture names to normalized rectangles in the original, uncropped art."""
    slots = []
    if figure["layout"] == "assembly":
        slots.append(figure["image"])
    elif figure["layout"] == "pair":
        slots = [panel["image"] for panel in figure["panels"]]
    result = []
    for index, image in enumerate(slots, 1):
        regions = image.get("keep_clear", [])
        if not isinstance(regions, list) or len(regions) > 40:
            raise Invalid("keep_clear needs a list of up to 40 named zones")
        for region in regions:
            fields(region, ["name", "box"], where="keep_clear region")
            name = clean(region["name"], "region name", 80)
            box = region["box"]
            if not isinstance(box, list) or len(box) != 4:
                raise Invalid("A keep_clear box needs [left, top, right, bottom]")
            x, y = project(box[:2], (0, 0, 1, 1))
            r, b = project(box[2:], (0, 0, 1, 1))
            if r <= x or b <= y:
                raise Invalid("A keep_clear box must have positive width and height")
            result.append(dict(picture=f"Picture {index}", name=name, box=box))
    return result


def project_for_check(file, plan):
    figures = plan["figures"]
    if file.stem == "collection" and len(figures) > 1:
        return figures
    selected = [f for f in figures if f["id"] == file.stem]
    if len(selected) == 1:
        return selected
    layout = [f for f in figures if f["layout"] == file.stem]
    # A renamed collection is matched by slide count and ordered page titles.
    return layout if len(layout) == 1 else figures


def area_of_interest(node, picture, box):
    crop = node.find("p:blipFill/a:srcRect", NS)
    left, top, right_crop, bottom_crop = [int(crop.get(k, "0"))/100000 if crop is not None else 0.
                  for k in "ltrb"]
    if min(left, top, right_crop, bottom_crop) < 0 or left+right_crop >= 1 or top+bottom_crop >= 1:
        raise Invalid("Check picture cropping before testing protected regions")
    x0, y0, x1, y1 = box
    origin, right, _, bottom = picture.rect

    def mapped(x, y):
        u, v = (x-left)/(1-left-right_crop), (y-top)/(1-top-bottom_crop)
        if not 0 <= u <= 1 or not 0 <= v <= 1:
            raise Invalid("A protected feature is cropped. Reframe it or update the project.")
        return tuple(a+(c-a)*u+(d-a)*v for a, c, d in zip(origin, right, bottom))
    return [mapped(x0, y0), mapped(x1, y0), mapped(x1, y1), mapped(x0, y1)]


def check_regions(tree, objects, page, regions):
    from collisions import Object, enters, issue, overlap

    images = {node.find("p:nvPicPr/p:cNvPr", NS).get("id"): node
              for node in tree.findall(".//p:pic", NS) if node.find("p:nvPicPr/p:cNvPr", NS) is not None}
    problems = []
    for region in regions:
        selected = [s for s in objects if s.kind == "picture" and s.name == region["picture"]]
        if len(selected) != 1:
            raise Invalid(f"Missing or duplicate target {region['picture']} on page {page}")
        pic = selected[0]
        target = area_of_interest(images[pic.uid], pic, region["box"])
        feature = Object("region", pic.uid, region["name"], target, [])
        for item in objects:
            if item.kind == "text" or item.name.startswith("Anchor "):
                hit = overlap(target, item.rect, item.radius)
            elif item.leader or item.name.startswith(("Registration ","Path ")):
                hit = any(enters(line, target, item.radius+1) for line in item.path)
            else:
                continue
            if hit:
                problems.append(issue(page, "protected-feature", feature, item))
    return problems
