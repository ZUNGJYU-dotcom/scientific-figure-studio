#!/usr/bin/env python3
"""Open a teaching topic as standalone, revisable paper.py figures. Uses local gallery assets once available."""

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    from start import forward_if_delivery

    forward_if_delivery(__file__)

import argparse
import hashlib
from pathlib import Path
import zipfile
from xml.etree import ElementTree as ET

from collection import collect
from collisions import audit
from evidence import Invalid, fingerprint, read_json, local
from paper import build_one
from parts import read_zip
from png_source import picture_png
from studies.catalog import CASES, TOPICS, LEGENDS, citation
from studio import checked_output, serial, VERSION

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "assets/studies"
ATLAS = "research-figures.pptx"
FIELDS = tuple(dict.fromkeys(case["field"] for case in TOPICS.values()))


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def view_names(subject):
    module, main, states, _, _ = CASES[subject]
    return [main, *states]


def load_renders(directory, subjects):
    """Only select the named files. Never include Blender project paths or EXIF."""
    catalog = {}
    media = {}
    for key in subjects:
        common = None
        for v, name in enumerate(view_names(key)):
            tag = key + "-" + name
            f = local(directory, tag + ".json")
            meta = read_json(f)
            if meta["view"] != name or meta["scene"] != key:
                raise Invalid(f"Wrong source for {tag}")
            spec = meta["geometry"]
            checks = meta["checks"]
            if spec and not spec["ok"]:
                raise Invalid("Correct the supplied geometry for " + tag)
            if not checks and not spec:
                raise Invalid("No geometry checks recorded for " + tag)
            image, size = picture_png(local(directory, tag + ".png"))
            if tuple(meta.get("size", size)) != size or meta.get("png_sha256") != digest(image):
                raise Invalid("The render does not match its landmark record: " + tag)
            if v == 1:
                common = meta["projection"]
            if v > 1 and meta["projection"] != common:
                raise Invalid("Use the same camera across comparison states: " + key)
            points = spec["targets"] if spec else []
            if len(points) != len(meta["labels"]):
                raise Invalid("Not all named landmarks were checked")
            for label, point in zip(meta["labels"], points):
                if (
                    label["text"] != point["name"]
                    or label["at"] != point["at"]
                    or point["first_hit"] not in point["expected"]
                    or point["issues"]
                ):
                    raise Invalid("Unverified callout in " + tag)
            sha = digest(image)
            catalog[tag] = dict(
                sha256=sha,
                size=size,
                labels=meta["labels"],
                arrows=meta["arrows"],
                projection=meta["projection"],
                pairs=spec["checks"] if spec else [],
                landmarks=points,
                conditions=checks,
            )
            media[sha] = image
    return catalog, media


def reference_plan(key, record, catalog, comparison):
    views = view_names(key)
    titles = record["labels"]
    if len(titles) != len(views) - 1:
        raise Invalid("Check the teaching example count.")
    title, caption, translation = record["comparison" if comparison else "structure"]
    kind = "device" if not comparison else ("pair" if len(titles) == 2 else "plate")
    d = dict(
        kind=kind,
        title=title,
        preset="double",
        heading=True,
        font_pt=10,
        caption=caption,
        caption_zh=translation,
        palette=record["palette"],
        sources={},
        refs=list(record["refs"]),
        panels=[],
    )
    if not comparison:
        d["halo"] = True
    if comparison and key == "arm":
        d["detail_box"] = [0.549, 0.563, 0.909, 0.977]
    if comparison and key == "axon":
        d["columns"] = 1
    if len(titles) > 2 and comparison:
        d["columns"] = len(titles)
    if key in LEGENDS and comparison == (key != "heatpipe"):
        d["legend"] = LEGENDS[key]
    for ref in record["refs"]:
        d["sources"][ref] = citation(ref)
    for index, name in enumerate(views[1:] if comparison else views[:1]):
        tag = key + "-" + name
        meta = catalog[tag]
        source = "view" + str(index + 1)
        d["sources"][source] = dict(
            kind="illustration",
            credit="Scientific Figure Studio. Original Blender teaching model",
            locator="field_models.py, " + tag,
            rights="MIT. Schematic proportions. No experimental data or clinical measurements",
        )
        label = titles[index] if comparison else title
        panel = dict(
            title=label, image=tag + ".png", source=source, alt=label + " (" + record["name"] + ")"
        )
        if meta["arrows"]:
            panel["arrows"] = meta["arrows"]
        d["panels"].append(panel)
        if not comparison:
            d["labels"] = meta["labels"]
    return d


