# Evaluation methodology

## Objective

Audit how reliably a video-capable evaluator can judge whether a robot performed the stated task, using observable evidence rather than access to reference labels.

## Data and splits

- Assign each example a stable ID. Commit the ID-only manifests in `data/splits/`.
- Keep development and held-out IDs disjoint. Populate and freeze both splits before inspecting development examples or tuning prompts.
- Use only development examples for manual inspection, rubric refinement, prompt design, and debugging.
- Held-out examples are locked: do not open, download for inspection, or evaluate them under the current repository rules. Any future held-out procedure requires an explicitly authorized protocol change.
- Keep raw videos local under `data/raw/`; never commit raw data or credentials.

## What the judge sees

Allow only the video, the task description (if available from the source), and a standardized judging prompt/rubric. Do not pass full dataset records, reference labels, `reward`, `gpt5_mini_check`, human judgments, or other fields that reveal a reference outcome. Keep reference comparisons separate from model calls.

## Initial rubric (draft)

The proposed rubric is intentionally simple; finalize it on development examples before running a scored audit:

- **Pass:** the stated task is visibly completed.
- **Fail:** the stated task is visibly not completed.
- **Uncertain:** the video or task description does not provide sufficient evidence for a reliable judgment.

Require a short description of the observable evidence that supports the judgment. Do not assume success from intent, motion alone, or missing footage. The final score mapping and any partial-credit rules must be specified before calculating agreement.

## Run controls and caching

- Use only a confirmed free API tier; if a call may incur cost, stop.
- Require an explicit video-count limit and never exceed it.
- Check the results cache before every potential model call. Store model ID, rubric/prompt version, example ID, raw response, parsed judgment, and any parsing errors locally in `results/` as JSON. Never re-call a cached example under the current rules.
- Commit judgments only after confirming they contain no credentials or raw videos.
- Record any manual observations from development examples in `notes/`.
- After changes, verify the affected script or app. Report how it was verified.

## Current status

No datasets have been selected, no splits populated, no evaluator calls made, and no results generated in this checkpoint.
