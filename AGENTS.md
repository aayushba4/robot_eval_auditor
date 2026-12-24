# Rules for this repo
- Never send reference scores (`reward`) or `gpt5_mini_check` text to any evaluator model.
- Never read or open anything listed in data/splits/heldout_ids.json.
- Never commit .env, API keys, or data/raw/.
- Make no paid API calls. Cap any script at the number of videos it is asked for.
- Cache every model response in results/; never re-call the model for a cached example.
- After each change, run the app or script and say how you verified it.
- Explain each change in plain English.
