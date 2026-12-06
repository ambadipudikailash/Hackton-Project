"""Generate captioned walkthrough stills from the shipped evaluation outputs."""
import argparse
import json
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BG="#eef5f4"; INK="#16333b"; MUTED="#395c62"; WHITE="#ffffff"; TEAL="#007070"

def frame(k,title,subtitle):
    im=Image.new("RGB",(1280,720),BG); d=ImageDraw.Draw(im)
    text(d,(55,39),f"DOORCHECK    /    TEAM KNIGHTMARE    /    {k:02d}",21,TEAL)
    text(d,(55,83),title,52,INK)
    text(d,(55,151),subtitle,24,MUTED)
    d.line((55,198,1225,198),fill="#bdcfcd",width=2)
    return im,d

def text(d,xy,msg,size,fill=INK):
    d.text(xy,msg,font=ImageFont.load_default(size=size),fill=fill)

def paragraph(d,x,y,msg,width=43,size=25):
    for line in textwrap.wrap(msg,width):
        text(d,(x,y),line,size,MUTED); y+=size+9

def card(d,x,y,w,h):
    d.rounded_rectangle((x,y,x+w,y+h),14,fill=WHITE,outline="#d1dfdd",width=2)

def main():
    p=argparse.ArgumentParser();p.add_argument("--demo",required=True);p.add_argument("--out",required=True)
    a=p.parse_args();out=Path(a.out);out.mkdir(exist_ok=True,parents=True); demo=Path(a.demo)
    rows=[json.loads(line) for line in (demo/"predictions.jsonl").read_text().splitlines()]
    first=[r for r in rows if r["pair"]=="test-000" and r["mode"]=="constant" and r["condition"]=="clean"]
    examples={r["variant"]:r for r in first}
    def plan(r,size):
        with Image.open(demo/"dataset"/r["image"]) as im:
            return im.resize((size,size),Image.Resampling.LANCZOS)

    im,d=frame(1,"Can the model get from A to B?","Given only the image, count the minimum doors on the route.")
    card(d,55,233,610,408); im.paste(plan(examples["base"],388),(780,241))
    text(d,(84,268),"The answer needs the image.",34)
    paragraph(d,84,341,"A gap is an open door. A solid wall cannot be crossed. When no route exists, the only correct answer is unreachable.",33,29)
    text(d,(84,551),"One floor plan. One checkable answer.",22,TEAL)
    im.save(out/"01.png")

    im,d=frame(2,"Close one door. Ask again.","Both images use exactly the same question and room labels.")
    for x,label,kind in [(55,"ORIGINAL","base"),(655,"ONE DOOR SEALED","edited")]:
        r=examples[kind]; card(d,x,223,570,446)
        text(d,(x+24,247),label,22,TEAL)
        im.paste(plan(r,345),(x+110,278))
        result=r["answer"]
        text(d,(x+24,627),f"Reference answer: {result}"+(" doors" if isinstance(result,int) else ""),23)
    im.save(out/"02.png")

    im,d=frame(3,"Two independent paths to the answer","The model being evaluated never generates or grades the answer key.")
    for x,title,p in [(55,"1. Generate the key","Start from the scene's door graph. Breadth-first search counts the minimum number of doors."),
                      (655,"2. Check the rendered PNG","Read pixels where a doorway could be, reconstruct the door links, and verify shortest paths separately.")]:
        card(d,x,235,570,318)
        text(d,(x+29,273),title,31)
        paragraph(d,x+29,343,p,29,28)
    text(d,(58,599),"120 original PNGs checked  /  60 stress-image recipes checked  /  180 tasks",27,TEAL)
    im.save(out/"03.png")

    im,d=frame(4,"Why paired scoring matters","Actual offline results. No frontier API results are included.")
    card(d,55,225,1170,360)
    x=[87,690,950]
    for xx,label in zip(x,["Runner","Clean answers","Changed pairs"]): text(d,(xx,257),label,25,TEAL)
    metrics=json.loads((demo/"metrics.json").read_text())
    for i,label in enumerate(["text-only constant 3","image-only grid heuristic","pixel verifier (uses grid sidecar)"]):
        r=next(r for r in metrics if r["model"]==label and r["kind"]=="ALL" and r["split"]=="ALL" and r["condition"]=="clean")
        y=318+i*75
        d.line((87,y-12,1190,y-12),fill="#d5e1e0")
        for xx,value in zip(x,[label,f'{r["correct"]} / {r["scored"]}',
                               f'{round(r["changed_pair_both_correct"]*32)} / 32']):
            text(d,(xx,y),value,29)
    text(d,(55,624),"Next: run the same held-out images through the organizers' two vision models.",25,TEAL)
    im.save(out/"04.png")

if __name__=="__main__": main()
