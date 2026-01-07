# Narrative Consistency Checker (Track A) - Hackathon

This repository contains a reproducible, rule-based system that checks whether a
hypothetical character backstory is logically consistent with a full-length novel.

Key properties:
- Treats consistency as constraint satisfaction (claims vs evidence).
- Uses Pathway as a streaming document store when available.
- Handles very long novels by chunking into time-ordered segments (no summarization).

Run the pipeline:

```powershell
cd <repo-root>\backend
python main.py
```

Place stories in `data/stories/<story_id>/novel.txt` and `data/stories/<story_id>/backstory.txt`.
Output: `results.csv` with columns `StoryID,Prediction` (1 = consistent, 0 = contradicts).

Notes:
- The system is intentionally rule-based and contains TODO markers where you may
  plug in real embeddings or claim-extraction models.
- If `pathway` or `nltk` aren't installed the code will fall back to lightweight heuristics so
  `python main.py` remains runnable.
