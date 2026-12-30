#!/usr/bin/env python3
"""Make a single paper-ready schematic from an agent's plan or a list of steps.

No GUI or network calls. Python 3.10+. Pillow is optional for JPEG and alpha checks.
"""
import argparse
import copy
import importlib.util
import io
import math
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
import zipfile

from collisions import audit, crosses, enters, distance_to_segment
from evidence import Invalid, clean, fields, fingerprint, local, read_json, records
from drawing import project, visible_text, width_estimate
from paper_shapes import Page, UNIT, wrap
from png_source import picture_png
from studio import VERSION, checked_output, serial

PRESETS = {"thesis": (150, 9), "single": (85, 8), "double": (178, 9), "defense": (305, 16)}
COLORS = {
    "teal": ("103B46","007669","D8F2EC","536973"),
    "blue": ("172F51","375BAA","E9F0FD","51627A"),
    "copper": ("382C27","A64722","FDEDE0","6D6059"),
    "mono": ("17191B","383E43","EEF0F1","404648")
}
ART = Path(__file__).resolve().parents[1]/"assets/teaching"
EX = {"device":"Cantilever loading fixture", "pair":"Capacitive sensor under compression",
      "route":"Sensor assembly sequence", "plate":"Components of a capacitive sensor"}
DEMO_CREDIT = dict(kind="illustration", credit="Scientific Figure Studio, original Blender illustration",
                   locator="student_models.py. Classroom example with simplified geometry",
                   rights="MIT. No measured response is implied.")


def num(n,a,b,field):
    if type(n) not in (float,int) or not math.isfinite(n) or not a<=n<=b:
        raise Invalid(f"{field} must be between {a} and {b}")
    return float(n)


def demos():
    lib=read_json(ART/"library.json")
    out={}
    for kind, title in EX.items():
        d=dict(kind=kind,title=title,preset="thesis",sources={"model":DEMO_CREDIT.copy()})
        if kind=="device":
            d["caption"]="Cantilever loading fixture and location of the strain gauge."
            d["caption_zh"]="悬臂梁加载装置及应变片位置示意图。"
            d["panels"]=[dict(image="@beam",title=title,source="model")]
            d["labels"]=[dict(text=v["name"],at=v["at"],side="left" if i<3 else "right",
                              level=[.233,.485,.78,.232,.357,.565,.786][i])
                         for i,v in enumerate(lib["beam"]["marks"])]
        elif kind=="pair":
            d["caption"]="Capacitive sensor in the reference state (a) and under compression (b). Deformation is illustrative."
            d["caption_zh"]="电容式传感器的初始状态（a）与受压状态（b）。形变为示意。"
            d["panels"]=[dict(title=t,image="@"+key,source="model") for t,key in
                         [("Reference state","capacitor"),("Under compression","compressed")]]
        else:
            d["caption"]="Assembly sequence of a compliant capacitive sensor."
            d["caption_zh"]="柔性电容传感器装配过程示意图。"
            d["panels"]=[dict(title=t,image="@"+key,source="model") for t,key in
                         [("Bottom film","electrode"),("Spacer array","pillars"),
                          ("Top film","sandwich"),("Electrical leads","sensor")]]
            if kind=="route":
                for row,detail in zip(d["panels"],["Place electrode","Align pillars","Close stack","Connect wires"]):
                    row["detail"]=detail
        out[kind]=d
    return out


def read_art(spec, directory):
    value=clean(spec["image"], "picture path", 480)
    alt=clean(spec.get("alt",spec["title"]), "alt text", 500)
    if value.startswith("@"):
        key=value[1:]
        if key not in read_json(ART/"library.json"):
            raise Invalid("Unknown teaching asset "+value)
        path=ART/(key+".png")
    else:
        path=local(directory,value)
    if path.suffix.lower() in ('.jpg','.jpeg'):
        try:
            from PIL import Image,ImageOps
        except ImportError as exc:
            raise Invalid("For JPEG input install Pillow, or supply a static PNG.") from exc
        if path.stat().st_size>24*1024**2:
            raise Invalid("JPEG larger than 24 MiB")
        with Image.open(path,formats=["JPEG"]) as inp:
            if inp.width*inp.height>32000000:
                raise Invalid("Reduce JPEG dimensions to 32 megapixels or less")
            pic=ImageOps.exif_transpose(inp).convert('RGB')
            pic.info.clear()
            buf=io.BytesIO()
            pic.save(buf,format='PNG')
            data=buf.getvalue()
            w,h=pic.size
        if len(data)>24*1024**2:
            raise Invalid("Converted photo exceeds 24 MiB. Use a smaller original.")
    else:
        data,(w,h)=picture_png(path)
    return data,w,h,alt


