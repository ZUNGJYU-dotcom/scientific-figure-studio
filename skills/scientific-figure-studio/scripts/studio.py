#!/usr/bin/env python3
"""Local-only CLI for editable, English-labelled scientific schematics."""

import argparse
import json
import os
import sys
import shutil
from uuid import uuid4
import zipfile
from pathlib import Path
from xml.etree.ElementTree import ParseError

from collection import collect
from collisions import audit
from composer import LAYOUTS, build_figure, project_config
from evidence import Invalid, fingerprint, library_index, read_json
from guards import project_for_check

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "assets" / "templates"
EXAMPLE = ROOT / "assets" / "example" / "project.json"
VERSION = "1.0.0"


def serial(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)+"\n"


def write_new(file, text):
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def untouched(path):
    if path.exists() or path.is_symlink():
        raise Invalid(f"Destination already exists: {path}. Choose a new name.")


def checked_output(dst, callback):
    """Never leave a partly built project in the requested location."""
    dst = Path(os.path.abspath(dst))
    untouched(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    # Inherit the project's access rules. On Windows, children of a private
    # TemporaryDirectory can stay owner-only after the final rename.
    work = dst.parent / (".studio-" + uuid4().hex)
    work.mkdir()
    try:
        result = callback(work)
        untouched(dst)
        work.rename(dst)
        return result
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise


def selection(plan, layouts):
    if not layouts:
        return plan
    selected = [f for f in plan["figures"] if f["layout"] in layouts]
    if not selected:
        raise Invalid("No requested layout in the project")
    return {**plan, "figures": selected}


def init_project(dst, layouts):
    def create(path):
        plan = selection(read_json(EXAMPLE), layouts)
        project_config(plan)
        (path/"art").mkdir()
        write_new(path/"project.json", serial(plan))
        return len(plan["figures"])
    return checked_output(dst, create)


def build(plan_path, out, layouts=None, bundle=False, padding=3., silhouettes=False):
    plan = selection(read_json(plan_path), layouts)
    sources = project_config(plan)
    directory = plan_path.resolve().parent

    def generate(tmp):
        log = dict(studio=VERSION, project_sha256=fingerprint(plan_path), figures=[])
        files = []
        for figure in plan["figures"]:
            try:
                data, info = build_figure(figure, plan, sources, directory, TEMPLATES)
                dst = tmp/(figure["id"]+".pptx")
                if bundle and dst.name == "collection.pptx":
                    raise Invalid("The ID collection is reserved when using --collection")
                dst.write_bytes(data)
                validation = audit(dst, padding=padding, require_notes=True,
                                   silhouettes=silhouettes, figures=[figure])
                if validation["issues"] or validation["review"]:
                    raise Invalid("Geometry or structure needs review\n"+serial(validation))
                files.append(dst)
                info.update(pptx=dst.name, sha256=fingerprint(dst), audit=validation)
                log["figures"].append(info)
            except Invalid as exc:
                raise Invalid(figure["id"]+": "+str(exc)) from exc
        if bundle:
            plate = tmp/"collection.pptx"
            plate.write_bytes(collect(files))
            result = audit(plate, padding=padding, require_notes=True,
                           silhouettes=silhouettes, figures=plan["figures"])
            if result["issues"] or result["review"] or result["slides"] != len(files):
                raise Invalid("Collection needs review\n"+serial(result))
            log["collection"] = dict(sha256=fingerprint(plate), audit=result)
        write_new(tmp/"manifest.json", serial(log))
        return log
    return checked_output(out, generate)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="command", required=True)
    for mode, text in [("demo", "Build the shipped examples"),
                       ("init", "Copy a starter project into a new directory"),
                       ("build", "Build a local JSON project")]:
        cmd = sub.add_parser(mode, help=text)
        if mode == "build":
            cmd.add_argument("project", type=Path)
        cmd.add_argument("--out", required=True, type=Path, help="New output directory")
        cmd.add_argument("--layout", choices=LAYOUTS, action="append", help="Repeat to select more layouts")
        if mode != "init":
            cmd.add_argument("--collection", action="store_true", help="Also center all plates in one PPTX")
            cmd.add_argument("--padding", type=float, default=3, help="Minimum text gutter in slide pixels")
            cmd.add_argument("--silhouettes", action="store_true", help="Check anchors and motion against PNG alpha (Pillow)")
    cmd = sub.add_parser("check", help="Check existing PPTX geometry without editing")
    cmd.add_argument("file", type=Path)
    cmd.add_argument("--padding", type=float, default=3.)
    cmd.add_argument("--metrics", type=Path, help="Optional metrics.json from office_proof.ps1")
    cmd.add_argument("--project", type=Path, help="Check protected regions against the corresponding project")
    cmd.add_argument("--require-notes", action="store_true")
    cmd.add_argument("--silhouettes", action="store_true", help="Check anchors and motion against PNG alpha (Pillow)")
    cmd.add_argument("--out", type=Path, help="Also write a new JSON report")
    cmd.add_argument("--strict", action="store_true", help="Also stop on unsupported geometry")
    cmd = sub.add_parser("sources", help="Index a local CSL JSON or Zotero JSON export by DOI")
    cmd.add_argument("file", type=Path)
    cmd.add_argument("--out", type=Path, required=True, help="New JSON file")
    return p


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = parser().parse_args(argv)
    try:
        if args.command == "init":
            n = init_project(args.out, args.layout)
            print(f"Created {args.out/'project.json'} with {n} schematic(s).")
        elif args.command == "sources":
            result = library_index(args.file)
            write_new(args.out, serial(result))
            print(f"{len(result['items'])} DOI records, {result['skipped']} skipped, "
                  f"{result['duplicates']} duplicates. Verify before citing.")
        elif args.command == "check":
            metrics = None
            if args.metrics:
                report = read_json(args.metrics)
                if report.get("unit") != "px96":
                    raise Invalid("Export slide pixel metrics with office_proof.ps1")
                if report["sha256"].casefold() != fingerprint(args.file):
                    raise Invalid("Metrics belong to another version. Re-export them.")
                metrics = report["text"]
            figures = None
            if args.project:
                plan = read_json(args.project)
                project_config(plan)
                figures = project_for_check(args.file, plan)
            result = audit(args.file, args.padding, metrics, args.require_notes, args.silhouettes, figures)
            if args.metrics and report.get("pages") != result["slides"]:
                raise Invalid("Metrics do not cover this slide count")
            if args.out:
                write_new(args.out, serial(result))
            print(serial(result), end="")
            return int(not result["ok"] or (args.strict and bool(result["review"])))
        else:
            path = EXAMPLE if args.command == "demo" else args.project
            result = build(path, args.out, args.layout, args.collection, args.padding, args.silhouettes)
            print(f"Built {len(result['figures'])} schematic(s) in {args.out}.")
            print("Inspect the rendered figures and verify all leaders and source credits.")
    except (ValueError, TypeError, KeyError, IndexError, OSError, AttributeError, OverflowError,
            ParseError, zipfile.BadZipFile) as exc:
        print("Studio stopped: "+str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
