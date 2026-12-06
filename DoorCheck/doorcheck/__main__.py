import argparse
import json
from pathlib import Path
from .dataset import generate,validate
from .evaluate import run
from .report import write_report

def main():
    p=argparse.ArgumentParser(description="DoorCheck visual task factory")
    sub=p.add_subparsers(dest="command",required=True)
    c=sub.add_parser("generate"); c.add_argument("--config",default="config.json"); c.add_argument("--out",required=True)
    c=sub.add_parser("validate"); c.add_argument("--dataset",required=True)
    c=sub.add_parser("evaluate"); c.add_argument("--dataset",required=True); c.add_argument("--out",required=True)
    c.add_argument("--split",nargs="+",choices=["dev","test","shift"],default=["test","shift"])
    c.add_argument("--models"); c.add_argument("--limit-pairs",type=int)
    c=sub.add_parser("report"); c.add_argument("--dataset",required=True); c.add_argument("--predictions",required=True); c.add_argument("--out",required=True)
    c=sub.add_parser("demo"); c.add_argument("--config",default="config.json"); c.add_argument("--out",default="outputs/demo")
    a=p.parse_args()
    if a.command=="generate":
        print(json.dumps(generate(a.out,json.loads(Path(a.config).read_text())),indent=2))
    elif a.command=="validate":
        print(json.dumps(validate(a.dataset),indent=2))
    elif a.command=="evaluate":
        spec=json.loads(Path(a.models).read_text()) if a.models else None
        print(f"Wrote {run(a.dataset,a.out,a.split,spec,a.limit_pairs)} predictions to {a.out}")
    elif a.command=="report":
        print(json.dumps(write_report(a.predictions,a.dataset,a.out),indent=2))
    elif a.command=="demo":
        out=Path(a.out); data=out/"dataset"; preds=out/"predictions.jsonl"
        v=generate(data,json.loads(Path(a.config).read_text()))
        n=run(data,preds,["test","shift"])
        write_report(preds,data,out)
        print(f"{v['tasks']} tasks, {v['clean_pixel_checks']} independent clean checks, {n} offline predictions.")
        print("Open",out/"report.html")

if __name__=="__main__": main()
