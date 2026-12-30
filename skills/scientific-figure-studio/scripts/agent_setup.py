#!/usr/bin/env python3
"""Inspect or copy this skill into one chosen project. No global changes."""

import argparse
import hashlib
import importlib.util
import json
import subprocess
import tempfile
import os
from pathlib import Path
import re
import shutil
import sys
from uuid import uuid4

SOURCE = Path(__file__).resolve().parents[1]
NAME = "scientific-figure-studio"
PROJECTS = {
    "codex": ".agents/skills",
    "claude": ".claude/skills",
    "gemini": ".gemini/skills",
    "opencode": ".opencode/skills",
    "cursor": ".cursor/skills",
    "copilot": ".github/skills",
    "qwen": ".qwen/skills",
    "qoder": ".qoder/skills",
    "trae": ".trae/skills",
    "openclaw": "skills",
}


# Digests of sorted path -> SHA-256 maps from the published, unmodified release ZIPs.
# These identify known upgrade inputs, not the identity of the distributor.
PREVIOUS = {
    "1.0.0": "68e56c30d4af455cf94fa0bdfa5e49e226ab383ea867736f5303818417b8ba6e",
    "1.1.0": "10cd010ea30dcd3c85fb20d3cff2b80bbfcf5fc7dd58849d45dc38ea7646c6cd",
    "1.2.0": "af18139471c7957a0a1cc91432430e3651306560e808fa222c4de74fb673ad39",
    "1.3.0": "8a78a9e43c37272aab57bea8ecb236d1f95d89e93b4a0fd31b6f6219c514a5d4",
}


