#!/usr/bin/env python3
"""Rename one unambiguous English text run without rebuilding the artwork."""

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    from start import forward_if_delivery

    forward_if_delivery(__file__)

import argparse
from pathlib import Path
import tempfile
import zipfile
from xml.etree import ElementTree as ET

from collisions import audit
from drawing import visible_text
from evidence import Invalid
from parts import NS, archive, pack, q, read_zip, relationships, xml


def rename(src, old, new, out, page=None, uid=None):
    if src.suffix.lower()!=".pptx" or out.suffix.lower()!=".pptx":
        raise Invalid("Work on a trusted .pptx presentation")
    if out.exists() or out.is_symlink():
        raise Invalid("Choose a new output file")
    after=visible_text(new,"replacement")
    data=read_zip(src)
    if any(p.startswith('_xmlsignatures/') or p.endswith("vbaProject.bin") for p in data):
        raise Invalid("Do not modify a signed presentation or a macro file")
    pres="ppt/presentation.xml"
    links=relationships(data,pres)
    choices=[]
    for i,ref in enumerate(xml(data[pres]).findall("p:sldIdLst/p:sldId",NS),1):
        if page is not None and i!=page:
            continue
        kind,key,external=links[ref.get(q("r:id"))]
        if external or kind!="slide":
            raise Invalid("Broken slide link")
        root=xml(data[key])
        for obj in root.findall(".//p:sp",NS):
            title=obj.find("p:nvSpPr/p:cNvPr",NS)
            if title is None or title.get("hidden","0") in ("1","true"):
                continue
            if uid is not None and title.get("id")!=str(uid):
                continue
            runs=obj.findall("p:txBody/a:p/a:r/a:t",NS)
            if len(runs)==1 and runs[0].text==old and len(obj.findall("p:txBody/a:p",NS))==1:
                choices.append((i,key,root,title,runs[0]))
    if len(choices)!=1:
        raise Invalid(f"Expected one plain single-run label. Found {len(choices)}. Check page and shape ID.")
    n,key,root,meta,run=choices[0]
    if root.get("{http://schemas.openxmlformats.org/markup-compatibility/2006}Ignorable") is not None:
        raise Invalid("Use the original editor for markup-compatibility extensions.")
    run.text=after
    data[key]=pack(root)
    payload=archive(data)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        candidate=Path(tmp)/"proof.pptx"
        candidate.write_bytes(payload)
        checked=audit(candidate)
        if checked["issue_count"] or checked["review"]:
            notices=checked["issues"][:3] or checked["review"][:3]
            raise Invalid("Inspect layout before delivery: "+str(notices))
    with out.open("xb") as f:
        f.write(payload)
    return n,meta.get("id")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--page",type=int)
    p.add_argument("--id",type=int)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    try:
        result=rename(a.file,a.old,a.new,a.out,a.page,a.id)
        print("One label edited on page %d, object %s. Recheck semantics, captions and rendered text." % result)
    except (OSError,ValueError,KeyError,TypeError,ET.ParseError,zipfile.BadZipFile) as e:
        print("Rename stopped:",e,file=sys.stderr)
        raise SystemExit(2)
