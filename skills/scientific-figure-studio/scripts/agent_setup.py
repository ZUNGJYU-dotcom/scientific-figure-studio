#!/usr/bin/env python3
"""Inspect or copy this complete skill into one chosen project. No global changes."""
import argparse
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import shutil
import sys
from uuid import uuid4

SOURCE=Path(__file__).resolve().parents[1]
NAME="scientific-figure-studio"
PROJECTS={
    "codex":".agents/skills", "claude":".claude/skills", "gemini":".gemini/skills",
    "opencode":".opencode/skills", "cursor":".cursor/skills", "copilot":".github/skills",
    "qwen":".qwen/skills", "qoder":".qoder/skills", "trae":".trae/skills", "openclaw":"skills"
}


def manifest(folder):
    result={}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink() or (hasattr(path,"is_junction") and path.is_junction()):
            raise ValueError("Review links in the chosen skill directory first.")
        if "__pycache__" in path.parts or path.suffix in (".pyc",".pyo"):
            continue
        if path.is_file():
            key=path.relative_to(folder)
            result[key]=hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def doctor():
    raw=(SOURCE/"SKILL.md").read_text(encoding="utf-8-sig")
    if not raw.startswith("---\n") or raw.count("\n---\n")<1:
        raise ValueError("Missing SKILL.md metadata.")
    header=raw.split("---\n",2)[1]
    if f"name: {NAME}\n" not in header or not re.search(r"^description: .{1,1024}$",header,re.M):
        raise ValueError("Check skill name and description.")
    paths=["assets/example/project.json","assets/teaching/library.json","LICENSE","START_HERE.md",
           "scripts/office_proof.ps1"]
    paths += ["scripts/"+key+".py" for key in (
        "agent_setup","paper","paper_shapes","studio","word_figure","rename_label",
        "collection","collisions","composer","drawing","evidence","flow_cell","guards",
        "mesh_check","parts","png_source","silhouette","spring_scene","student_models","surface_map")]
    paths += ["references/"+key+".md" for key in (
        "agent-guide","paper-guide","student-prompts","composition","geometry","project","provenance")]
    paths += ["assets/teaching/"+key+".png" for key in (
        "beam","beam_rest","capacitor","compressed","electrode","pillars","sandwich","sensor")]
    paths += ["assets/teaching/"+key+".hit.json" for key in ("beam","beam_rest","capacitor","compressed")]
    paths += ["assets/teaching/"+key+".pptx" for key in ("device","pair","plate","route")]
    paths += ["assets/checks/"+key+".json" for key in (
        "gauge","layers","targets-compressed","targets-exploded","targets-reference")]
    paths += ["assets/templates/"+x+".pptx" for x in
              ("wheel","atlas","taxonomy","catalog","pair","route","assembly")]
    missing=[name for name in paths if not (SOURCE/name).is_file() or not (SOURCE/name).stat().st_size]
    if missing:raise ValueError("Incomplete installation: "+", ".join(missing))
    print("Skill files present. Python "+sys.version.split()[0]+".")
    from studio import VERSION
    print(NAME, VERSION)
    print("Pillow:", "available" if importlib.util.find_spec("PIL") else "optional, absent")
    print("Blender on PATH:",bool(shutil.which("blender")))
    print("Windows PowerPoint proof:", "requires desktop PowerPoint" if os.name=="nt" else "not available on this OS")


def setup(host,project,apply=False):
    root=project.resolve(strict=True)
    if not root.is_dir():raise ValueError("Choose the project folder.")
    destination=root/PROJECTS[host]/NAME
    if destination.resolve()!=destination or destination.is_symlink():
        raise ValueError("Refusing a redirected skill destination.")
    print("Project skill:",destination)
    if destination.resolve()==SOURCE:
        print("Already installed in this project.")
        return
    if destination.is_relative_to(SOURCE):
        raise ValueError("The chosen project would create a recursive copy.")
    if not apply:
        print("Preview only. Add --apply to copy this skill.")
        return
    reference=manifest(SOURCE)
    if destination.exists():
        if destination.is_dir() and manifest(destination)==reference:
            print("Same files already present.")
            return
        raise ValueError("A different copy exists. Preserve local edits before updating.")
    destination.parent.mkdir(parents=True,exist_ok=True)
    tmp=destination.parent/(".sfs-"+uuid4().hex)
    tmp.mkdir()
    try:
        for key in reference:
            target=tmp/key
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(SOURCE/key,target)
        if manifest(tmp)!=reference:
            raise ValueError("File comparison failed.")
        if destination.exists() or destination.is_symlink():
            raise ValueError("Destination became occupied during copy.")
        tmp.rename(destination)
    except BaseException:
        shutil.rmtree(tmp,ignore_errors=True)
        raise
    print("Copied and checked",len(reference),"files. Verify discovery in your agent.")


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--agent",choices=sorted(PROJECTS))
    p.add_argument("--project",type=Path)
    p.add_argument("--apply",action="store_true")
    a=p.parse_args(argv)
    try:
        if sys.version_info<(3,10):
            raise ValueError("Install Python 3.10 or newer to run bundled helpers.")
        doctor()
        if a.agent or a.project or a.apply:
            if not a.agent or not a.project:
                raise ValueError("Use --agent and --project together.")
            setup(a.agent,a.project,a.apply)
    except (ValueError,OSError) as exc:
        print("Check failed:",exc,file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
