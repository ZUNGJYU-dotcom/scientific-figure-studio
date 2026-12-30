#!/usr/bin/env python3
"""CLI for editable, English-labelled scientific schematics."""

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    from start import forward_if_delivery

    forward_if_delivery(__file__)

import argparse
import json
import os
import shutil
import subprocess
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
VERSION = "1.4.0"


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
                data, info = build_figure(figure, plan, sources, directory, TEMPLATES, padding)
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


def run_office(file, folder, width, skip_pdf):
    """Explicit, read-only PowerPoint proof. Never launched by build or check."""
    untouched(folder)
    if not 300 <= width <= 6000:
        raise Invalid("Proof width must be between 300 and 6000 pixels")
    if os.name != "nt":
        raise Invalid("Use proof on Windows with desktop PowerPoint, or inspect in your editor.")
    # Prefer PowerShell 7 from a configured absolute PATH entry, excluding
    # the working directory. Respect each host's normal script policy.
    candidates = []
    for name in os.get_exec_path():
        parent = Path(name)
        if (parent.is_absolute() and not parent.drive.startswith("\\\\")
                and parent != Path.cwd() and parent != ROOT/"scripts"):
            candidates.append(parent/"pwsh.exe")
    candidates.append(Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe")
    shell = next((p for p in candidates if p.is_file()), None)
    if shell is None:
        raise Invalid("PowerShell is unavailable. Export a visual proof in your editor.")
    source = file.resolve(strict=True)
    if source.suffix.lower() != ".pptx" or not source.is_file():
        raise Invalid("Choose a trusted, local .pptx presentation.")
    cmd = [str(shell), "-NoProfile", "-NonInteractive", "-File",
           str(ROOT/"scripts/office_proof.ps1"), "-InputFile", str(source),
           "-OutputFolder", str(folder.resolve()), "-Width", str(width)]
    if skip_pdf:
        cmd.append("-SkipPdf")
    try:
        task = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=sys.stderr,timeout=600,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired as exc:
        raise Invalid("Office proof timed out. Inspect PowerPoint for dialogs. "
                      "Do not use partial output as a proof.") from exc
    if task.returncode or not (folder/"metrics.json").is_file():
        raise Invalid("PowerPoint did not finish the proof. Review the error and use a fresh folder.")


def verify(args):
    """Check a file with saved measurements, or export and check in one pass."""
    live = args.command == "proof"
    file = args.file
    figures = None
    if args.project:
        plan = read_json(args.project)
        if isinstance(plan, dict) and "kind" in plan:
            from paper import render, check_demo_marks
            from paper_check import specification
            page, _, _, _ = render(plan, args.project.resolve().parent)
            check_demo_marks(plan)
            figures = [specification(plan, page)]
        else:
            project_config(plan)
            figures = project_for_check(file, plan)
    if live:
        run_office(file, args.out, args.width, args.skip_pdf)
    metric_file = args.out/"metrics.json" if live else args.metrics
    output = args.out/"report.json" if live else args.out
    report, metrics = None, None
    if metric_file:
        report = read_json(metric_file)
        if report.get("unit") != "px96" or not isinstance(report.get("text"), list):
            raise Invalid("Use the full slide pixel measurements from office_proof.ps1")
        if report["sha256"].casefold() != fingerprint(file):
            raise Invalid("Metrics belong to another version. Re-export them.")
        metrics = report["text"]
    result = audit(file, args.padding, metrics, args.require_notes, args.silhouettes, figures)
    if report is not None:
        if report.get("pages") != result["slides"]:
            raise Invalid("Metrics do not cover this slide count")
        if report["sha256"].casefold() != fingerprint(file):
            raise Invalid("The input changed during inspection. Re-export the proof.")
        result["sha256"] = report["sha256"].lower()
    if live:
        pages = [args.out/f"page-{idx:03d}.png" for idx in range(1, result["slides"]+1)]
        if not args.skip_pdf:
            pages.append(args.out/"proof.pdf")
        if any(not p.is_file() or p.stat().st_size == 0 for p in pages):
            raise Invalid("Missing proof output. Inspect the partial export and use a new folder.")
        result['proof_files'] = {p.name: fingerprint(p) for p in pages}
    strict = live or args.strict
    result["accepted"] = result["ok"] and not (strict and result["review"])
    if output:
        write_new(output, serial(result))
    print(serial(result), end="")
    return int(not result["accepted"])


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
    for name, help_text in [("check", "Check PPTX geometry without starting Office"),
                            ("proof", "Export in Windows PowerPoint and strictly check measured text")]:
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("file", type=Path)
        cmd.add_argument("--padding", type=float, default=3.)
        cmd.add_argument("--project", type=Path, help="Check callouts, protected regions and matching project.json or figure.json")
        cmd.add_argument("--require-notes", action="store_true")
        cmd.add_argument("--silhouettes", action="store_true", help="Check named marks on PNG alpha with Pillow")
        if name == "check":
            cmd.add_argument("--metrics", type=Path, help="Optional metrics.json from office_proof.ps1")
            cmd.add_argument("--out", type=Path, help="Also write a new JSON report")
            cmd.add_argument("--strict", action="store_true", help="Also stop on unsupported geometry")
        else:
            cmd.add_argument("--out", type=Path, required=True, help="New directory for proofs and reports")
            cmd.add_argument("--width", type=int, default=1800, help="Export width in pixels")
            cmd.add_argument("--skip-pdf", action="store_true", help="Export PNGs and reports only")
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
        elif args.command in ("check", "proof"):
            return verify(args)
        else:
            path = EXAMPLE if args.command == "demo" else args.project
            result = build(path, args.out, args.layout, args.collection, args.padding, args.silhouettes)
            print(f"Built {len(result['figures'])} schematic(s) in {args.out}.")
            print("Geometry checked. Measure in PowerPoint with proof, then inspect the rendered figures and credits.")
    except (ValueError, TypeError, KeyError, IndexError, OSError, AttributeError, OverflowError,
            ParseError, zipfile.BadZipFile) as exc:
        print("Studio stopped: "+str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
