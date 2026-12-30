#!/usr/bin/env python3
"""Build or verify the public manifest. The reusable starter is opt-in, not rebuilt for routine releases."""

import argparse
import json
from pathlib import Path
import sys
import struct
import zipfile

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skills/scientific-figure-studio"
INDEX = REPO / "updates/stable.json"
ZIP = REPO / "delivery/scientific-figure-studio.zip"
sys.path.insert(0, str(SKILL / "scripts"))

import agent_setup
import start
import topic_media


def picture_index():
    """Locate the exact compressed PNG byte ranges without recompressing the original slides."""
    deck = SKILL / start.DECK
    spec = start.unpack((SKILL / topic_media.VIEWS).read_bytes())
    table = {}
    with deck.open("rb") as raw, zipfile.ZipFile(deck) as z:
        for view in spec["views"].values():
            sha = view["sha256"]
            row = z.getinfo("ppt/media/" + sha[:32] + ".png")
            raw.seek(row.header_offset)
            header = raw.read(30)
            if row.compress_type != zipfile.ZIP_DEFLATED or header[:4] != b"PK\x03\x04":
                raise ValueError("Expected a deflated gallery image.")
            name, extra = struct.unpack_from("<HH", header, 26)
            offset = row.header_offset + 30 + name + extra
            raw.seek(offset)
            block = raw.read(row.compress_size)
            item = [offset, len(block), start.digest(block), row.file_size]
            if topic_media.read_segment(block, item, sha) != z.read(row):
                raise ValueError("Unexpected source image.")
            table[sha] = item
        # Include the small interleaved ZIP headers so the same checked pieces
        # can also restore the complete original deck without a second download.
        ordered = sorted(table.values())
        for i, item in enumerate(ordered):
            first = item[0] if i else 0
            end = ordered[i + 1][0] if i + 1 < len(ordered) else deck.stat().st_size
            raw.seek(first)
            piece = raw.read(end - first)
            item.extend([first, len(piece), start.digest(piece)])
    result = dict(deck_sha256=spec["deck_sha256"], segments=table)
    return (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()


def manifest():
    if (SKILL / start.MARKER).exists():
        raise ValueError("Generate releases from the complete source tree.")
    files = {
        k.as_posix(): [(SKILL / k).stat().st_size, sha] for k, sha in agent_setup.payload(SKILL).items()
    }
    data = dict(schema=1, name=start.NAME, version=start.local_version(SKILL), files=files)
    info = json.loads((SKILL / "assets/studies/views.json").read_text(encoding="utf-8"))
    if info["version"] != data["version"] or info["deck_sha256"] != files[start.DECK][1]:
        raise ValueError("Check the gallery version and checksum.")
    return start.parse((json.dumps(data, indent=2, sort_keys=True) + "\n").encode())


def build_starter(index, output):
    prefix = start.NAME + "/"
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.comment = f"Read {prefix}SKILL.md | {start.PAGE}/releases/latest".encode("ascii")
        first = ["SKILL.md", "START_HERE.md", start.MARKER, "references/updates.md", "LICENSE"]
        other = sorted(set(index.files) - set(first) - {start.DECK})
        for key in first + other:
            data = index.data if key == start.MARKER else (SKILL / key).read_bytes()
            info = zipfile.ZipInfo(prefix + key, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def verify_starter(archive, current):
    prefix = start.NAME + "/"
    with zipfile.ZipFile(archive) as z:
        seed = start.parse(z.read(prefix + start.MARKER))
        expected = {prefix + k for k in seed.files if k != start.DECK} | {prefix + start.MARKER}
        if (
            len(z.namelist()) != len(expected)
            or set(z.namelist()) != expected
            or z.namelist()[0] != prefix + "SKILL.md"
            or seed.number > current.number
            or seed.number == current.number
            and seed.sha != current.sha
        ):
            raise ValueError("Unexpected starter version or files.")
        for key, (size, sha) in seed.files.items():
            if key != start.DECK:
                raw = z.read(prefix + key)
                if len(raw) != size or start.digest(raw) != sha:
                    raise ValueError("Damaged starter file " + key)
        if (start.PAGE + "/releases/latest").encode() not in z.read(prefix + "SKILL.md")[:1800]:
            raise ValueError("The release link is missing from the Skill entry.")
    return seed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="Refresh the manifest before committing a release"
    )
    parser.add_argument(
        "--starter", action="store_true", help="Create the first delivery ZIP, never overwrite one"
    )
    args = parser.parse_args()
    ranges = SKILL / topic_media.RANGES
    fresh = picture_index()
    if args.write:
        ranges.write_bytes(fresh)
    if ranges.read_bytes() != fresh:
        raise ValueError("The gallery segments have changed. Run this tool with --write.")
    index = manifest()
    if args.write:
        INDEX.parent.mkdir(parents=True, exist_ok=True)
        INDEX.write_bytes(index.data)
    if INDEX.read_bytes() != index.data:
        raise ValueError("Release manifest is stale. Run this tool with --write.")
    if args.starter:
        build_starter(index, ZIP)
    seed = verify_starter(ZIP, index)
    print(f"Release v{index.version} ({len(index.files)} files), reusable entry v{seed.version}")
    print(f"{ZIP.name} SHA-256 {start.digest(ZIP.read_bytes())}")
    print(f"<!-- sfs-manifest-sha256:{index.sha} -->")


if __name__ == "__main__":
    main()
