"""Evidence handling for Scientific Figure Studio. Standard library only."""

import hashlib
import json
import re
import unicodedata
from urllib.parse import urlsplit

KINDS = {"original", "model", "illustration", "reference", "reuse", "adaptation", "layout"}
BIB = {"reference", "reuse", "adaptation", "layout"}
ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,62}\Z")
DEVICE = re.compile(r"(?:con|prn|aux|nul|com[0-9]|lpt[0-9])\Z", re.I)


class Invalid(ValueError):
    """A problem with a project or an unsupported input."""


def fields(obj, required, optional=(), where="record"):
    if not isinstance(obj, dict):
        raise Invalid(f"{where} must be an object")
    missing = set(required) - obj.keys()
    unknown = obj.keys() - set(required) - set(optional)
    if missing:
        raise Invalid(f"{where} is missing {sorted(missing)}")
    if unknown:
        raise Invalid(f"{where} has unrecognized keys {sorted(unknown)}")


def clean(value, label, length=300):
    if not isinstance(value, str) or not value.strip():
        raise Invalid(f"Supply nonempty text for {label}")
    value = unicodedata.normalize("NFC", value.strip())
    if len(value) > length or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF
                                  or ord(c) in (0xFFFE, 0xFFFF) for c in value):
        raise Invalid(f"{label} needs one line with at most {length} characters")
    return value


def safe_id(value):
    if not isinstance(value, str) or not ID.fullmatch(value) or DEVICE.fullmatch(value):
        raise Invalid(f"Use a short lower-case slug for an ID, got {value!r}")
    return value


def pairs(data):
    result = {}
    for key, val in data:
        if key in result:
            raise Invalid(f"Duplicate JSON key {key!r}")
        result[key] = val
    return result


def bad_number(value):
    raise Invalid(f"Invalid JSON number {value}")


def read_json(path):
    if path.stat().st_size > 8 * 1024**2:
        raise Invalid("JSON file larger than 8 MiB. Export a smaller selection.")
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs,
                      parse_constant=bad_number)


def local(base, name):
    """Project files stay within the project. Never fetch a referenced URL."""
    key = clean(name, "local input", 512)
    if "\\" in key or ":" in key or key.startswith("/") or ".." in key.split("/"):
        raise Invalid("Use a project-relative file path with forward slashes")
    target = (base / key).resolve(strict=True)
    if not target.is_relative_to(base.resolve()) or not target.is_file():
        raise Invalid(f"File outside project or not a regular file: {name}")
    return target


def doi_text(raw):
    text = clean(raw, "DOI", 500)
    text = re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "", text, flags=re.I)
    if not re.fullmatch(r"10\.\d{4,9}/[^\s<>\"#?]+", text):
        raise Invalid(f"Check DOI {text!r}")
    return text


def records(raw):
    if not isinstance(raw, dict) or not raw:
        raise Invalid("Provide at least one source")
    result = {}
    for key, v in raw.items():
        safe_id(key)
        fields(v, ["kind", "credit", "locator"], ["doi", "url", "rights", "changes"], key)
        v = {k: clean(t, key+"."+k, 900) for k, t in v.items()}
        kind = v["kind"]
        if kind not in KINDS:
            raise Invalid(f"Unknown source kind in {key}")
        if "doi" in v:
            v["doi"] = doi_text(v["doi"])
        if "url" in v:
            link = urlsplit(v["url"])
            if (link.scheme != "https" or not link.hostname or link.username is not None
                    or re.search(r'[\s<>\\"]', v["url"])):
                raise Invalid(f"{key} needs a public HTTPS URL without credentials")
        if kind in BIB and not ("doi" in v or "url" in v):
            raise Invalid(f"{key} needs a DOI or public record URL")
        if kind in {"reuse", "adaptation"} and not v.get("rights"):
            raise Invalid(f"Record the reuse basis for {key} or use original artwork")
        if kind == "adaptation" and not v.get("changes"):
            raise Invalid(f"Describe transformations in {key}.changes")
        result[key] = v
    return result


def source_for(sources, key):
    if not isinstance(key, str) or key not in sources:
        raise Invalid(f"Unknown source ID {key!r}")
    return sources[key]


def reference(item):
    parts = [item["credit"], item["locator"]]
    parts += [item[k] for k in ("changes", "rights") if item.get(k)]
    text = ". ".join(v.rstrip(".") for v in parts) + "."
    if item.get("doi"):
        text += " https://doi.org/" + item["doi"]
    if item.get("url"):
        text += " " + item["url"]
    return text


def library_index(path):
    """Read public bibliographic fields only. Drop notes, IDs and attachments."""
    data = read_json(path)
    if isinstance(data, dict):
        data = data.get("items")
    if not isinstance(data, list):
        raise Invalid("Expected a CSL JSON list or a Zotero JSON object with items")
    items, skipped, duplicates = {}, 0, 0
    for entry in data:
        if not isinstance(entry, dict) or not entry.get("title") or entry.get(
                "itemType") in {"note", "attachment", "annotation"}:
            skipped += 1
            continue
        raw = entry.get("DOI") or entry.get("doi")
        if not raw:
            skipped += 1
            continue
        try:
            doi = doi_text(raw)
            title = clean(" ".join(str(entry["title"]).split()), "title", 650)
        except Invalid:
            skipped += 1
            continue
        normalized = doi.casefold()
        if normalized in items:
            if items[normalized]["title"].casefold() != title.casefold():
                items[normalized]["conflicting_titles"] = True
            duplicates += 1
            continue
        author = entry.get("author") or entry.get("creators") or []
        names = []
        if isinstance(author, list):
            for person in author:
                if isinstance(person, dict) and person.get("creatorType", "author") == "author":
                    name = (person.get("family") or person.get("lastName")
                            or person.get("literal") or person.get("name"))
                    if name:
                        names.append(str(name))
        year = ""
        try:
            year = str(entry["issued"]["date-parts"][0][0])
        except (KeyError, TypeError, IndexError):
            match = re.search(r"\b(?:1[5-9]|20)\d{2}\b", str(entry.get("date", "")))
            if match:
                year = match[0]
        items[normalized] = dict(doi=doi, title=title, authors=names, year=year,
                                 journal=entry.get("container-title") or entry.get("publicationTitle", ""))
    return dict(items=list(items.values()), skipped=skipped, duplicates=duplicates)


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