def compose(directory, subjects, catalog, media, combo, save_index=False):
    folder = directory / "figures"
    staging = directory / "inputs"
    staging.mkdir()
    paths = []
    reports = []
    for key in subjects:
        for name in view_names(key):
            tag = key + "-" + name
            spec = catalog[tag]
            blob = media[spec["sha256"]]
            if digest(blob) != spec["sha256"]:
                raise Invalid("Wrong embedded illustration: " + tag)
            (staging / (tag + ".png")).write_bytes(blob)
        record = TOPICS[key]
        for compare in (False, True):
            job = key + ("-comparison" if compare else "-structure")
            plan = reference_plan(key, record, catalog, compare)
            out = folder / job
            out.mkdir(parents=True)
            try:
                result = build_one(plan, staging, out)
            except (Invalid, ValueError) as exc:
                raise Invalid(job + ": " + str(exc)) from exc
            paths.append(out / "figure.pptx")
            item = dict(
                subject=key,
                field=record["field"],
                file=f"figures/{job}/figure.pptx",
                title=plan["title"],
                sha256=result["sha256"],
                checks=result["preflight"],
            )
            reports.append(item)
    # Stage contains newly written copies only. Output folders hold their own numbered art.
    for key in subjects:
        for name in view_names(key):
            (staging / (key + "-" + name + ".png")).unlink()
    staging.rmdir()
    if combo:
        target = directory / ATLAS
        target.write_bytes(collect(paths))
        audit_result = audit(target, require_notes=True)
        if not audit_result["ok"] or audit_result["review"] or audit_result["slides"] != len(paths):
            raise Invalid("Combined presentation needs review: " + serial(audit_result))
    if save_index:
        (directory / "views.json").write_bytes(
            serial(dict(version=VERSION, views=catalog, deck_sha256=fingerprint(directory / ATLAS))).encode(
                "utf8"
            )
        )
    (directory / "manifest.json").write_bytes(serial(dict(version=VERSION, figures=reports)).encode("utf8"))
    return reports


def installed(directory, subjects, combo):
    spec = read_json(LIBRARY / "views.json")
    src = LIBRARY / ATLAS
    if spec["version"] != VERSION:
        raise Invalid("Check the version of the gallery index.")
    needed = {spec["views"][key + "-" + name]["sha256"] for key in subjects for name in view_names(key)}
    if src.is_file():
        if spec["deck_sha256"] != fingerprint(src):
            raise Invalid("The gallery and its index differ. Check the complete installation.")
        stored = read_zip(src)
        files = {sha: stored["ppt/media/" + sha[:32] + ".png"] for sha in needed}
    else:
        from topic_media import media

        files = media(ROOT, VERSION, spec["deck_sha256"], needed)
    return compose(directory, subjects, spec["views"], files, combo)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="List included illustration topics")
    for mode in ("build", "pack"):
        op = commands.add_parser(
            mode,
            help="Rebuild teaching figures"
            if mode == "build"
            else "Build from a fresh field_models.py render directory",
        )
        if mode == "pack":
            op.add_argument("renders", type=Path)
        op.add_argument("--out", type=Path, required=True)
        choose = op.add_mutually_exclusive_group()
        choose.add_argument("--subjects", nargs="+", choices=list(TOPICS))
        choose.add_argument("--field", choices=FIELDS, type=str.capitalize)
        if mode == "build":
            op.add_argument("--collection", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            for k, record in TOPICS.items():
                print(f"{record['field']:12s}  {k:13s}  {record['name']}")
            return 0
        selected = list(
            dict.fromkeys(
                args.subjects
                or [k for k, v in TOPICS.items() if not args.field or v["field"] == args.field]
            )
        )

        def job(dest):
            if args.command == "pack":
                catalog, media = load_renders(args.renders, selected)
                return compose(dest, selected, catalog, media, True, True)
            return installed(dest, selected, args.collection)

        result = checked_output(args.out, job)
        print("Prepared", len(result), "independent schematics in", args.out)
        print("Open individual figure.json files for revisions. Check final-size lettering and sources.")
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
        RuntimeError,
        ET.ParseError,
        zipfile.BadZipFile,
    ) as exc:
        print("Gallery stopped:", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
