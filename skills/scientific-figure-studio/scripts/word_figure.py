#!/usr/bin/env python3
"""Place a checked single figure and editable captions in a new Word document."""

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    from start import forward_if_delivery

    forward_if_delivery(__file__)

import argparse
from pathlib import Path
import zipfile
from xml.sax.saxutils import escape, quoteattr
from xml.etree import ElementTree as ET

from evidence import Invalid, fingerprint, read_json
from parts import archive, NS, read_zip, xml
from png_source import picture_png

X='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
O='http://schemas.openxmlformats.org/'
R=O+'officeDocument/2006/relationships'
W=O+'wordprocessingml/2006/main'
A=O+'drawingml/2006/main'
P=O+'drawingml/2006/picture'
D=O+'drawingml/2006/wordprocessingDrawing'


def links(items):
    return (X+'<Relationships xmlns="'+O+'package/2006/relationships">'+
            ''.join(f'<Relationship Id="{name}" Type="{R}/{kind}" Target="{to}"/>' for name,kind,to in items)
            +'</Relationships>')


def style(name,points):
    prop=' w:default="1"' if name=='Normal' else ''
    return (f'<w:style w:type="paragraph" w:styleId="{name}"{prop}><w:name w:val="{name}"/>'
            '<w:qFormat/><w:pPr><w:spacing w:after="100" w:line="288" w:lineRule="auto"/></w:pPr>'
            '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="SimSun"/>'
            f'<w:color w:val="000000"/><w:sz w:val="{points*2}"/></w:rPr></w:style>')


def create(figure,proof,out):
    ppt=figure/'figure.pptx'
    report=read_json(proof/'report.json')
    if out.suffix.lower()!='.docx' or out.exists() or out.is_symlink():
        raise Invalid('Choose a new .docx filename.')
    if (report.get('accepted') is not True or report.get('text_metrics')!='complete'
            or report.get("slides")!=1 or report.get("sha256")!=fingerprint(ppt)):
        raise Invalid('Use an accepted single-page proof of this exact presentation.')
    pkg=read_zip(ppt)
    dims=xml(pkg["ppt/presentation.xml"]).find('p:sldSz', NS)
    w,h=[int(dims.get(key)) for key in ('cx','cy')]
    png=proof/'page-001.png'
    if report.get("proof_files",{}).get(png.name)!=fingerprint(png):
        raise Invalid("The preview has changed or is missing its checksum. Export a fresh proof.")
    image,(iw,ih)=picture_png(png)
    if abs(ih-iw*h/w)>1.3:
        raise Invalid("Preview and drawing aspect ratios differ.")
    label_file=figure/'caption.txt'
    if label_file.stat().st_size>24000:
        raise Invalid('Shorten the caption or place the full description in the manuscript.')
    labels=[s.strip() for s in label_file.read_text(encoding='utf8').splitlines() if s.strip()]
    title=quoteattr((labels or ['Illustration'])[0])
    size=f'cx="{w}" cy="{h}"'
    field=(f'<w:p><w:pPr><w:keepNext/><w:spacing w:after="140"/><w:jc w:val="center"/></w:pPr><w:r>'
           f'<w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent {size}/>'
           f'<wp:docPr id="1" name="Figure" descr={title}/><wp:cNvGraphicFramePr>'
           f'<a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr><a:graphic><a:graphicData uri="{P}">'
           '<pic:pic><pic:nvPicPr><pic:cNvPr id="1" name="Figure.png"/><pic:cNvPicPr/></pic:nvPicPr>'
           '<pic:blipFill><a:blip r:embed="rImage"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
           f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext {size}/></a:xfrm>'
           '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData>'
           '</a:graphic></wp:inline></w:drawing></w:r></w:p>')
    for i,t in enumerate(labels):
        keep='<w:keepNext/>' if i+1<len(labels) else ''
        field+=('<w:p><w:pPr><w:pStyle w:val="Caption"/>'+keep+'<w:keepLines/><w:jc w:val="center"/>'
                '</w:pPr><w:r><w:t xml:space="preserve">'+escape(t)+'</w:t></w:r></w:p>')
    ww,hh=max(11906,round(w/635)+1776),max(16838,round(h/635)+4650)
    if max(ww,hh)>31680:raise Invalid('Split the figure before Word export.')
    doc=(X+f'<w:document xmlns:w="{W}" xmlns:a="{A}" xmlns:wp="{D}" xmlns:r="{R}" xmlns:pic="{P}">'
         f'<w:body>{field}<w:sectPr><w:pgSz w:w="{ww}" w:h="{hh}"/>'
         '<w:pgMar w:top="1200" w:right="850" w:bottom="1200" w:left="850" w:header="450" w:footer="450" '
         'w:gutter="0"/></w:sectPr></w:body></w:document>')
    prefix='application/vnd.openxmlformats-officedocument.wordprocessingml.'
    types=(X+f'<Types xmlns="{O}package/2006/content-types"><Default Extension="rels" '
           'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
           '<Default Extension="png" ContentType="image/png"/><Default Extension="xml" ContentType="application/xml"/>'
           f'<Override PartName="/word/document.xml" ContentType="{prefix}document.main+xml"/>'
           f'<Override PartName="/word/styles.xml" ContentType="{prefix}styles+xml"/></Types>')
    files={'[Content_Types].xml':types,'_rels/.rels':links([('main','officeDocument','word/document.xml')]),
           'word/document.xml':doc,'word/styles.xml':X+f'<w:styles xmlns:w="{W}">'+
           style("Normal",12)+style("Caption",11)+'</w:styles>',
           'word/_rels/document.xml.rels':links([('rImage','image','media/figure.png'),('style','styles','styles.xml')])}
    for value in files.values():ET.fromstring(value)
    blobs={k:v.encode('utf8') for k,v in files.items()}
    blobs['word/media/figure.png']=image
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("xb") as f:f.write(archive(blobs))
    print("Word figure width %.2f mm, image %.0f ppi. Verify captions, credits and final page fit." % (w/36000,iw*914400/w))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("figure",type=Path)
    parser.add_argument("proof",type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    try:create(args.figure,args.proof,args.out)
    except (OSError,ValueError,KeyError,IndexError,TypeError,AttributeError,ET.ParseError,zipfile.BadZipFile) as exc:
        print('Word export stopped:',exc,file=sys.stderr)
        raise SystemExit(2)
