"""Trace each named callout from its label through the leader to the source image."""

from collections import defaultdict
import math
import re

from evidence import Invalid, clean
from guards import area_of_interest
from parts import NS
from silhouette import uv

ROLE = re.compile(r"(Leader label|Leader|Anchor) ([1-9]\d*)-([1-9]\d*)$")
TRIO = ("Leader label", "Leader", "Anchor")


def names_in_plan(figure):
    """Return the slots whose count and label text are governed by the project."""
    if not figure:
        return None
    if figure["layout"] == "assembly" and "labels" in figure:
        groups = [figure["labels"]]
    elif figure["layout"] == "pair":
        groups = [panel["labels"] for panel in figure["panels"]]
    else:
        return None
    return {f"{i}-{j}": label for i, group in enumerate(groups, 1) for j, label in enumerate(group, 1)}


def label_text(node):
    body = node.find("p:txBody", NS)
    if body is None:
        return ""
    lines = ["".join(t.text or "" for t in para.findall(".//a:t", NS)) for para in body.findall("a:p", NS)]
    return " ".join(" ".join(lines).split())


def center_and_radius(marker):
    rect = marker.rect
    center = tuple(sum(coord) / 4 for coord in zip(*rect))
    radius = max(math.dist(rect[0], pt) for pt in (rect[1], rect[3])) / 2
    return center, radius + marker.radius


def trace(tree, objects, page, figure=None):
    """Check Studio's numbered callouts. Ignore generic user art with unrelated names."""
    from collisions import distance_to_segment, edges, issue

    expected = names_in_plan(figure)
    groups = defaultdict(lambda: defaultdict(list))
    pics = defaultdict(list)
    for o in objects:
        if o.kind == "picture":
            pics[o.name].append(o)
        match = ROLE.fullmatch(o.name)
        if match:
            role, slot, mark = match.groups()
            groups[slot + "-" + mark][role].append(o)
    if not groups and not expected:
        return [], 0, 0
    lookup = {}
    for node in tree.iter():
        if node.tag.split("}")[-1] not in ("sp", "pic", "cxnSp"):
            continue
        meta = node.find(".//p:cNvPr", NS)
        if meta is not None:
            lookup[meta.get("id")] = node

    failures = []
    count = matched = 0
    anchors = []
    for tag in sorted(set(groups) | set(expected or {})):
        roles = groups[tag]
        mistakes = [role + " " + tag for role in TRIO if len(roles[role]) != 1]
        if mistakes:
            failures.append(
                dict(
                    page=page,
                    code="incomplete-callout",
                    objects=mistakes,
                    detail="Expected one visible object for each name.",
                )
            )
            continue
        label, leader, dot = [roles[role][0] for role in TRIO]
        if (
            label.kind != "text"
            or leader.kind != "line"
            or not leader.path
            or dot.kind != "edge"
            or not dot.path
        ):
            failures.append(issue(page, "invalid-callout", label, leader, dot))
            continue
        slot = "Picture " + tag.split("-")[0]
        if len(pics[slot]) != 1:
            failures.append(dict(issue(page, "callout-picture", dot), expected=slot))
            continue
        picture = pics[slot][0]
        center, radius = center_and_radius(dot)
        anchors.append((dot, center, radius, leader))
        count += 1
        # The legacy fixed layouts and paper.py use opposite path directions.
        endpoints = (leader.path[0][0], leader.path[-1][-1])
        tip, tail = sorted(endpoints, key=lambda p: math.dist(center, p))
        gap = math.dist(center, tip)
        if gap > max(0.6, leader.radius):
            failures.append(dict(issue(page, "disconnected-anchor", dot, leader), gap_px=round(gap, 3)))
        if any(math.dist(a[1], b[0]) > 0.25 for a, b in zip(leader.path, leader.path[1:])):
            failures.append(issue(page, "broken-leader", leader))
        # A hand edit can leave a non-overlapping label on an entirely different row.
        side, level = uv(label.rect, tail)
        tail_gap = min(distance_to_segment(tail, edge) for edge in edges(label.rect))
        if not -0.06 <= level <= 1.06 or tail_gap > max(18.0, 4.5 * radius):
            failures.append(
                dict(issue(page, "disconnected-label", label, leader), gap_px=round(tail_gap, 3))
            )
        px, py = uv(picture.rect, center)
        if not (0 <= px <= 1 and 0 <= py <= 1):
            failures.append(issue(page, "anchor-outside-picture", dot, picture))
        if expected is None:
            continue
        if tag not in expected:
            failures.append(issue(page, "unexpected-callout", label, dot))
            continue
        mark = expected[tag]
        target = " ".join(clean(mark["text"], "callout text", 850).split())
        actual = label_text(lookup[label.uid])
        if actual != target:
            failures.append(
                dict(issue(page, "callout-text-mismatch", label), expected=target, actual=actual)
            )
        x, y = mark["at"]
        try:
            planned = area_of_interest(lookup[picture.uid], picture, (x, y, x, y))[0]
        except Invalid:
            failures.append(issue(page, "landmark-cropped", dot, picture))
            continue
        drift = math.dist(center, planned)
        if drift > 0.75:
            failures.append(
                dict(
                    issue(page, "anchor-drift", dot, picture),
                    offset_px=round(drift, 3),
                    expected_px=[round(v, 3) for v in planned],
                )
            )
        elif actual == target:
            matched += 1
    for i, (dot, center, radius, leader) in enumerate(anchors):
        for other, point, size, trace_line in anchors[:i]:
            if math.dist(center, point) < radius + size - 0.01:
                failures.append(issue(page, "overlapping-anchors", dot, other))
            for shape, at, rad, line in ((dot, center, radius, trace_line), (other, point, size, leader)):
                if any(distance_to_segment(at, seg) < rad + line.radius - 0.01 for seg in line.path):
                    failures.append(issue(page, "leader-through-anchor", line, shape))
    return failures, count, matched
