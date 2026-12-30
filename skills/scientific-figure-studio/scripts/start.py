#!/usr/bin/env python3
"""Resolve the official release for one authorized figure task. Python 3.10+."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib import error, request
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
NAME = "scientific-figure-studio"
OWNER = "ZUNGJYU-dotcom"
AUTHOR = 252818983
REPO = f"{OWNER}/{NAME}"
PAGE = f"https://github.com/{REPO}"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
RAW = f"https://raw.githubusercontent.com/{REPO}/"
DECK = "assets/studies/research-figures.pptx"
MARKER = "CHANNEL.json"
LIMIT = 512 * 1024
REQUIRED = {
    DECK,
    "SKILL.md",
    "LICENSE",
    "scripts/start.py",
    "scripts/agent_setup.py",
    "scripts/paper.py",
    "scripts/studio.py",
    "scripts/gallery.py",
    "assets/studies/views.json",
    "assets/studies/segments.json",
}
EXPECTED = (OSError, ValueError, HTTPException, subprocess.SubprocessError, RecursionError)


class UpdateError(ValueError):
    """A release could not be selected safely."""


def require(condition, message):
    if not condition:
        raise UpdateError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def version_number(text):
    require(
        isinstance(text, str)
        and re.fullmatch(r"(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}", text),
        "Expected a stable numeric release.",
    )
    return tuple(map(int, text.split(".")))


def unpack(data):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Duplicate JSON field.")
        return result

    require(0 < len(data) <= LIMIT, "Unexpected metadata size.")
    obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    require(isinstance(obj, dict), "Invalid metadata.")
    return obj


def release(data):
    obj = unpack(data)
    tag = obj.get("tag_name")
    author = obj.get("author")
    require(isinstance(tag, str) and tag.startswith("v"), "Missing release tag.")
    version_number(tag[1:])
    require(
        obj.get("draft") is False
        and obj.get("prerelease") is False
        and obj.get("html_url") == f"{PAGE}/releases/tag/{tag}"
        and isinstance(author, dict)
        and author.get("id") == AUTHOR
        and author.get("login") == OWNER,
        "Expected a stable release from the official publisher.",
    )
    body = obj.get("body")
    require(isinstance(body, str), "Missing release description.")
    hashes = re.findall(r"^<!-- sfs-manifest-sha256:([a-f0-9]{64}) -->\r?$", body, re.M)
    require(len(hashes) == 1, "Expected one release manifest digest.")
    return tag[1:], hashes[0]


def safe_name(name):
    if not isinstance(name, str) or len(name) > 160:
        return False
    if name in {"SKILL.md", "START_HERE.md", "LICENSE", "agents/openai.yaml", "scripts/office_proof.ps1"}:
        return True
    if not re.fullmatch(
        r"(?:scripts/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.py|"
        r"references/[A-Za-z0-9_-]+\.md|"
        r"assets/(?:[A-Za-z0-9_-]+/)+[A-Za-z0-9_-]+(?:\.hit)?\.(?:png|pptx|json))",
        name,
    ):
        return False
    return not any(
        re.fullmatch(r"(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])", p.split(".")[0])
        or p.lower() == "__pycache__"
        for p in name.split("/")
    )


@dataclass(frozen=True)
class Index:
    version: str
    files: dict
    data: bytes

    @property
    def sha(self):
        return digest(self.data)

    @property
    def number(self):
        return version_number(self.version)


def parse(data):
    obj = unpack(data)
    files = obj.get("files")
    version_number(obj.get("version"))
    require(
        set(obj) == {"schema", "name", "version", "files"}
        and type(obj["schema"]) is int
        and obj["schema"] == 1
        and obj["name"] == NAME,
        "Unsupported release manifest.",
    )
    require(
        isinstance(files, dict) and REQUIRED <= files.keys() and len(files) <= 512,
        "Incomplete or oversized file list.",
    )
    total = 0
    names = set()
    for key, entry in files.items():
        require(safe_name(key) and key.lower() not in names, "Unsafe or duplicate release path.")
        names.add(key.lower())
        require(
            isinstance(entry, list)
            and len(entry) == 2
            and type(entry[0]) is int
            and 0 < entry[0] <= (96 if key == DECK else 24) * 1024**2
            and isinstance(entry[1], str)
            and re.fullmatch("[0-9a-f]{64}", entry[1]),
            "Invalid release file record.",
        )
        total += entry[0]
    require(total <= 192 * 1024**2, "Release exceeds the local size limit.")
    return Index(obj["version"], files, data)


class FixedOrigin(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise UpdateError("Unexpected GitHub redirect.")


def fetch(url, limit, *, span=None):
    """Public HTTPS only. No token, cookie, project, prompt or file path in requests."""
    target = urlsplit(url)
    require(
        (url == API or url.startswith(RAW)) and not target.query and not target.fragment,
        "Not an official release location.",
    )
    headers = {
        "User-Agent": "scientific-figure-studio/1",
        "Cache-Control": "no-cache",
        "Accept": "application/vnd.github+json" if url == API else "*/*",
    }
    if span is not None:
        offset, total = span
        require(
            url.endswith("/" + DECK) and 0 <= offset < offset + limit <= total <= 96 * 1024**2,
            "Invalid media range.",
        )
        headers["Range"] = f"bytes={offset}-{offset + limit - 1}"
        headers["Accept-Encoding"] = "identity"
    opener = request.build_opener(FixedOrigin())
    deadline = time.monotonic() + (12 if limit <= LIMIT and not span else 240)
    with opener.open(
        request.Request(url, headers=headers), timeout=9 if not span and limit <= LIMIT else 25
    ) as response:
        require(response.geturl() == url, "Unexpected release origin.")
        if span is not None:
            require(
                response.status == 206
                and response.headers.get("Content-Range") == f"bytes {offset}-{offset + limit - 1}/{total}",
                "GitHub did not supply the requested image range.",
            )
        else:
            require(response.status == 200, "Unexpected release response.")
        chunks = []
        received = 0
        while received <= limit:
            if time.monotonic() > deadline:
                raise TimeoutError()
            block = response.read1(min(131072, limit + 1 - received))
            if not block:
                break
            chunks.append(block)
            received += len(block)
        data = b"".join(chunks)
    require(0 < len(data) <= limit, "Unexpected download size.")
    return data


def remote(version, sha):
    data = fetch(f"{RAW}v{version}/updates/stable.json", LIMIT)
    require(digest(data) == sha, "The manifest differs from the published digest.")
    index = parse(data)
    require(index.version == version, "The tag and manifest versions differ.")
    return index


def ordinary(path):
    return path.is_absolute() and not path.is_symlink() and path.resolve() == path


def read_index(path):
    require(ordinary(path) and path.is_file() and path.stat().st_size <= LIMIT, "Invalid manifest file.")
    return parse(path.read_bytes())


def file_matches(path, record):
    if not ordinary(path) or not path.is_file() or path.stat().st_size != record[0]:
        return False
    result = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest() == record[1]


@dataclass(frozen=True)
class Copy:
    root: Path
    index: Index
    full: bool

    @property
    def paths(self):
        return {k for k in self.index.files if self.full or k != DECK}

    def verify(self, seed=False):
        require(ordinary(self.root) and self.root.is_dir(), "Check the Skill folder location.")
        paths = self.paths
        for key in paths:
            require(
                file_matches(self.root / key, self.index.files[key]),
                "A Skill file is missing or changed. Keep local edits and extract a clean copy.",
            )
        # Nothing from the project or a user draft may become executable in a staged copy.
        inspected = [self.root / "scripts"] if seed else [self.root]
        for directory in inspected:
            for item in directory.rglob("*"):
                require(ordinary(item), "Check linked files inside the Skill.")
                if item.is_file():
                    key = item.relative_to(self.root)
                    if seed and "__pycache__" in key.parts and item.suffix == ".pyc":
                        continue
                    require(key.as_posix() in paths, "Unexpected file in Skill runtime.")
        return self


def starter(root):
    return Copy(root, read_index(root / MARKER), False).verify(seed=True)


def cache_path():
    base = os.environ.get("SFS_CACHE_DIR")
    folder = Path(base).expanduser() if base else Path.home() / ".cache" / NAME
    require(
        ordinary(folder) and not folder.is_relative_to(ROOT), "Choose a separate absolute cache folder."
    )
    path = folder / "v1"
    require(ordinary(path), "Do not redirect the release cache.")
    return path


def cached(cache, initial):
    """A completed directory is its own receipt. Ignore scratch folders and damaged copies."""
    if not cache.is_dir():
        return []
    records = []
    for directory in cache.iterdir():
        if not re.fullmatch(r"v[0-9.]+-[a-f0-9]{64}-(core|full)-[a-f0-9]{12}", directory.name):
            continue
        try:
            require(ordinary(directory), "Unexpected cache path.")
            index = read_index(directory / "manifest.json")
            full = "-full-" in directory.name
            prefix = f"v{index.version}-{index.sha}-{'full' if full else 'core'}-"
            if not directory.name.startswith(prefix) or index.number < initial.index.number:
                continue
            if index.number == initial.index.number and index.sha != initial.index.sha:
                continue
            records.append(Copy(directory / NAME, index, full))
        except EXPECTED:
            continue
    valid = []
    for candidate in sorted(records, key=lambda x: (x.index.number, x.full), reverse=True):
        if valid and (not candidate.full or valid[-1].full):
            continue
        try:
            valid.append(candidate.verify())
        except EXPECTED:
            continue
    return valid


def preflight(copy):
    """Exercise a trusted release in isolation, before any customer operation."""
    require(local_version(copy.root) == copy.index.version, "The runtime has the wrong version.")
    with tempfile.TemporaryDirectory(prefix="sfs-check-") as t:
        for script, args in [
            ("paper.py", ["demo", "--kind", "taiji", "--out", "sample"]),
            (
                "studio.py",
                [
                    "check",
                    "sample/taiji/figure.pptx",
                    "--strict",
                    "--require-notes",
                    "--project",
                    "sample/taiji/figure.json",
                ],
            ),
        ]:
            result = subprocess.run(
                [sys.executable, "-B", "-S", str(copy.root / "scripts" / script), *args],
                cwd=t,
                env=dict(os.environ, SFS_OFFLINE="1", PYTHONUTF8="1"),
                capture_output=True,
                timeout=75,
            )
            require(result.returncode == 0, "Release self-test failed.")
        report = unpack((Path(t) / "sample/taiji/report.json").read_bytes())
        require(report.get("version") == copy.index.version, "The drawing report has the wrong version.")
        check = unpack(result.stdout)
        require(check.get("accepted") is True and check.get("slides") == 1, "Release slide did not pass.")
        if copy.full:
            info = unpack((copy.root / "assets/studies/views.json").read_bytes())
            require(
                info.get("version") == copy.index.version
                and info.get("deck_sha256") == copy.index.files[DECK][1],
                "The gallery does not match this release.",
            )


def install(cache, index, full, previous, *, local_deck=None):
    """Promote only a complete, checked tree. Never replace an existing folder."""
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(ordinary(cache), "Check cache folder.")
    suffix = f"v{index.version}-{index.sha}-{'full' if full else 'core'}-{uuid4().hex[:12]}"
    dest = cache / suffix
    with tempfile.TemporaryDirectory(prefix=".pending-", dir=cache) as scratch:
        stage = Path(scratch) / "release"
        candidate = Copy(stage / NAME, index, full)

        def materialize(key):
            target = candidate.root / key
            target.parent.mkdir(parents=True, exist_ok=True)
            record = index.files[key]
            for old in previous:
                if key in old.paths and old.index.files[key] == record:
                    shutil.copyfile(old.root / key, target)
                    break
            else:
                if key == DECK and local_deck is not None:
                    require(file_matches(local_deck, record), "The local gallery changed.")
                    shutil.copyfile(local_deck, target)
                    return
                if key == DECK:
                    from topic_media import complete_deck

                    data = complete_deck(candidate.root, index)
                else:
                    data = fetch(f"{RAW}v{index.version}/skills/{NAME}/{key}", record[0])
                require(
                    len(data) == record[0] and digest(data) == record[1],
                    "Release file integrity check failed.",
                )
                target.write_bytes(data)

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(materialize, sorted(candidate.paths - {DECK})))
        if full:
            materialize(DECK)
        (stage / "manifest.json").write_bytes(index.data)
        preflight(candidate.verify())
        candidate.verify()
        require(
            ordinary(cache) and not dest.exists() and not dest.is_symlink(), "Cache destination changed."
        )
        stage.rename(dest)
    return Copy(dest / NAME, index, full)


def reuse_gallery(root, old):
    """Offline migration only. Copy a matching PPTX, never code or user drafts, from the backup."""
    seed = starter(root)
    source = old / DECK
    if not file_matches(source, seed.index.files[DECK]):
        return False
    cache = cache_path()
    if not any(c.full and c.index.files[DECK] == seed.index.files[DECK] for c in cached(cache, seed)):
        install(cache, seed.index, True, [seed], local_deck=source)
    return True


def blocked():
    return os.getenv("SFS_OFFLINE", "").strip().lower() in {"1", "yes", "true", "on"}


def local_version(root):
    raw = (root / "scripts/studio.py").read_text(encoding="utf-8")
    match = re.search(r'^VERSION = "([0-9.]+)"$', raw, re.M)
    require(match, "Missing local version.")
    version_number(match[1])
    return match[1]


def result(root, version, source, full, gallery, state, message="", latest=None):
    return dict(
        version=version,
        source=source,
        state=state,
        checked_release=latest,
        ready=bool(full or not gallery),
        gallery_ready=full,
        skill_root=str(root),
        skill_file=str(root / "SKILL.md"),
        detail=message,
    )


def reason(exc):
    if isinstance(exc, UpdateError):
        return str(exc)
    if isinstance(exc, error.HTTPError):
        return f"GitHub returned HTTP {exc.code}."
    if isinstance(exc, (error.URLError, HTTPException, TimeoutError)):
        return "Could not reach the release service."
    if isinstance(exc, OSError):
        return "Could not read or write a local release file."
    return "Release verification failed."


def resolve(root=None, *, gallery=False, offline=False):
    """Choose one version for this task. Only an explicit delivery marker enables the channel."""
    root = (root or ROOT).resolve()
    if not (root / MARKER).exists() and not (root / MARKER).is_symlink():
        return result(root, local_version(root), "local", (root / DECK).is_file(), gallery, "local-only")
    initial = starter(root)
    options = [initial]
    state, detail, latest = "offline", "", None
    try:
        cache = cache_path()
        options = cached(cache, initial) + [initial]
        current = options[0]
        if not (offline or blocked()):
            latest, sha = release(fetch(API, LIMIT))
            order = version_number(latest)
            require(
                order >= current.index.number, "An older release was offered. Kept the newer local version."
            )
            if order == current.index.number:
                require(sha == current.index.sha, "The same release version has a different manifest.")
                index = current.index
            else:
                index = remote(latest, sha)
            if index.sha != current.index.sha or (gallery and not current.full):
                installed = install(cache, index, gallery, options)
                options.insert(0, installed)
            state = "current"
    except EXPECTED as exc:
        state, detail = "fallback", reason(exc)
    selected = next((c for c in options if c.full or not gallery), options[0])
    if gallery and not selected.full:
        detail = (detail + " The gallery needs one online download. Core schematics are available.").strip()
    return result(
        selected.root,
        selected.index.version,
        "starter" if selected == initial else "cache",
        selected.full,
        gallery,
        state,
        detail,
        latest,
    )


def forward_if_delivery(script):
    """A direct drawing command also resolves the channel. Never repeat a failed job."""
    if not (ROOT / MARKER).exists() and not (ROOT / MARKER).is_symlink():
        return
    args = sys.argv[1:]
    if not args or any(x in args for x in ("--help", "-h")):
        return
    name = Path(script).name
    try:
        if "--version" in args:
            if args == ["--version"] and name in {"studio.py", "paper.py"}:
                print(resolve(offline=True)["version"])
                raise SystemExit(0)
            return
        entire = (
            name == "gallery.py"
            and args[0] == "build"
            and not any(a.split("=", 1)[0] in {"--subjects", "--field"} for a in args[1:])
        )
        choice = resolve(gallery=entire)
        print(
            f"Scientific Figure Studio {choice['version']} ({choice['state']}, {choice['source']})",
            choice["detail"],
            file=sys.stderr,
        )
        if not choice["ready"]:
            raise SystemExit(2)
        selected = Path(choice["skill_root"])
        if selected != ROOT:
            target = selected / "scripts" / name
            require(ordinary(target) and target.is_file(), "This release lacks the requested command.")
            flags = ["-S"] if sys.flags.no_site else []
            raise SystemExit(subprocess.run([sys.executable, "-B", *flags, str(target), *args]).returncode)
    except EXPECTED as exc:
        print("Skill check stopped:", reason(exc), file=sys.stderr)
        raise SystemExit(2)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gallery", action="store_true", help="Include the teaching gallery")
    parser.add_argument("--offline", "--status", action="store_true", help="Use only existing files")
    parser.add_argument("--require-current", action="store_true", help="Fail if latest cannot be verified")
    args = parser.parse_args(argv)
    try:
        choice = resolve(gallery=args.gallery, offline=args.offline)
        print(json.dumps(choice, ensure_ascii=True))
        return 0 if choice["ready"] and (not args.require_current or choice["state"] == "current") else 2
    except EXPECTED as exc:
        print(json.dumps({"ready": False, "state": "blocked", "detail": reason(exc)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
