"""
Main runner script to run the full pipeline end-to-end.

Pipeline steps:
1. Discover stories
2. Ingest & chunk novels (Pathway streaming store integration)
3. Index chunks (vector store)
4. Extract claims from backstory
5. Retrieve evidence, compute time-weighted scores
6. Classify contradictions and aggregate final binary decision
7. Write results.csv with columns: StoryID, Prediction
"""
import os
import sys
import csv
# Ensure repo root is on sys.path so local modules import reliably when running as a script
repo_root = os.path.dirname(os.path.dirname(__file__))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from backend.ingestion import discover_stories, stream_chunks_to_pathway
from backend.chunking import load_and_chunk_novel
from backend.claim_extraction import extract_claims
from backend.retrieval import build_index
from backend.scoring import compute_time_weighted_score
from backend.reasoning import classify_claim_contradiction, aggregate_story_prediction
from backend.utils import Chunk, Claim, Evidence

RESULTS_CSV = os.path.join(os.path.dirname(__file__), "results.csv")


def run_for_story(story):
    # 1) Chunk the novel
    print(f"[run] Processing story {story.story_id}")
    chunks = load_and_chunk_novel(story.story_id, story.novel_path)
    total_chunks = len(chunks)
    print(f"[run] Created {total_chunks} chunks")

    # 2) Stream chunks into Pathway (lightweight example)
    pw_table = stream_chunks_to_pathway(chunks)

    # 3) Build vector index
    idx = build_index(chunks)  # uses dummy embedding by default

    # 4) Extract claims from backstory
    with open(story.backstory_path, "r", encoding="utf-8") as f:
        backtext = f.read()
    claims = extract_claims(story.story_id, backtext)
    print(f"[run] Extracted {len(claims)} claims")

    claim_classifications = []
    for claim in claims:
        # 5) Retrieve relevant narrative evidence for each claim
        results = idx.query(claim.text, top_k=8)  # list of (Chunk, similarity)
        evidence_objs = [Evidence(chunk=r[0], similarity=r[1], score=0.0) for r in results]

        # 6) Apply time-weighted scoring
        score = compute_time_weighted_score(evidence_objs, total_chunks)

        # 7) Classify each claim as HARD, SOFT, NO_CONSTRAINT
        evidence_texts = [e.chunk.text for e in evidence_objs]
        classification = classify_claim_contradiction(claim, evidence_texts, score)
        claim_classifications.append(classification)

    # 8) Aggregate results into final binary prediction
    prediction = aggregate_story_prediction(claim_classifications)
    return prediction


def main():
    stories = discover_stories()
    if not stories:
        print("No stories found in data/stories. Create folders like data/stories/<id>/novel.txt and backstory.txt")
        return
    rows = []
    for s in stories:
        pred = run_for_story(s)
        rows.append((s.story_id, pred))
    # Write results.csv
    with open(RESULTS_CSV, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["StoryID", "Prediction"])
        for r in rows:
            writer.writerow([r[0], r[1]])
    print(f"[main] Wrote {RESULTS_CSV}")


if __name__ == "__main__":
    main()
