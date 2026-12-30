"""Read lossless PNGs or restore the full PPTX from the same verified GitHub byte ranges."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import tempfile
import zlib

import start

RANGES = "assets/studies/segments.json"
VIEWS = "assets/studies/views.json"


def verified_index(root, version):
    if (root / start.MARKER).is_file():
        receipt = root / start.MARKER
    else:
        start.require(
            root.name == start.NAME and root.parent.parent == start.cache_path(),
            "Use a complete offline Skill or the delivery entry.",
        )
        receipt = root.parent / "manifest.json"
    index = start.read_index(receipt)
    start.require(
        index.version == version and start.file_matches(root / VIEWS, index.files[VIEWS]),
        "Check the release and illustration index.",
    )
    return index


def read_segment(raw, record, sha):
    _, length, checksum, expected = record[:4]
    start.require(
        len(raw) == length and start.digest(raw) == checksum, "Image segment integrity check failed."
    )
    try:
        stream = zlib.decompressobj(-15)
        data = stream.decompress(raw, expected + 1)
    except zlib.error as exc:
        raise start.UpdateError("Could not unpack the checked image.") from exc
    start.require(
        len(data) == expected
        and stream.eof
        and not stream.unused_data
        and start.digest(data) == sha
        and data.startswith(b"\x89PNG\r\n\x1a\n"),
        "The illustration does not match the original slide.",
    )
    return data


def is_sha(text):
    return isinstance(text, str) and re.fullmatch("[0-9a-f]{64}", text)


def validated_ranges(root, index):
    start.require(
        RANGES in index.files and start.file_matches(root / RANGES, index.files[RANGES]),
        "Check the illustration range index.",
    )
    mapping = start.unpack((root / RANGES).read_bytes())
    total, deck_sha = index.files[start.DECK]
    ranges = mapping.get("segments")
    start.require(
        isinstance(ranges, dict) and 0 < len(ranges) <= 512 and mapping.get("deck_sha256") == deck_sha,
        "The gallery and the image index differ.",
    )
    for sha, record in ranges.items():
        start.require(
            is_sha(sha) and isinstance(record, list) and len(record) == 7, "Unknown illustration."
        )
        offset, length, image_checksum, expected, first, size, checksum = record
        start.require(
            all(type(n) is int for n in (offset, length, expected, first, size))
            and 0 < length <= size <= 16 * 1024**2
            and 0 < expected <= 16 * 1024**2
            and 0 <= first <= offset < offset + length <= first + size <= total
            and is_sha(image_checksum)
            and is_sha(checksum),
            "Invalid illustration range.",
        )
    cursor = 0
    for row in sorted(ranges.values(), key=lambda x: x[4]):
        start.require(row[4] == cursor, "Gap or overlap in gallery ranges.")
        cursor += row[5]
    start.require(cursor == total, "Incomplete gallery ranges.")
    return ranges


def get_piece(index, record):
    first, size, checksum = record[4:]
    cache = start.cache_path() / "media"
    start.require(start.ordinary(cache), "Check the media cache folder.")
    target = cache / (checksum + ".part")
    if start.file_matches(target, [size, checksum]):
        blob = target.read_bytes()
        start.require(start.digest(blob) == checksum, "Media cache changed during use.")
        return blob
    start.require(
        not start.blocked(),
        "These images have not been cached. Request this topic online once or use the full gallery.",
    )
    url = f"{start.RAW}v{index.version}/skills/{start.NAME}/{start.DECK}"
    blob = start.fetch(url, size, span=(first, index.files[start.DECK][0]))
    start.require(
        len(blob) == size and start.digest(blob) == checksum, "Gallery range integrity check failed."
    )
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    start.require(start.ordinary(cache), "Check the media cache folder.")
    if not target.exists() and not target.is_symlink():
        with tempfile.TemporaryDirectory(dir=cache, prefix=".image-") as temp:
            stage = Path(temp) / "verified.part"
            stage.write_bytes(blob)
            if not target.exists() and not target.is_symlink():
                try:
                    stage.rename(target)
                except FileExistsError:
                    pass
    return blob


def media(root, version, gallery_sha, requested):
    index = verified_index(root, version)
    ranges = validated_ranges(root, index)
    start.require(
        gallery_sha == index.files[start.DECK][1] and set(requested) <= ranges.keys(),
        "Check the requested illustration records.",
    )

    def load(sha):
        record = ranges[sha]
        blob = get_piece(index, record)
        pos = record[0] - record[4]
        content = read_segment(blob[pos : pos + record[1]], record, sha)
        return sha, content

    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            return dict(pool.map(load, sorted(set(requested))))
    except start.EXPECTED as exc:
        raise start.UpdateError(start.reason(exc) + " Use the full repository snapshot if needed.") from exc


def complete_deck(root, index):
    ranges = validated_ranges(root, index)
    ordered = sorted(ranges.values(), key=lambda x: x[4])
    with ThreadPoolExecutor(max_workers=4) as pool:
        stream = pool.map(lambda record: get_piece(index, record), ordered)
        data = b"".join(stream)
    start.require(
        [len(data), start.digest(data)] == index.files[start.DECK],
        "The full gallery differs from the release.",
    )
    return data
