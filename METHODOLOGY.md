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

## Manual completion rubric

Use RoboReward's five levels from 1 (no success), 2 (minimal progress), 3 (partial completion), 4 (near completion) to 5 (perfect completion). Require observable evidence. Record uncertainty separately. Freeze all 30 judgments before comparing with references. Differences are manual minus reference.

## Run controls and caching

- Use only a confirmed free API tier; if a call may incur cost, stop.
- Require an explicit video-count limit and never exceed it.
- Check the results cache before every potential model call. Store model ID, rubric/prompt version, example ID, raw response, parsed judgment, and any parsing errors locally in `results/` as JSON. Never re-call a cached example under the current rules.
- Commit judgments only after confirming they contain no credentials or raw videos.
- Record any manual observations from development examples in `notes/`.
- After changes, verify the affected script or app. Report how it was verified.

## Locked sample, 2026-12-25 UTC

Hugging Face teetone/RoboReward, default config, test, 2,831 viewer rows.
Viewer revision `469b9af76e8539e8d2ac553b081307738fd92ca5`, video revision `d69d5b92b8f3caee9a616b615b300bdf0d37aef2`.
Index SHA-256 `5f001bcf7a944e9d7d59b4a25e2f7931559ed289a8f735a5adc6edef01c747f1`. IDs encode the one-based row number.
The separate private checks file preserves missing values as null.

Python 3.13 Random(42) shuffles each source × reward bucket in viewer insertion order. At each draw choose the greatest sum of proportional deficits for the next prefix, weighting source and reward margins three times each and the joint cell once. Break ties with the same random stream. Draw 60 development IDs, exclude every represented group, then draw 400 held-out IDs against the original proportions. Reserve the remaining 2,371 by complement. Validate both splits and the first 30 against every marginal and joint quota within two examples and require all five rewards.

Group by source, original split and numeric index, ignoring attempt, score and clip suffixes. For RoboArena group by UUID across letters and views. These are path-based proxies. They may merge different attempts or miss related recordings stored under unrelated keys. Multiple variants may occur within one split or in reserve. The inspection prefix is for rubric development and cannot estimate independent held-out performance.

| Source or reward | Total | First 30 | Dev | Held-out | Reserve |
|---|---:|---:|---:|---:|---:|
| austin_sirius_dataset_converted_externally_to_rlds | 87 | 1 | 2 | 12 | 73 |
| berkeley_autolab_ur5 | 100 | 1 | 2 | 14 | 84 |
| berkeley_fanuc_manipulation | 91 | 1 | 2 | 13 | 76 |
| berkeley_mvp_converted_externally_to_rlds | 71 | 1 | 2 | 10 | 59 |
| berkeley_rpt_converted_externally_to_rlds | 86 | 1 | 2 | 12 | 72 |
| bridge | 100 | 1 | 2 | 14 | 84 |
| cmu_play_fusion | 92 | 1 | 2 | 13 | 77 |
| dlr_edan_shared_control_converted_externally_to_rlds | 19 | 0 | 0 | 3 | 16 |
| droid | 100 | 1 | 2 | 14 | 84 |
| fractal20220817_data | 100 | 1 | 2 | 14 | 84 |
| iamlab_cmu_pickup_insert_converted_externally_to_rlds | 83 | 1 | 2 | 12 | 69 |
| jaco_play | 100 | 1 | 2 | 14 | 84 |
| kaist_nonprehensile_converted_externally_to_rlds | 53 | 0 | 1 | 8 | 44 |
| robo_arena | 1000 | 11 | 21 | 141 | 838 |
| roboturk | 97 | 1 | 2 | 14 | 81 |
| stanford_hydra_dataset_converted_externally_to_rlds | 91 | 1 | 2 | 13 | 76 |
| taco_play | 91 | 1 | 2 | 13 | 76 |
| tokyo_u_lsmo_converted_externally_to_rlds | 71 | 1 | 1 | 10 | 60 |
| ucsd_kitchen_dataset_converted_externally_to_rlds | 95 | 1 | 2 | 13 | 80 |
| ucsd_pick_and_place_dataset_converted_externally_to_rlds | 100 | 1 | 2 | 14 | 84 |
| utokyo_pr2_tabletop_manipulation_converted_externally_to_rlds | 73 | 1 | 2 | 10 | 61 |
| utokyo_xarm_bimanual_converted_externally_to_rlds | 71 | 1 | 2 | 10 | 59 |
| viola | 60 | 0 | 1 | 9 | 50 |
| 1 | 689 | 7 | 15 | 97 | 577 |
| 2 | 641 | 7 | 13 | 91 | 537 |
| 3 | 556 | 6 | 12 | 79 | 465 |
| 4 | 418 | 5 | 9 | 59 | 350 |
| 5 | 527 | 5 | 11 | 74 | 442 |