def bundle_id(files):
    tree = {key.as_posix(): value for key, value in files.items()}
    return hashlib.sha256(json.dumps(tree, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def manifest(folder):
    result = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink() or path.resolve() != path.absolute():
            raise ValueError("Review links in the chosen skill directory first.")
        if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
            continue
        if path.is_file():
            key = path.relative_to(folder)
            result[key] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def doctor():
    raw = (SOURCE / "SKILL.md").read_text(encoding="utf-8-sig")
    if not raw.startswith("---\n") or raw.count("\n---\n") < 1:
        raise ValueError("Missing SKILL.md metadata.")
    header = raw.split("---\n", 2)[1]
    if f"name: {NAME}\n" not in header or not re.search(r"^description: .{1,1024}$", header, re.M):
        raise ValueError("Check skill name and description.")
    reference = payload()
    print("Skill files present:", len(reference), "files. Python " + sys.version.split()[0] + ".")
    from studio import VERSION

    print(NAME, VERSION)
    print("Pillow:", "available" if importlib.util.find_spec("PIL") else "optional, absent")
    print("Blender on PATH:", bool(shutil.which("blender")))
    print(
        "Windows PowerPoint proof:",
        "requires desktop PowerPoint" if os.name == "nt" else "not available on this OS",
    )


def release_paths():
    """Only these files may be installed or shipped. Exclude local projects and user drafts."""
    paths = [
        "SKILL.md",
        "agents/openai.yaml",
        "assets/example/project.json",
        "assets/teaching/library.json",
        "LICENSE",
        "START_HERE.md",
        "scripts/office_proof.ps1",
    ]
    paths += [
        "scripts/" + key + ".py"
        for key in (
            "agent_setup",
            "start",
            "topic_media",
            "paper",
            "paper_shapes",
            "studio",
            "word_figure",
            "rename_label",
            "callouts",
            "fiber_models",
            "paper_check",
            "radial",
            "revisions",
            "collection",
            "collisions",
            "composer",
            "drawing",
            "evidence",
            "flow_cell",
            "guards",
            "mesh_check",
            "parts",
            "png_source",
            "silhouette",
            "spring_scene",
            "student_models",
            "surface_map",
        )
    ]
    paths += [
        "references/" + key + ".md"
        for key in (
            "agent-guide",
            "updates",
            "paper-guide",
            "student-prompts",
            "composition",
            "geometry",
            "project",
            "provenance",
            "radial-guide",
        )
    ]
    paths += [
        "assets/teaching/" + key + ".png"
        for key in (
            "beam",
            "beam_rest",
            "capacitor",
            "compressed",
            "electrode",
            "pillars",
            "sandwich",
            "sensor",
        )
    ]
    paths += [
        "assets/teaching/" + key + ".hit.json" for key in ("beam", "beam_rest", "capacitor", "compressed")
    ]
    paths += ["assets/teaching/" + key + ".pptx" for key in ("device", "pair", "plate", "route")]
    paths += [
        "assets/checks/" + key + ".json"
        for key in ("gauge", "layers", "targets-compressed", "targets-exploded", "targets-reference")
    ]
    paths += [
        "assets/templates/" + x + ".pptx"
        for x in ("wheel", "atlas", "taxonomy", "catalog", "pair", "route", "assembly")
    ]
    paths += [
        "assets/optics/" + key + ".png"
        for key in (
            "pad_rest",
            "pad_pressed",
            "round_tip",
            "flat_tip",
            "rails",
            "backing",
            "straight",
            "hairpin",
            "one_core",
            "two_cores",
            "led",
            "lens",
            "diode",
            "amplifier",
        )
    ]
    paths += ["assets/optics/" + key + ".pptx" for key in ("taiji", "orbit")]
    paths += [
        "references/field-guide.md",
        "scripts/field_models.py",
        "scripts/gallery.py",
        "assets/studies/research-figures.pptx",
        "assets/studies/views.json",
        "assets/studies/segments.json",
    ]
    paths += [
        "scripts/studies/" + key + ".py"
        for key in ("__init__", "catalog", "common", "earth", "life", "materials", "robot", "transport")
    ]
    return sorted(Path(k) for k in paths)


def payload(folder=None):
    folder = (SOURCE if folder is None else folder).absolute()
    from start import MARKER, local_version, starter

    if (folder / MARKER).exists() or (folder / MARKER).is_symlink():
        seed = starter(folder)
        if seed.index.version != local_version(folder) or set(seed.index.files) != {
            key.as_posix() for key in release_paths()
        }:
            raise ValueError("Delivery and manifest do not match.")
        return {**{Path(k): seed.index.files[k][1] for k in seed.paths}, Path(MARKER): seed.index.sha}
    entries = {}
    missing = []
    for key in release_paths():
        f = folder / key
        if f.is_symlink() or f.resolve() != f:
            raise ValueError("Inspect redirected file before installing: " + str(key))
        if not f.is_file() or not f.stat().st_size:
            missing.append(str(key))
            continue
        entries[key] = hashlib.sha256(f.read_bytes()).hexdigest()
    if missing:
        raise ValueError("Incomplete installation: " + ", ".join(missing))
    return entries


def setup(host, project, apply=False, upgrade=False):
    root = project.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Choose the project folder.")
    destination = root / PROJECTS[host] / NAME
    if destination.resolve() != destination or destination.is_symlink():
        raise ValueError("Refusing a redirected skill destination.")
    print("Project skill:", destination)
    if destination == SOURCE:
        print(
            "Already running this project copy. To upgrade, run the new package from outside the destination."
        )
        return destination
    if destination.is_relative_to(SOURCE) or SOURCE.is_relative_to(destination):
        raise ValueError("Separate the installation source and target before copying.")
    reference = payload()
    previous = None
    if destination.exists():
        if not destination.is_dir():
            raise ValueError("The destination is not a folder.")
        previous = manifest(destination)
        if previous == reference:
            print("Same files already present.")
            return destination
        if not upgrade:
            raise ValueError(
                "A different copy exists. Use --upgrade to preview an update of a known release."
            )
        stamp = bundle_id(previous)
        version = next((k for k, v in PREVIOUS.items() if v == stamp), None)
        if not version and Path("CHANNEL.json") in reference:
            from start import MARKER, read_index

            release = read_index(SOURCE / MARKER)
            if previous == {Path(k): v[1] for k, v in release.files.items()}:
                version = release.version
        if not version:
            raise ValueError(
                "Local changes, extra files or an unknown version. No files replaced. "
                "Review this folder and keep your work separate from the update."
            )
        print("Unmodified release:", version)
    elif upgrade:
        raise ValueError("No previous project installation. Omit --upgrade for a first install.")
    if not apply:
        print("Preview only. Add --apply to copy this skill.")
        return None

    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.parent.resolve() != destination.parent:
        raise ValueError("The project path changed.")
    tmp = destination.parent / (".sfs-" + uuid4().hex)
    tmp.mkdir()
    backup = None
    try:
        for key in reference:
            target = tmp / key
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(SOURCE / key, target)
        if manifest(tmp) != reference:
            raise ValueError("File comparison failed.")
        if previous is not None:
            archive = root / ".sfs-backups"
            if archive.resolve() != archive or archive.is_symlink():
                raise ValueError("Choose a project with an ordinary backup location.")
            archive.mkdir(exist_ok=True)
            backup = archive / (NAME + "-v" + version + "-" + uuid4().hex[:10])
            if (
                destination.resolve() != destination
                or backup.exists()
                or backup.is_symlink()
                or backup.resolve().parent != archive
                or manifest(destination) != previous
            ):
                raise ValueError("The installation changed during copying. No files replaced.")
            destination.rename(backup)
            print("Old files preserved in:", backup)
        try:
            if destination.exists() or destination.is_symlink() or destination.resolve() != destination:
                raise ValueError("Destination changed during copy.")
            if backup is not None and manifest(backup) != previous:
                raise ValueError("The old files changed during upgrade.")
            tmp.rename(destination)
        except BaseException:
            if (
                backup is not None
                and not destination.exists()
                and not destination.is_symlink()
                and destination.resolve() == destination
            ):
                backup.rename(destination)
                print("Restored the original folder.")
            raise
    finally:
        if tmp.is_dir() and not tmp.is_symlink() and tmp.resolve() == tmp:
            shutil.rmtree(tmp)
    if backup is not None and Path("CHANNEL.json") in reference:
        from start import EXPECTED, reason, reuse_gallery

        try:
            if reuse_gallery(destination, backup):
                print("Reused the verified gallery from the previous installation.")
        except EXPECTED as exc:
            print("Existing gallery is still in the backup.", reason(exc), file=sys.stderr)
    print("Copied and checked", len(reference), "files. Reload skills and verify discovery in your agent.")
    return destination


def self_test(folder):
    """Test the chosen copy rather than the scripts next to the installer."""
    from parts import read_zip

    with tempfile.TemporaryDirectory(prefix="figure-check-") as t:
        work = Path(t)
        p = folder / "scripts"

        def run(tool, *args):
            result = subprocess.run(
                [sys.executable, "-B", "-S", str(p / tool), *args],
                cwd=work,
                env=dict(os.environ, SFS_OFFLINE="1"),
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=90,
            )
            if result.returncode:
                raise ValueError((result.stderr or result.stdout)[-600:])
            return result.stdout

        run("paper.py", "demo", "--kind", "taiji", "--out", "examples")
        built = work / "examples/taiji/figure.pptx"
        if read_zip(built) != read_zip(folder / "assets/optics/taiji.pptx"):
            raise ValueError("Rebuilt example differs from the packaged slide. Check version and files.")
        output = json.loads(
            run(
                "studio.py",
                "check",
                built,
                "--strict",
                "--require-notes",
                "--project",
                built.with_name("figure.json"),
            )
        )
        if not output.get("accepted") or output.get("slides") != 1:
            raise ValueError("Example preflight failed.")
        print("Self-test passed. Rebuilt and checked a presentation with the Python standard library.")
        print("This checks file generation, not agent discovery, PowerPoint rendering or Blender.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=sorted(PROJECTS))
    parser.add_argument("--project", type=Path)
    parser.add_argument("--apply", action="store_true", help="Write into the chosen project")
    parser.add_argument(
        "--upgrade", action="store_true", help="Back up and update an unchanged earlier release"
    )
    parser.add_argument(
        "--self-test", action="store_true", help="Build a temporary paper figure and verify it"
    )
    parser.add_argument(
        "--activate",
        action="store_true",
        help="Install a delivery entry or back up and migrate a known project copy",
    )
    parser.add_argument("--offline", action="store_true", help="Do not check GitHub during installation")
    a = parser.parse_args(argv)
    try:
        if sys.version_info < (3, 10):
            raise ValueError("Install Python 3.10 or newer to run bundled helpers.")
        from start import MARKER, resolve

        doctor()
        selected = SOURCE
        if a.activate:
            if not (SOURCE / MARKER).is_file() or not a.agent or not a.project or a.apply or a.upgrade:
                raise ValueError("Use --activate with a delivery ZIP, --agent and --project only.")
            a.apply = True
            a.upgrade = (a.project / PROJECTS[a.agent] / NAME).exists()
        if a.agent or a.project or a.apply or a.upgrade:
            if not a.agent or not a.project:
                raise ValueError("Use --agent and --project together.")
            selected = setup(a.agent, a.project, a.apply, a.upgrade)
        if a.apply and selected and (selected / MARKER).is_file():
            choice = resolve(selected, offline=a.offline)
            print("Active release:", json.dumps(choice, ensure_ascii=True))
            selected = Path(choice["skill_root"])
        if a.self_test:
            if selected is None:
                print("Preview only. The self-test will run on this source folder.")
            self_test(selected or SOURCE)
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print("Check failed:", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    raise SystemExit(main())
