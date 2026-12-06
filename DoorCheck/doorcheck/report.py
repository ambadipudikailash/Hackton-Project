"""Summarize exact-answer and paired outcomes; export standalone failure cards."""
from collections import defaultdict,Counter
from statistics import median
from pathlib import Path
import base64
import csv
import html
import json
from .dataset import read_rows

def ratio(a,b): return round(a/b,4) if b else None

def summary(rows):
    attempted=len(rows)
    counts=Counter(r["status"] for r in rows)
    scored=attempted-counts["error"]
    clean_pairs=defaultdict(dict)
    conf=Counter()
    for r in rows:
        if r["condition"]=="clean":
            clean_pairs[r["pair"]][r["variant"]]=r
        if r["status"] in ("correct","wrong"):
            conf[(r["answer"]=="unreachable",r["prediction"]=="unreachable")]+=1
    pairs=[p for p in clean_pairs.values() if set(p)=={"base","edited"}
           and all(r["status"]!="error" for r in p.values())]
    tp,tn,fp,fn=conf[True,True],conf[False,False],conf[False,True],conf[True,False]
    lat=[r["latency_ms"] for r in rows if r["status"]!="error"]
    def pair_stat(items):
        return ratio(sum(all(r["status"]=="correct" for r in p.values()) for p in items),len(items))
    return dict(attempted=attempted,scored=scored,correct=counts["correct"],invalid=counts["invalid"],
                api_or_runner_errors=counts["error"],exact_match=ratio(counts["correct"],scored),
                valid_response_coverage=ratio(counts["correct"]+counts["wrong"],attempted),
                median_latency_ms=round(median(lat),3) if lat else None,
                pairs_with_both_responses=len(pairs),both_answers_correct=pair_stat(pairs),
                changed_pair_both_correct=pair_stat([p for p in pairs if p["base"]["answer"]!=p["edited"]["answer"]]),
                control_pair_both_correct=pair_stat([p for p in pairs if p["base"]["answer"]==p["edited"]["answer"]]),
                tn=tn,fp=fp,fn=fn,tp=tp,unreachable_precision=ratio(tp,tp+fp),
                unreachable_recall=ratio(tp,tp+fn),unreachable_f1=ratio(2*tp,2*tp+fp+fn))

def write_report(prediction_file,dataset,out):
    rows=read_rows(Path(prediction_file))
    out=Path(out); dataset=Path(dataset);out.mkdir(parents=True,exist_ok=True)
    if not rows: raise ValueError("No predictions to report")
    groups=defaultdict(list)
    for r in rows:
        for split in ("ALL",r["split"]):
            for condition in ("ALL",r["condition"]):
                for kind in ("ALL",r["kind"]):
                    groups[(r["model"],r["mode"],split,condition,kind)].append(r)
    data=[dict(model=m,mode=mode,split=s,condition=c,kind=k,**summary(g))
          for (m,mode,s,c,k),g in sorted(groups.items())]
    with (out/"comparison.csv").open("w",encoding="utf-8",newline="") as f:
        d=csv.DictWriter(f,fieldnames=list(data[0])); d.writeheader();d.writerows(data)
    (out/"metrics.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
    clean=[r for r in data if r["split"]=="ALL" and r["condition"]=="clean" and r["kind"]=="ALL"]
    esc=lambda x: html.escape(str(x))
    pct=lambda x: "n/a" if x is None else f"{x:.1%}"
    body=""
    for r in clean:
        body+=f'<tr><td>{esc(r["model"])}</td><td>{r["scored"]}/{r["attempted"]}</td><td><meter min="0" max="1" value="{r["exact_match"] or 0}"></meter> {pct(r["exact_match"])}</td><td>{pct(r["changed_pair_both_correct"])}</td><td>{pct(r["control_pair_both_correct"])}</td><td>{r["invalid"]}</td><td>{r["api_or_runner_errors"]}</td></tr>'
    def card(r):
        png=base64.b64encode((dataset/r["image"]).read_bytes()).decode()
        return (f'<figure><img loading="lazy" src="data:image/png;base64,{png}" alt="Synthetic floor plan">'
                f'<figcaption>{esc(r["variant"])}: expected <strong>{esc(r["answer"])}</strong>, '
                f'got <strong>{esc(str(r["raw"])[:300])}</strong> ({esc(r["status"])})</figcaption></figure>')
    pairs=defaultdict(dict)
    for r in rows:
        if r["condition"]=="clean":
            pairs[(r["model"],r["pair"])][r["variant"]]=r
    gallery=""
    failures=[(k,p) for k,p in sorted(pairs.items()) if set(p)=={"base","edited"}
              and any(x["status"] in ("wrong","invalid") for x in p.values())]
    failures.sort(key=lambda kv: (kv[1]["base"]["answer"]==kv[1]["edited"]["answer"],kv[0]))
    for (m,pid),p in failures[:8]:
        gallery+=f'<section><h3>{esc(m)} • {esc(pid)} • {esc(p["base"]["kind"])}</h3><div class="pair">{card(p["base"])}{card(p["edited"])}</div></section>'
    inventory=Counter((r["split"],r["condition"]) for r in rows if r["model"]==rows[0]["model"])
    inventory_text=", ".join(f"{n} {s}/{c}" for (s,c),n in sorted(inventory.items()))
    title="DoorCheck · Visual Task Factory"
    scope=("Offline controls only. This is proof of pipeline operation, not a frontier-model comparison."
           if not any(r["mode"] in ("vision","text") and r["status"]!="error" for r in rows)
           else "Real API responses are reported separately from local controls. Check coverage before comparing models.")
    document=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><style>
body{{font:16px/1.5 system-ui;color:#172d36;background:#f4f8f8;max-width:1050px;margin:32px auto;padding:0 16px}}
header,section{{padding:20px;background:white;border:1px solid #d7e4e5;border-radius:12px;margin:16px 0}}
h1,h2,h3{{line-height:1.2}}h1{{font-size:40px;margin-top:0}}table{{border-collapse:collapse;width:100%}}
td,th{{border-bottom:1px solid #d7e4e5;padding:9px;text-align:left}}.scroll{{overflow:auto}}
.pair{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}}figure{{margin:0}}img{{width:100%;border:1px solid #d7e4e5}}
meter{{accent-color:#086e78;max-width:90px}}small{{color:#365660}}
</style><header><small>INNODATA TRACK 2 · REPRODUCIBLE SYNTHETIC EVALUATION</small><h1>DoorCheck</h1>
<p>Can a model tell which rooms are connected, and notice the one door that changes the answer?</p>
<p><strong>{esc(scope)}</strong></p><p>{esc(inventory_text)}</p></header>
<section><h2>Clean-image results</h2><div class="scroll"><table><thead><tr><th>Runner</th><th>Scored / attempted</th><th>Exact match</th><th>Changed pairs both correct</th><th>Control pairs both correct</th><th>Invalid</th><th>Errors</th></tr></thead><tbody>{body}</tbody></table></div>
<p>Invalid text counts as incorrect. Runner errors are excluded from accuracy and shown separately. The pixel verifier has privileged grid geometry, and is not a competing vision-language model. For full slices and confusion counts, see comparison.csv.</p></section>
<h2>Paired failure gallery</h2><p>Left: original. Right: one doorway sealed. No model was used to generate or grade the expected answers.</p>
{gallery or '<p>No incorrect or invalid reports in the selected paired responses.</p>'}</html>'''
    (out/"report.html").write_text(document,encoding="utf-8")
    return clean
