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
cp .env.example .env
```

Fill in `GEMINI_API_KEY` locally only when needed. Do not commit it. Do not run paid API calls.

## Project layout

- `AGENTS.md`: mandatory rules for every coding agent.
- `METHODOLOGY.md`: evaluation protocol and rubric.
- `data/raw/`: local downloaded videos; ignored by Git.
- `data/splits/`: committed development and held-out ID manifests.
- `eval/`: future sampling, judging, and export scripts.
- `results/`: cached development judgments in JSON.
- `web/`: future React + Vite audit website.
- `notes/`: manual development-example inspection notes.

## Current status

Step 1: repository skeleton. Both split manifests are empty, and no data, judge calls, or results exist yet. There are no runnable evaluation scripts or web app yet. Read `AGENTS.md` and `METHODOLOGY.md` before starting the next step.
