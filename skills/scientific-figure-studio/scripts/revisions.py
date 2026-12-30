"""Revise a single paper figure from its source plan without overwriting the draft."""

import re

from drawing import visible_text
from evidence import Invalid, fingerprint, read_json
import radial


def fields_for_revision(plan):
    """Only yield visible editorial text, never references, asset keys or coordinates."""
    kind = plan["kind"]
    if plan.get("heading"):
        yield "heading", plan, "title"
    if plan.get("legend"):
        yield "legend", plan, "legend"
    if kind == "device":
        for i, row in enumerate(plan.get("labels", []), 1):
            yield f"label {i}", row, "text"
    elif kind in radial.KINDS:
        for i, row in enumerate(plan["center"], 1):
            yield f"center {i}", row, "title"
        for i, _ in enumerate(plan.get("bands", []), 1):
            yield f"band {i}", plan["bands"], i - 1
        for i, group in enumerate(plan["sectors"], 1):
            yield f"sector {i}", group, "title"
            for j, row in enumerate(group["items"], 1):
                yield f"sector {i} item {j}", row, "title"
    else:
        for i, row in enumerate(plan["panels"], 1):
            yield f"panel {i}", row, "title"
            if "detail" in row:
                yield f"panel {i} detail", row, "detail"


def rename_fields(plan, edits):
    choices = list(fields_for_revision(plan))
    changes = []
    for old, new in edits:
        targets = [(name, obj, field) for name, obj, field in choices if obj[field] == old]
        if len(targets) != 1:
            ids = ", ".join(name for name, _, _ in targets) or "no matching field"
            raise Invalid(
                f"Expected one visible label matching {old!r}. Found {ids}. "
                "Edit the intended field in a copy of the plan and use build."
            )
        role, obj, field = targets[0]
        if any(entry[0] == role for entry in changes):
            raise Invalid("Each field may be changed once per revision.")
        changes.append((role, obj, field, old, visible_text(new, role)))
    # Resolve all original names first. Swaps must not depend on argument order.
    for role, obj, field, old, new in changes:
        obj[field] = new
    return [dict(field=role, before=old, after=new) for role, _, _, old, new in changes]


def revise(path, args):
    if path.is_dir():
        path = path / "figure.json"
    if path.suffix.lower() != ".json":
        raise Invalid(
            "Give a figure.json or its containing directory. Use rename_label.py for a PPTX alone."
        )
    plan = read_json(path)
    if not isinstance(plan, dict) or "kind" not in plan:
        raise Invalid("Use a paper.py single-figure plan.")
    changes = dict(plan_sha256=fingerprint(path))
    ledger = path.with_name("report.json")
    if path.name == "figure.json" and ledger.is_file():
        old = read_json(ledger)
        if not isinstance(old, dict) or old.get("kind") != plan["kind"] or not old.get("sha256"):
            raise Invalid("The source plan and build report disagree. Inspect the project before revision.")
        checks = old.get("files", {})
        changed = []
        assets = [key for key in checks if re.fullmatch(r"artwork-\d{2}\.png", key)]
        for name in ("figure.pptx", "figure.svg", "caption.txt", "figure.json", *assets):
            before = old["sha256"] if name == "figure.pptx" else checks.get(name)
            part = path.with_name(name)
            if before and (not part.is_file() or part.is_symlink() or fingerprint(part) != before):
                changed.append(name)
        if changed:
            raise Invalid(
                f"Changes or missing files since the last build: {', '.join(changed)}. "
                "Reconcile manual edits in a copied source folder, then use build."
            )
        changes["previous_pptx_sha256"] = old["sha256"]
    changes["labels"] = rename_fields(plan, args.rename or [])
    keys = (
        "width_mm",
        "font_pt",
        "preset",
        "palette",
        "key",
        "flow",
        "caption",
        "caption_zh",
        "source_note",
        "heading",
        "legend",
    )
    changes["options"] = [k for k in keys if getattr(args, k, None) is not None]
    if not changes["options"] and not changes["labels"]:
        raise Invalid("Request a label, size, flow, caption or palette change.")
    changes["review"] = []
    if changes["labels"]:
        for key in ("caption", "caption_zh"):
            if plan.get(key) and getattr(args, key, None) is None:
                changes["review"].append(key)
    return plan, changes
