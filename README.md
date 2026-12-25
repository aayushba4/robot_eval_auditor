# Robot Eval Auditor

An independent audit of vision-language models as judges of robot task performance in video. The project separates development examples from a locked held-out split, standardizes judging criteria, and preserves model judgments for reproducible analysis.

## Setup

```bash
git clone https://github.com/aayushba4/robot_eval_auditor.git robot-eval-auditor
cd robot-eval-auditor
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p data/raw
```

Use Python 3.13 for reproducibility. No API key is needed for indexing or manual inspection.

## Project layout

- `AGENTS.md`: mandatory rules for every coding agent.
- `METHODOLOGY.md`: evaluation protocol and rubric.
- `data/raw/`: local downloaded videos; ignored by Git.
- `data/splits/`: committed development and held-out ID manifests.
- `eval/`: indexing, sampling, downloads and local review.
- `results/`: cached development judgments in JSON.
- `web/`: future React + Vite audit website.
- `notes/`: manual development-example inspection notes.

## Start manual review on this Mac

With the 30 development clips already downloaded, run

```bash
cd ~/Documents/robot_eval_auditor
source .venv/bin/activate
python eval/review/server.py
```

Open [the local reviewer](http://127.0.0.1:8765/) in Chrome. Keep one server running and use one browser tab. Read the instruction, play or replay the clip, choose a completion score, record visible evidence and select a failure type. Use **None** when appropriate. Add uncertainty and provenance if helpful.

**Save and Next** finalizes each judgment in `notes/inspection.jsonl`. The current draft stays in that browser. Stop the server with Control-C and repeat the launch command to resume at the first unfinished ID. After all 30 submissions, **Compare scores and export** reveals references and writes `notes/inspection.md`. A positive difference means the manual score was higher. Both files stay local.

## Reproduce the data preparation

After setup, run from the repository root with the virtual environment active.

```bash
python eval/build_index.py --limit 5
python eval/build_index.py
python eval/make_splits.py
python eval/download_videos.py --split dev --limit 30 --dry-run
python eval/download_videos.py --split dev --limit 30
python -m unittest discover -s tests -v
```

The five-row check requests one metadata page. Repeating the full command resumes from private cached pages. The index and verification text stay separate in ignored files. Keep these files, the raw Hub cache and any reference comparisons away from evaluators.

The committed split manifests contain 60 development and 400 held-out IDs. The remaining 2,371 are reserve. The split command verifies the frozen IDs and index hash on rerun. If the viewer changes, stop and check the revision in [METHODOLOGY.md](METHODOLOGY.md). Do not regenerate the manifests to work around a mismatch.

The limit selects a fixed prefix including previously downloaded clips. A repeat run verifies local checksums and retries missing clips within that prefix. Only the first 30 are served for inspection. The review server runs on loopback and uses local files only.