def two_or_more(count,kind,numbers):
    if count not in range(numbers[0],numbers[1]+1):
        raise Invalid(f"{kind} needs {numbers[0]} to {numbers[1]} panels, received {count}")


def panels(page,rows,images,f,columns,pad,gap,iw,ih):
    for i,(row,art) in enumerate(zip(rows,images)):
        x=pad+(i%columns)*(iw+gap)
        y=pad+(i//columns)*(ih+f*3.52+gap)
        letter=chr(97+i)
        page.label(f"Panel letter {i+1}",letter,x,y+f*.85,f*1.7,f*1.22,True,align="l")
        page.label("Panel heading",row["title"],x+f*2.04,y+f*1.04,iw-2.15*f,f*1.05,True,page.accent,"l")
        page.image(art,(x,y+f*3.24,iw,ih),"Panel "+letter)


def build_panels(W,f,pad,weight,palette,d,rows,images):
    n=len(rows)
    cols=2 if d['kind']=='pair' else d.get('columns',2)
    if type(cols) is not int or not 1<=cols<=min(n,3):
        raise Invalid("Use one to three columns")
    if W/UNIT<112 and 'columns' not in d:
        cols=1
    if d['kind']=='pair' and d.get('columns') in (1,2):
        cols=d['columns']
    gap=f*1.3
    iw=(W-2*pad-(cols-1)*gap)/cols
    ih=iw*min(1.12 if cols>1 else .9,max(.45,max(a[2]/a[1] for a in images)))
    count=math.ceil(n/cols)
    H=pad*2+count*(ih+3.52*f)+(count-1)*gap
    page=Page(d["title"],W,H,palette,weight)
    panels(page,rows,images,f,cols,pad,gap,iw,ih)
    return page


def build_route(W,f,pad,weight,palette,d,rows,images):
    n=len(rows)
    direction=d.get("flow","auto")
    if direction not in ("auto","row","column","snake"):
        raise Invalid("flow must be auto, row, column or snake")
    available=W-2*pad
    cols={"column":1,"row":n,"snake":math.ceil(n/2)}.get(direction,n)
    if direction=="auto":
        # Use the widest readable arrangement without dropping steps or reducing type.
        choices=[n,math.ceil(n/2),1]
        if n>4 or (n==4 and W/UNIT<140):
            choices=choices[1:]
        if n>=3 and W/UNIT<112:
            choices=[1]
        cols=1
        for option in choices:
            if option==1:
                break
            width=available/option-1.2*f
            if width<2.6*f:
                continue
            try:
                for item in rows:
                    wrap(item["title"],f,width,True)
                    if item.get("detail"):
                        wrap(item["detail"],round(f*1.9)/2,width)
            except Invalid:
                continue
            cols=option
            break
    if cols==1:
        imw=min(available*.34,f*11) if images else 0
        plain=not images and not any(row.get("detail") for row in rows)
        line=max(imw*.68,f*(4.8 if plain else 6.2))
        page=Page(d["title"],W,2*pad+n*line,palette,weight)
        page.flow="column"
        # Center the entire column, keeping the stage names flush left.
        used=max([0.]+[width_estimate(item["title"],True)*f for item in rows]+
                 [width_estimate(item.get("detail",""))*round(f*1.88)/2 for item in rows])
        shift=max(0,(available-3.2*f-imw-used-f*.42)/2)
        x=pad+f*1.1+shift
        tx=x+f*2.1+imw
        for j,row in enumerate(rows):
            y=pad+line*(j+.5)
            r=f*1.02
            if j<n-1:page.arrow((x,y+r+f*.56),(x,y+line-r-f*.56),f)
            page.dot(f"Step {j+1}",x,y,r,page.light,page.accent,weight)
            page.label(f"Number {j+1}",str(j+1),x-r*.45,y,.9*r,f,True)
            if images:
                page.image(images[j],(x+f*1.48,y-line*.46,imw,line*.92),f"Stage {j+1}")
            detail=row.get("detail")
            page.label(f"Stage name {j+1}",row["title"],tx,y-(f*1.39 if detail else 0),W-pad-tx,f,True,align="l")
            if detail:
                page.label(f"Stage detail {j+1}",detail,tx,y+f*1.38,W-pad-tx,f*.94,False,page.gray,"l")
        return page
    stride=available/cols
    width=stride-1.2*f
    if width<2.6*f:
        raise Invalid("Use a column or a folded route instead of this many steps per row.")
    rows_n=math.ceil(n/cols)
    art_h=stride*.65 if images else 0
    step=f*(9.9 if any(p.get("detail") for p in rows) else 6.5)+art_h
    page=Page(d["title"],W,2*pad+rows_n*step,palette,weight)
    page.flow="row" if cols==n else "snake"
    for j,row in enumerate(rows):
        level=j//cols
        sign=-1 if level%2 else 1
        column=j%cols if sign==1 else cols-j%cols-1
        x=pad+stride*(column+.5)
        y=pad+level*step
        if images:page.image(images[j],(x-.47*stride,y,stride*.94,art_h),f"Stage {j+1}")
        y+=f*1.46+art_h
        r=f*1.02
        if j!=n-1:
            dx=r+f*.56
            if (j+1)%cols:
                page.arrow((x+sign*dx,y),(x+sign*(stride-dx),y),f)
            else:
                turn=x+sign*(stride*.5+pad*.47)
                point=(x+sign*(dx+f),y+step)
                page.path("Stage turn",[(x+sign*dx,y),(turn,y),(turn,y+step),point],page.accent,weight*1.25)
                page.arrow(point,(x+sign*(r+f*.36),y+step),f)
        page.dot(f"Step {j+1}",x,y,r,page.light,page.accent,weight)
        page.label(f"Number {j+1}",str(j+1),x-r*.45,y,.9*r,f,True)
        top=y+r+f*.64
        for key,sz,bold,color in [("title",f,True,page.ink),("detail",round(f*1.9)/2,False,page.gray)]:
            if not row.get(key):continue
            lines=wrap(row[key],sz,width,bold)
            top+=page.label(f"Stage {key} {j+1}",row[key],x-width/2,top+sz*.625*len(lines),
                            width,sz,bold,color)+.47*f
    return page


def allocate_rails(d, W, f, pad, weight, image, labels):
    """Place both text rails in physical points, preserving source-image positions."""
    gap=max(7.,f/3+weight/2+3.8)
    rails=[]
    for side in ["left","right"]:
        marks=[(i,v) for i,v in enumerate(labels) if v["side"]==side]
        marks.sort(key=lambda iv:iv[1].get("level",iv[1]["at"][1]))
        wide=max([0]+[width_estimate(m["text"])*f+2. for _,m in marks])
        width=min(W*.225,max(W*.115,wide)) if marks else 0
        heights=[len(wrap(m["text"],f,width))*f*1.25 for _,m in marks]
        span=width+gap+1.3*f if marks else 0
        rails.append((side,marks,width,heights,span))
    iw=W-2*pad-rails[0][-1]-rails[1][-1]
    if iw<W*.29:
        raise Invalid("The two label rails need a wider figure.")
    H=max(.52*W,min(iw*image[2]/image[1]+2*pad,W*1.15),
          *(sum(ht)+len(ht)*f*.82+2*pad for _,_,_,ht,_ in rails))
    if d.get("preset")=="defense":H=max(H,W*9/16)
    available=H-2*pad
    scale=min(iw/image[1],available/image[2])
    w,h=image[1]*scale,image[2]*scale
    frame=(pad+rails[0][-1]+(iw-w)/2,pad+(available-h)/2,w,h)
    paths=[]
    for side,items,width,heights,_ in rails:
        left=side=="left"
        x=pad if left else W-pad-width
        baseline=pad
        rows=[]
        for j,(index,mark) in enumerate(items):
            tx,ty=project(mark["at"],frame)
            y=mark["level"]*H if "level" in mark else .56*ty+.44*H*(j+1)/(len(items)+1)
            y=max(y,baseline+.5*heights[j])
            baseline=y+heights[j]/2+.82*f
            rows.append((index,mark,tx,ty,y,heights[j]))
        cap=H-pad
        for index,mark,tx,ty,y,ht in reversed(rows):
            y=min(y,cap-ht/2)
            cap=y-ht/2-.82*f
            edge=(x+width+gap if left else x-gap)
            pts=[(tx,ty),(edge+(f if left else -f),y),(edge,y)]
            paths.append((index,mark,x,y,width,pts))
    return H,frame,sorted(paths)


def penalty(paths,d,frame):
    score=0
    radius=2.8
    for _,_,_,_,_,pts in paths:
        a,b,c=pts
        score+=math.dist(a,b)+.36*abs(a[1]-b[1])
        for region in d["panels"][0].get("keep_clear",[]):
            l,t,r,bt=region["box"]
            polygon=[project([x,y],frame) for x,y in [(l,t),(r,t),(r,bt),(l,bt)]]
            if enters((a,b),polygon,radius):score+=1.e5
    for j,(_,_,_,_,_,p) in enumerate(paths):
        for _,_,_,_,_,r in paths[:j]:
            if crosses(p[:2],r[:2]):score+=1.e5
            if min(distance_to_segment(p[0],r[:2]),distance_to_segment(r[0],p[:2]))<radius:
                score+=1.e5
    return score


def device(W,f,pad,weight,palette,d,image):
    fixed=copy.deepcopy(d.get("labels",[]))
    if not isinstance(fixed,list) or not 1<=len(fixed)<=12:
        raise Invalid("Supply 1 to 12 label points. Never invent positions for an unseen picture.")
    variable=[]
    for i,mark in enumerate(fixed):
        fields(mark,["text","at"],["side","level"],"label")
        mark["text"]=visible_text(mark["text"],"label")
        u,v=project(mark["at"],(0,0,1,1))
        if "level" in mark:num(mark["level"],0,1,"level")
        side=mark.get("side","auto")
        if side not in ("left","right","auto"):raise Invalid("Use left, right or auto for side")
        if side=="auto":
            variable.append(i)
            mark["side"]="left" if u<.5 else "right"
    limits=d["panels"][0].get("keep_clear",[])
    if not isinstance(limits,list) or len(limits)>40:raise Invalid("Use at most 40 keep_clear entries.")
    for guard in limits:
        fields(guard,["name","box"],where="keep_clear")
        if not isinstance(guard["box"],list) or len(guard["box"])!=4:raise Invalid("Invalid keep_clear box")
        l,t,r,b=guard["box"]
        project([l,t],(0,0,1,1));project([r,b],(0,0,1,1))
        if not l<r or not t<b:raise Invalid("Reversed guard rectangle")

    def fit(marks):
        h,frame,paths=allocate_rails(d,W,f,pad,weight,image,marks)
        return penalty(paths,d,frame),h,frame,paths
    best=fit(fixed)
    for repeat in range(3):
        changed=False
        for i in variable:
            alternative=copy.deepcopy(fixed)
            n=alternative[i]
            n['side']="right" if n["side"]=="left" else "left"
            trial=fit(alternative)
            if trial[0]<best[0]-.01:
                best,fixed=trial,alternative
                changed=True
        if not changed:break
    _,H,frame,paths=best
    if best[0]>=1.e5:
        raise Invalid("A leader crosses an anchor, another leader or a protected area. Adjust side or level and recheck.")
    page=Page(d["title"],W,H,palette,weight)
    page.image(image,frame,"Picture 1")
    for index,mark,x,y,width,pts in paths:
        tag='1-'+str(index+1)
        page.label("Leader label "+tag,mark["text"],x,y,width,f,align="r" if mark["side"]=="left" else "l")
        page.path("Leader "+tag,pts,page.ink,weight)
        radius=max(weight*1.65,f*.201,1.6)
        page.dot("Anchor "+tag,*pts[0],radius,page.accent,"FFFFFF",max(.58,radius*.36))
    return page


def check_demo_marks(d):
    """Compare a named demonstration anchor with a ray map of that exact camera."""
    if d["kind"]!="device":
        return []
    image=d["panels"][0]["image"]
    if not image.startswith("@"):
        return []
    key=image[1:]
    lib=read_json(ART/"library.json")
    if key not in lib or not lib[key]["marks"]:
        return []
    hit=read_json(ART/(key+".hit.json"))
    expected={m["name"].casefold():m["first_hit"].split(".")[0] for m in lib[key]["marks"]}
    alternatives={"Meander":{"Foil gauge","Contact pad"}, "Mass":{"Mass edge","Hub"},
                  "Loading pad":{"Hanger","Hanger cheek"}, "Foot":{"Foot rim"},
                  "Plunger":{"Plunger trim","Loading head","Loading collar"}}
    results=[]
    for label in d["labels"]:
        text=label["text"].strip().casefold()
        if text not in expected:continue
        u,v=project(label["at"],(0,0,1,1))
        row=hit["rows"][min(int(v*hit["height"]),hit["height"]-1)]
        x=min(int(u*hit["width"]),hit["width"]-1)
        actual=""
        for length,code in zip(row[::2],row[1::2]):
            if x<length:
                actual=hit["names"][code]
                break
            x-=length
        part=expected[text]
        if actual!=part and actual not in alternatives.get(part,set()):
            raise Invalid(f"Check {text}: the supplied model shows {actual or 'empty space'} at that point.")
        results.append({"label":label["text"],"first_hit":actual})
    return results


def render(d,base):
    fields(d,["kind","title","panels"],["caption","caption_zh","sources","labels","flow",
          "preset","font_pt","width_mm","line_pt","palette","columns","source_note"],"paper plan")
    if d["kind"] not in EX:raise Invalid("Choose device, route, pair or plate")
    kind=d['kind']
    d["title"]=clean(d["title"],"title",150)
    if d.get('preset','thesis') not in PRESETS:raise Invalid("Unknown paper size preset")
    size,standard=PRESETS[d.get("preset","thesis")]
    W=num(d.get("width_mm",size),70,340,"width_mm")*UNIT
    f=num(d.get("font_pt",standard),6,26,"font_pt")
    if round(f*2)!=f*2:raise Invalid("Use whole or half-point type")
    weight=num(d.get('line_pt',.8),.35,2.5,"line_pt")
    colors=COLORS.get(d.get("palette","teal"))
    if not colors:raise Invalid("Choose teal, blue, mono or copper")
    pad=max(6,W*.029)
    rows=d["panels"]
    if not isinstance(rows,list):raise Invalid("panels must be a list")
    two_or_more(len(rows),kind,{"device":(1,1),"pair":(2,2),"route":(2,8),"plate":(2,6)}[kind])
    if kind!='device' and "labels" in d:raise Invalid("Only device accepts component labels")
    if "flow" in d and kind!="route":raise Invalid("Only a route specifies flow")
    if "columns" in d and kind not in ("pair","plate"):raise Invalid("Columns apply to panels")
    if kind=="pair" and d.get("columns",1) not in (1,2):raise Invalid("Choose 1 or 2 columns")
    catalog=records(d["sources"]) if "sources" in d else {}
    images=[];credits=[];warnings=[]
    for i,p in enumerate(rows,1):
        extra=["image","alt","source"]
        if kind=="route":extra.append("detail")
        if kind=="device":extra.append("keep_clear")
        fields(p,["title"],extra,"panel "+str(i))
        p["title"]=visible_text(p["title"],"panel name")
        if p.get("detail"):p["detail"]=visible_text(p["detail"],"stage description")
        if p.get("source") is not None:
            record=catalog.get(p['source'])
            if not record:raise Invalid("Missing source "+str(p["source"]))
            credits.append((str(i)+" "+p["title"],record))
        elif "image" in p:raise Invalid("Provide a source ID for panel "+str(i))
        if "image" in p:
            if not p.get("source"):raise Invalid("Missing artwork source")
            if record["kind"] not in ("original","model","reuse","adaptation","illustration"):
                raise Invalid("A context citation cannot authorize an image")
            if p["image"].startswith("@") and record["kind"]!="illustration":
                raise Invalid("Do not present the teaching models as research data")
            images.append(read_art(p,base))
        if sum(len(a[0]) for a in images)>96*1024**2:raise Invalid("Image budget exceeded")
    if (kind!="route" or images) and len(images)!=len(rows):
        raise Invalid("Give every panel an image, or supply a text-only route")
    if kind=='pair' and abs(images[0][2]/images[0][1]-images[1][2]/images[1][1])>.024:
        warnings.append("Different aspect ratios. Confirm the original framing and physical scale.")
    if kind=='device':page=device(W,f,pad,weight,colors,d,images[0])
    elif kind=='route':page=build_route(W,f,pad,weight,colors,d,rows,images)
    else:page=build_panels(W,f,pad,weight,colors,d,rows,images)
    if len(images) and min(r["ppi"] for r in page.pix)<300:
        warnings.append("A source image has less than 300 ppi at this width. Confirm at final size.")
    if any(r.get("image","").startswith("@") for r in rows):
        if any(not r.get("image","").startswith("@") for r in rows):
            raise Invalid("Keep teaching examples separate from research images")
        credits=[("Original teaching models",DEMO_CREDIT)]
    if 'source_note' in d:
        credits.append(("Context",dict(kind="original",credit=clean(d['source_note'],'source_note',750),
                                       locator="Input to this figure")))
    if not credits:
        warnings.append("No publication reference supplied. Verify whether this workflow needs a citation.")
        credits.append(("Workflow",dict(kind="original",credit="Steps supplied in this figure plan",
                                        locator="Verify the order and terminology before publication")))
    caps=[clean(d[k],k,1600) for k in ('caption_zh','caption') if d.get(k)]
    if not caps:warnings.append("Draft caption needed. Keep interpretations in the manuscript.")
    return page,caps,credits,warnings


def sample_targets(rgba, labels):
    """Sample the untouched source before drawing markers. Never assign part identity."""
    w,h=rgba.size
    samples=[]
    for mark in labels:
        u,v=project(mark["at"],(0,0,1,1))
        x=min(int(u*w),w-1)
        y=min(int(v*h),h-1)
        r,g,b,a=rgba.getpixel((x,y))
        samples.append(dict(text=mark["text"],pixel_xy=[x,y],rgb=f"#{r:02X}{g:02X}{b:02X}",alpha=a))
    return samples


def build_one(plan,base,path):
    d=copy.deepcopy(plan)
    page,caps,credits,warnings=render(d,base)
    verified=check_demo_marks(d)
    if d["kind"]=="device" and len(verified)<len(d["labels"]):
        warnings.append("Confirm all unverified component names and landmarks against the source.")
    refs={}
    image_keys=[k for k in page.data if k.startswith('ppt/media/paper-')]
    for j,p in enumerate(d["panels"],1):
        if "image" in p and not p["image"].startswith("@"):
            original=local(base,p["image"])
            target=f"artwork-{j:02}.png"
            # Preserve an editable project with stable, sanitized filenames.
            (path/target).write_bytes(page.data[image_keys[j-1]])
            refs[target]=fingerprint(original)
            p["image"]=target
    page.save(path,caps,credits)
    fig={'layout':"assembly" if d["kind"]=="device" else d["kind"],'title':d["title"]}
    if d["kind"]=="device":fig["image"]=d["panels"][0]
    use_masks=False
    samples=[]
    if d["kind"]=="device":
        if importlib.util.find_spec("PIL") is None:
            warnings.append("Install Pillow for the optional PNG silhouette check.")
        else:
            from PIL import Image
            picture=next(v for k,v in page.data.items() if k.startswith('ppt/media/'))
            with Image.open(io.BytesIO(picture)) as im:
                if im.width*im.height<=32000000:
                    rgba=im.convert("RGBA")
                    samples=sample_targets(rgba,d["labels"])
                    use_masks=rgba.getchannel("A").getextrema()[0]<32
                else:
                    warnings.append("Image too large for source sampling. Inspect targets at full resolution.")
            if not use_masks:warnings.append("No usable alpha mask. Inspect the photo and callout targets manually.")
    out=path/'figure.pptx'
    result=audit(out,padding=2.,require_notes=True,silhouettes=use_masks,
                 figures=[fig] if d["kind"]=="device" else None)
    if result["issues"] or result["review"]:
        raise Invalid("Reposition labels or change the layout. "+serial(result))
    (path/'figure.json').write_text(serial(d),encoding='utf8')
    report={"version":VERSION,"kind":d["kind"],"width_mm":round(page.width/UNIT,2),
            "height_mm":round(page.height/UNIT,2),"images":page.pix,"source_hashes":refs,"matched_demo_parts":verified,
            "sha256":fingerprint(out),"preflight":result,"inspect":warnings}
    if d["kind"]=="device":
        report["anchor_samples"]=samples
    if d["kind"]=="route":
        report["steps"]=len(d["panels"])
        report["flow"]=page.flow
    (path/'report.json').write_text(serial(report),encoding='utf8')
    return report


def route_file(path, title, flow):
    if path.stat().st_size>16384:raise Invalid("Keep the step outline under 16 KiB")
    panels=[]
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line=re.sub(r"^(?:[-*]\s+|\d+[.)]\s+)", "",line.strip())
        if not line:continue
        name,_,detail=line.partition("|")
        panel={"title":name.strip()}
        if detail.strip():panel["detail"]=detail.strip()
        panels.append(panel)
    return dict(title=title,kind="route",panels=panels,flow=flow)


def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--version",action="version",version=VERSION)
    commands=cli.add_subparsers(dest="command",required=True)
    for key in ("demo","init","build","route"):
        opt=commands.add_parser(key)
        opt.add_argument("--out",type=Path,required=True,help="New local output directory")
        opt.add_argument("--preset",choices=PRESETS)
        opt.add_argument("--width-mm",type=float)
        opt.add_argument("--font-pt",type=float)
        opt.add_argument("--palette",choices=COLORS)
        if key=="init":opt.add_argument("kind",choices=EX)
        if key in ("build","route"):opt.add_argument("input",type=Path)
        if key=="route":
            opt.add_argument("--title",default="Experimental workflow")
            opt.add_argument("--flow",default="auto",choices=("auto","row","snake","column"))
        opt.add_argument("--caption",help="English caption kept outside the artwork")
        opt.add_argument("--caption-zh",help="Optional Chinese caption kept outside the artwork")
        opt.add_argument("--source-note",help="Plain context for author-supplied wording")
    args=cli.parse_args(argv)
    try:
        base=Path.cwd()
        if args.command=="demo":plans=list(demos().values())
        elif args.command=="init":plans=[demos()[args.kind]]
        else:
            base=args.input.resolve().parent
            plans=[read_json(args.input) if args.command=="build" else route_file(args.input,args.title,args.flow)]

        def generate(directory):
            for d in plans:
                if args.preset:
                    for field in ("width_mm","font_pt"):d.pop(field,None)
                for field in ("width_mm","font_pt","palette","preset","caption","caption_zh","source_note"):
                    if getattr(args,field,None) is not None:d[field]=getattr(args,field)
                if args.command=="init":
                    (directory/'figure.json').write_text(serial(d),encoding='utf8')
                    continue
                dest=directory
                if args.command=="demo":
                    dest=directory/d["kind"]
                    dest.mkdir()
                report=build_one(d,base,dest)
                for message in report["inspect"]:print(message,file=sys.stderr)
        checked_output(args.out,generate)
        print(f"Saved {len(plans)} plan(s) to {args.out}. Inspect at the final print size.")
        return 0
    except (OSError, ValueError, KeyError, AttributeError, TypeError, IndexError, ET.ParseError, zipfile.BadZipFile) as exc:
        print("Paper figure stopped: "+str(exc),file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
