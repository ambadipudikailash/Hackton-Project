"""Build and validate seeded datasets; public questions and answer keys stay separate."""
import hashlib
import io
import json
import random
from pathlib import Path
from collections import Counter, defaultdict
from itertools import combinations
from PIL import Image, ImageFilter
from .geometry import QUESTION, candidates, distance, edge, make_pair, render
from .verify import verified_answer

SPLITS=("dev","test","shift")
KINDS=("disconnect","detour","control")

def digest(blob): return hashlib.sha256(blob).hexdigest()

def ndjson(path, rows):
    path.write_text("".join(json.dumps(row,sort_keys=True)+"\n" for row in rows),encoding="utf-8")

def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

def png(im):
    b=io.BytesIO()
    im.save(b,format="PNG")
    return b.getvalue()

def degrade(im):
    return im.resize((288,288),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(.45))

def signatures(w,h,doors):
    # Ignore labels, style, and all rotations/reflections. Bitmasks allow a Hamming near-match check.
    out=defaultdict(set)
    for transpose in (False,True):
        cw,ch=(h,w) if transpose else (w,h)
        order={e:i for i,e in enumerate(candidates(cw,ch))}
        for flipx in (False,True):
            for flipy in (False,True):
                def position(u):
                    x,y=u%w,u//w
                    if transpose: x,y=y,x
                    if flipx: x=cw-1-x
                    if flipy: y=ch-1-y
                    return y*cw+x
                mask=sum(1<<order[edge(position(u),position(v))] for u,v in doors)
                out[(cw,ch)].add(mask)
    return out

def near_between(x,y):
    return min(((a^b).bit_count() for k in x.keys()&y.keys() for a in x[k] for b in y[k]),default=999)<=1

def generate(out,config):
    out=Path(out); (out/"images").mkdir(parents=True,exist_ok=True)
    rng=random.Random(config["seed"])
    tasks, answers, scenes=[],[],[]
    prior=defaultdict(list)
    for split in SPLITS:
        for i in range(config["layouts"][split]):
            # Held-out test uses larger boards and an unseen color palette.
            w,h=((5,4) if split=="shift" else ((4,3),(4,4))[i%2])
            kind=KINDS[i%len(KINDS)]
            for attempt in range(300):
                base,edited,a,b,sealed=make_pair(w,h,kind,rng)
                sig=[signatures(w,h,z) for z in (base,edited)]
                if any(near_between(x,y) for old_split, old in prior.items()
                       for y in old for x in sig if old_split!=split): continue
                # Also disallow an exact duplicate within split.
                if any(any(x[k]&y[k] for k in x.keys()&y.keys())
                       for y in prior[split] for x in sig): continue
                break
            else:
                raise RuntimeError("Could not find a new layout. Lower count or change seed.")
            prior[split].extend(sig)
            style=2 if split=="shift" else rng.randrange(2)
            pair=f"{split}-{i:03d}"
            for variant,doors in [("base",base),("edited",edited)]:
                ans=distance(doors,a,b)
                im=render(w,h,doors,a,b,style)
                verified_answer(im,w,h,a,b,ans)
                task_id=digest(f"{config['seed']}:{pair}:{variant}".encode())[:16]
                for condition,view in [("clean",im)]+(
                    [("stress",degrade(im))] if variant=="edited" and config.get("stress") else []
                ):
                    tid=task_id+("-s" if condition=="stress" else "")
                    blob=png(view)
                    filename=f"images/{tid}.png"
                    (out/filename).write_bytes(blob)
                    tasks.append(dict(id=tid,image=filename,question=QUESTION))
                    answers.append(dict(id=tid,answer=ans,split=split,pair=pair,
                                        variant=variant,condition=condition,kind=kind))
                    scenes.append(dict(id=tid,sha256=digest(blob),w=w,h=h,a=a,b=b,
                                       clean_id=task_id,doors=sorted(doors),sealed=sealed,style=style))
    ndjson(out/"questions.jsonl",tasks)
    ndjson(out/"answers.jsonl",answers)
    ndjson(out/"scenes.jsonl",scenes)
    (out/"dataset_config.json").write_text(json.dumps(config,indent=2)+"\n",encoding="utf-8")
    return validate(out)

def validate(out):
    out=Path(out)
    all_rows=[read_rows(out/name) for name in ("questions.jsonl","answers.jsonl","scenes.jsonl")]
    questions,answers,scenes=[{r["id"]:r for r in rows} for rows in all_rows]
    if not questions or any(len(a)!=len(b) for a,b in zip((questions,answers,scenes),all_rows)):
        raise ValueError("Dataset is empty or contains duplicate IDs")
    if not set(questions)==set(answers)==set(scenes): raise ValueError("Manifest IDs do not match")
    groups=defaultdict(dict); hist=Counter(); topology=[]; clean_images={}
    for tid,q in questions.items():
        a,s=answers[tid],scenes[tid]
        blob=(out/q["image"]).read_bytes()
        if digest(blob)!=s["sha256"]: raise ValueError("Image hash mismatch: "+tid)
        if a["condition"]=="clean":
            im=Image.open(io.BytesIO(blob)); im.load()
            if im.size!=(768,768): raise ValueError("Wrong clean image size")
            dims=(s["w"],s["h"],s["a"],s["b"])
            doors=set(map(tuple,s["doors"]))
            if distance(doors,s["a"],s["b"])!=a["answer"]: raise ValueError("Incorrect graph key")
            verified_answer(im,*dims,a["answer"])
            clean_images[tid]=im
            groups[a["pair"]][a["variant"]]=(a,doors,tuple(s["sealed"]),dims)
            topology.append((a["split"],signatures(s["w"],s["h"],doors)))
        hist[(a["split"],a["condition"],str(a["answer"]))]+=1
    for tid,s in scenes.items():
        a=answers[tid]
        if a["condition"]=="stress":
            c=s["clean_id"]
            if any(a[k]!=answers[c][k] for k in ("answer","split","pair","variant","kind")):
                raise ValueError("Stress ground truth differs from clean parent")
            if digest(png(degrade(clean_images[c])))!=s["sha256"]:
                raise ValueError("Stress PNG does not match its deterministic recipe")
    for pid,variants in groups.items():
        if set(variants)!={"base","edited"}: raise ValueError("Incomplete pair: "+pid)
        before,b_doors,b_sealed,b_dims=variants["base"]; after,a_doors,a_sealed,a_dims=variants["edited"]
        if (before["kind"]!=after["kind"] or before["split"]!=after["split"]
            or b_dims!=a_dims or b_sealed!=a_sealed or b_doors!=a_doors|{a_sealed}
            or a_sealed in a_doors):
            raise ValueError("Invalid one-door intervention: "+pid)
        a,b=before["answer"],after["answer"]
        valid={"disconnect":isinstance(a,int) and b=="unreachable",
               "detour":isinstance(a,int) and isinstance(b,int) and b>a,
               "control":a==b}
        if not valid[before["kind"]]: raise ValueError("Unexpected effect: "+pid)
    if any(a!=b and near_between(x,y) for (a,x),(b,y) in combinations(topology,2)):
        raise ValueError("Cross-split near-duplicate topology")
    summary=dict(tasks=len(questions),pairs=len(groups),clean_pixel_checks=len(clean_images),
                 stress_recipe_checks=len(questions)-len(clean_images),
                 cross_split_topology_max_overlap="No cross-split layout differs by <=1 door after rotation/reflection",
                 counts=[dict(split=k[0],condition=k[1],answer=k[2],n=v) for k,v in sorted(hist.items())])
    (out/"validation.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    return summary
