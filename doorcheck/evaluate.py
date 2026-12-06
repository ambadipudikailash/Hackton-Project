"""Run local controls or real vision API calls; grade typed answers exactly."""
import base64
import json
import os
import re
import time
from pathlib import Path
from urllib import request, error
from PIL import Image
from .dataset import read_rows
from .baseline import image_baseline
from .verify import raster_answer

def parse(raw):
    if not isinstance(raw,str): raise ValueError("Response is not text")
    raw=raw.strip().lower()
    if raw=="unreachable": return raw
    if re.fullmatch(r"0|[1-9][0-9]{0,2}",raw): return int(raw)
    raise ValueError("Expected only an integer or unreachable")

def score(raw,want):
    try:
        parsed=parse(raw)
    except ValueError:
        return "invalid",None
    return ("correct" if type(parsed)==type(want) and parsed==want else "wrong"),parsed

class ModelFailure(RuntimeError):
    pass

def request_model(q,image,model,question_only=False):
    """Generic Chat Completions image_url contract; configure with your organizer's actual endpoint."""
    endpoint=os.environ.get(model["url_env"])
    key=os.environ.get(model["key_env"])
    model_id=os.environ.get(model.get("model_env","")) or model.get("model_id")
    if not endpoint or not key or not model_id:
        raise ModelFailure("Missing configured URL, API key or model ID")
    if not endpoint.startswith("https://") and not endpoint.startswith("http://127.0.0.1:"):
        raise ModelFailure("API endpoint must use HTTPS (localhost permitted for testing)")
    pieces=[{"type":"text","text":q}]
    if not question_only:
        b=base64.b64encode(image.read_bytes()).decode("ascii")
        pieces.append({"type":"image_url","image_url":{"url":"data:image/png;base64,"+b}})
    params=model.get("parameters",{"temperature":0})
    if any(k in params for k in ("model","messages")):
        raise ModelFailure("Parameters may not override the frozen model ID or prompt")
    payload={"model":model_id,"messages":[{"role":"user","content":pieces}],**params}
    req=request.Request(endpoint,data=json.dumps(payload).encode(),method="POST",
                        headers={"Content-Type":"application/json","Authorization":"Bearer "+key})
    try:
        with request.urlopen(req,timeout=float(model.get("timeout",45))) as response:
            result=json.load(response)
        raw=result["choices"][0]["message"].get("content") or ""
        if not isinstance(raw,str): raise ModelFailure("Unsupported response content type")
    except error.HTTPError as e:
        raise ModelFailure(f"HTTP {e.code}") from None
    except (error.URLError,TimeoutError):
        raise ModelFailure("Network or timeout") from None
    except (ValueError,KeyError,IndexError,TypeError,AttributeError):
        raise ModelFailure("Unexpected API response shape") from None
    return raw,result.get("model") or model_id,result.get("usage")

def run(dataset,out,splits,models=None,limit_pairs=None):
    dataset=Path(dataset)
    tasks=read_rows(dataset/"questions.jsonl")
    answers={r["id"]:r for r in read_rows(dataset/"answers.jsonl")}
    scenes={r["id"]:r for r in read_rows(dataset/"scenes.jsonl")}
    selected={s: sorted({a["pair"] for a in answers.values() if a["split"]==s})[:limit_pairs]
              for s in splits}
    models=models or [{"label":"text-only constant 3","mode":"constant"},
                      {"label":"image-only grid heuristic","mode":"heuristic"},
                      {"label":"pixel verifier (uses grid sidecar)","mode":"pixel"}]
    if len({m["label"] for m in models})!=len(models): raise ValueError("Model labels must be unique")
    if any(m["mode"] not in {"constant","pixel","heuristic","vision","text"} for m in models):
        raise ValueError("Unknown model mode")
    if limit_pairs is not None and limit_pairs<1: raise ValueError("Limit must be positive")
    out=Path(out); out.parent.mkdir(parents=True,exist_ok=True)
    count=0
    with out.open("w",encoding="utf-8") as stream:
        for m in models:
            for q in tasks:
                tid=q["id"]; a=answers[tid]
                if a["split"] not in splits or a["pair"] not in selected[a["split"]]: continue
                start=time.perf_counter()
                err=None; actual=None; usage=None; raw=None
                try:
                    if m["mode"]=="constant": raw="3"
                    elif m["mode"]=="heuristic":
                        with Image.open(dataset/q["image"]) as im:
                            raw=str(image_baseline(im))
                    elif m["mode"]=="pixel":
                        s=scenes[tid]
                        with Image.open(dataset/q["image"]) as im:
                            resized=im if im.size==(768,768) else im.resize((768,768),Image.Resampling.BILINEAR)
                            raw=str(raster_answer(resized,s["w"],s["h"],s["a"],s["b"]))
                    else:
                        raw,actual,usage=request_model(q["question"],dataset/q["image"],m,m["mode"]=="text")
                except (ModelFailure,ValueError,OSError) as exc:
                    err=str(exc)
                elapsed=(time.perf_counter()-start)*1e3
                status,parsed=("error",None) if err else score(raw,a["answer"])
                row={**a,"image":q["image"],"model":m["label"],"mode":m["mode"],"actual_model":actual,
                     "status":status,"prediction":parsed,"raw":raw,"latency_ms":round(elapsed,3),
                     "error":err,"usage":usage}
                stream.write(json.dumps(row,sort_keys=True)+"\n")
                stream.flush()
                count+=1
    return count
