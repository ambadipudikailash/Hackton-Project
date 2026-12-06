# DoorCheck
**Innodata Visual Task Factory · Team Knightmare**

DoorCheck tests whether a multimodal model can reason about connections in an image rather than guess based on room labels. The task: find the minimum number of open doorways needed to get from room A to room B, or answer `unreachable`.

## Run on Windows or Colab

With Python 3.10+ installed, open a terminal inside the unzipped `DoorCheck` folder:

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m doorcheck demo --out outputs/local
```

Open `outputs/local/report.html` in a browser. A verified offline example is included at `outputs/demo/report.html`. This is not a live frontier-model leaderboard. On Windows, if `python` is not recognized but Python Launcher is installed, use `py` instead. In Colab, unzip the archive, change to the DoorCheck folder, and prefix the shell commands with `!`.

## Architecture

| Module | Job |
|---|---|
| `geometry.py` | Seeded graph generation, a one-door edit, BFS reference answer, and rendering. |
| `verify.py` | Reads the actual clean PNG, reconstructs links using pixel probes, and independently finds shortest paths with Floyd–Warshall. |
| `dataset.py` | Separates public questions from keys, rejects cross-split near-duplicates, checks hashes, and makes paired stress images. |
| `baseline.py` | Classical image-only grid/marker heuristic. Designed to the renderer, not pretrained or learned. |
| `evaluate.py` | Sends only the question and optional PNG, stores raw responses and latency, and uses strict grading. |
| `report.py` | Exports metrics by split, condition, and edit type; confusion counts; paired accuracy; and a self-contained failure report. |

## Data and protocol

- No outside data is bundled. Synthetic RGB PNGs are generated from `config.json`; all examples use the same question text. CubiCasa5K motivated the domain, but its images and annotations are not used.
- Seed **20261206**, 60 distinct base layouts: 12 development, 36 test, 12 held-out style/topology shift. Each base layout yields an original PNG, a one-door edit, and a 288px downsampled/blurred version of the edit. That is 180 tasks. Clean plans are 768×768.
- Exactly one-third of layout pairs in each split disconnect, one-third force a longer route, and one-third are unaffected by the edit. The clean evaluation pool is intentionally not answer-balanced (80 reachable, 16 unreachable), so use the confusion counts and paired scores alongside aggregate accuracy.
- Keep every layout and its variants in the same split. Reject cross-split topologies within one door of each other under rotations and reflections, without using labels or style. Hold development out of the reported comparison. No weights are trained or tuned by the pipeline.
- Reachability confusion treats **unreachable** as positive and is computed only on valid answers. Invalid text counts as incorrect in exact-match scoring. Transport/runner errors are reported separately, not counted as model mistakes. Report coverage and compare the same task IDs when errors differ.
- A pair is correct only if both images are answered correctly. Report changed and unchanged pairs separately. `ALL` aggregate accuracy mixes clean and stress samples; use the condition and split slices for controlled comparisons.
- The pixel validator checks the clean rendered PNG, not the generator's graph metadata. It does use grid geometry and A/B coordinates; the independent shortest-path computation never sees the generator's door list. The stress key is inherited from a clean image, and the validator checks the deterministic transform recipe. That check does not prove legibility at arbitrary distortion strengths.
- The specialized image-only heuristic infers grid geometry and markers directly from the PNG. Its result is a sanity check on this simple rendering family, not evidence of real-floor-plan generalization. The pixel verifier control has privileged sidecar data; don't present its result as model performance.

## Run real multimodal models

Use the exact endpoint, model IDs and credentials from the organizer portal. No keys belong in the ZIP, config files or chat. `models.example.json` demonstrates a **Chat Completions-compatible** adapter; if the organizer provides a different API or submission schema, adapt that boundary before submitting. An endpoint must be the full URL, including its path. The Docker or submission interface is not assumed here.

1. Copy `models.example.json` to `models.local.json`. Configure env vars referenced by the file: `DOORCHECK_A_URL`, `DOORCHECK_A_MODEL`, `DOORCHECK_A_KEY`, and the corresponding B variables. Enter secrets locally; avoid writing them to a shell history or a repository. If a provider rejects `temperature`, remove it from that entry and record the difference in the run notes.
2. Run a small development smoke first (3 tasks per pair in this config):
   ```powershell
   python -m doorcheck evaluate --dataset outputs/demo/dataset --out outputs/live/dev.jsonl --split dev --limit-pairs 1 --models models.local.json
   ```
   Inspect the JSONL for the resolved model IDs, statuses, and errors before committing API credits. The default example has two vision entries plus a no-image control using model A. Use the same image format and prompt for each vision model. Add a third vision entry only after the first two work.
3. Freeze the model IDs, endpoint settings and scoring. Run the held-out comparison and build a report:
   ```powershell
   python -m doorcheck evaluate --dataset outputs/demo/dataset --out outputs/live/test.jsonl --split test shift --models models.local.json
   python -m doorcheck report --dataset outputs/demo/dataset --predictions outputs/live/test.jsonl --out outputs/live
   ```
   This is 144 API requests per configured model/control on the default held-out data. If time or credits are limited, use `--limit-pairs 3` to test three pairs **per split**, including all three edit kinds. Label the report a limited run. Requests are sequential and recorded as they finish; rerunning the same output path overwrites it. Use a new file for retries or repeats.

## Verified offline result

| Runner | Held-out clean (96) | All held-out tasks (144) | Changed pairs both correct (32) |
|---|---:|---:|---:|
| Text-only constant “3” | 31/96 | 39/144 | 0/32 |
| Specialized image-only heuristic | 96/96 | 144/144 | 32/32 |
| Pixel verifier with grid metadata | 96/96 | 144/144 | 32/32 |

The constant answer got some clean examples right, but **never** answered both sides of an answer-changing pair. This is why both pair-level and single-image metrics matter. The two perfect controls reflect the deliberately simple rendering format and should not be described as frontier-model scores. Harder styles, real plans, OCR variation, doors not aligned to the room center, and stronger corruptions are not covered. This is not a building safety, evacuation, or accessibility tool.

## Submission checklist

- Runnable Python source, dependencies, tests, and configuration in this archive.
- Actual offline outputs: `outputs/demo/dataset`, `predictions.jsonl`, `comparison.csv`, `metrics.json`, and `report.html`.
- Validation evidence: `outputs/demo/dataset/validation.json`, `outputs/demo/tests.log`, and `outputs/demo/reproducibility.log`.
- Technical explanation: this README. Demo: the included HTML report and walkthrough video.
- Before submitting: add measured frontier-model results if model access is available, document the provider settings and any errors, and map the project to the registered team’s official interface and submission fields. Don't present offline outputs as live-model results.
