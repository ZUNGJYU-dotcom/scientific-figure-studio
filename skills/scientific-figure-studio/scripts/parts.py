"""Small Open XML helpers shared by the bundled layouts and the package audit."""

import io
import posixpath
import re
import zipfile
from pathlib import PurePosixPath
from urllib.parse import unquote
from xml.etree import ElementTree as ET

from evidence import Invalid

NS = {
    "cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
    "dcterms": "http://purl.org/dc/terms/",
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "m": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
    "p14": "http://schemas.microsoft.com/office/powerpoint/2010/main",
    "a16": "http://schemas.microsoft.com/office/drawing/2014/main",
}
for _key, _uri in NS.items():
    ET.register_namespace(_key, _uri)

RT = NS["r"] + "/"
CT = "application/vnd.openxmlformats-officedocument."
SLIDE = "ppt/slides/slide1.xml"
NOTES = "ppt/notesSlides/notesSlide1.xml"


def q(name):
    pre, local = name.split(":", 1)
    return "{" + NS[pre] + "}" + local


def child(parent, tag, **attrs):
    return ET.SubElement(parent, q(tag), {k: str(v) for k, v in attrs.items()})


def xml(blob):
    if b"\0" in blob or re.search(br"<!\s*(DOCTYPE|ENTITY)\b", blob, re.I):
        raise Invalid("Unsupported XML declaration or encoding")
    return ET.fromstring(blob)


def pack(tree):
    data = ET.tostring(tree, encoding="utf-8", xml_declaration=True)
    # Some desktop readers require an unprefixed document element for OPC
    # control parts. Normalize element names only, never values or attributes.
    for prefix in ("ct", "m"):
        if tree.tag.startswith("{"+NS[prefix]+"}"):
            token = prefix.encode()
            data = data.replace(b"xmlns:"+token+b"=", b"xmlns=", 1)
            data = data.replace(b"<"+token+b":", b"<").replace(b"</"+token+b":", b"</")
            break
    return data


def relname(name):
    folder, leaf = posixpath.split(name)
    return posixpath.join(folder, "_rels", leaf+".rels")


def resolve(owner, target):
    """Return the part name for an internal relationship."""
    path = unquote(target.split("#", 1)[0])
    if "\\" in path or ":" in path:
        raise Invalid("Invalid internal relationship target")
    result = posixpath.normpath(posixpath.join(posixpath.dirname(owner), path)).lstrip("/")
    if result in ("", ".", "..") or result.startswith("../"):
        raise Invalid("Relationship escapes the package")
    return result


def relationships(pkg, owner):
    key = relname(owner)
    nodes = xml(pkg[key]) if key in pkg else []
    result = {}
    for rel in nodes:
        key, path = rel.get("Id"), rel.get("Target")
        if not key or key in result or not path:
            raise Invalid(f"Missing or duplicate relationship ID in {owner}")
        external = rel.get("TargetMode") == "External"
        result[key] = (rel.get("Type", "").rsplit("/", 1)[-1],
                       path if external else resolve(owner, path), external)
    return result


def internal(pkg, owner, kind):
    return [dest for typ, dest, ext in relationships(pkg, owner).values()
            if kind == typ and not ext]


def verify_name(key):
    if (not key or key.startswith("/") or ":" in key or "\\" in key or "\0" in key
            or ".." in PurePosixPath(key).parts or str(PurePosixPath(key)) != key):
        raise Invalid("Unsupported package entry name")


def read_zip(stream, limit=384):
    """Read bounded, nonencrypted OOXML parts in memory. Never extract to disk."""
    cap = limit * 1024**2
    with zipfile.ZipFile(stream) as z:
        items = z.infolist()
        if (len(items) > 15000 or sum(e.file_size for e in items) > cap or
                any(e.file_size > min(cap, 128*1024**2) for e in items)):
            raise Invalid(f"Package exceeds inspection budget ({limit} MiB expanded)")
        data = {}
        for obj in items:
            if obj.is_dir():
                continue
            key = obj.filename
            verify_name(obj.orig_filename)
            if obj.flag_bits & 1 or key in data:
                raise Invalid("Unsafe, duplicate or encrypted package entry")
            data[key] = z.read(obj)
    return data


def archive(data):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=7) as z:
        for key, val in sorted(data.items()):
            verify_name(key)
            info = zipfile.ZipInfo(key, (2000, 1, 1, 0, 0, 0))
            z.writestr(info, val, compress_type=zipfile.ZIP_DEFLATED, compresslevel=7)
    return stream.getvalue()


def relation(parent, rid, kind, path, external=False):
    node = child(parent, "m:Relationship", Id=rid, Type=RT+kind, Target=path)
    if external:
        node.set("TargetMode", "External")


def override(parent, part, kind):
    child(parent, "ct:Override", PartName="/"+part, ContentType=CT+kind)
