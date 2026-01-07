"""
Apply time-weighted scoring to evidence for each claim.

Core idea:
- Earlier commitments and repeated behaviors carry higher weight.
- Single or late events carry lower weight.
- Explicit promises increase weight for contradiction detection.
"""
"""
Apply time-weighted scoring to evidence for each claim.

Core idea:
- Earlier commitments and repeated behaviors carry higher weight.
- Single or late events carry lower weight.
- Explicit promises increase weight for contradiction detection.
"""
from typing import List
from utils import Claim, Evidence, Chunk
import math


def time_decay_weight(chunk_index: int, total_chunks: int, decay_base: float = 0.9) -> float:
    """
    Assign higher weight to earlier chunks.
    Example: weight = decay_base^(chunk_index), then normalized so earliest has highest.
    Since index 0 is earliest, earlier index -> larger weight.
    """
    exponent = chunk_index  # 0 is earliest
    w = decay_base ** exponent
    return w


def repetition_boost(count: int) -> float:
    """
    Reward repeated mentions. Simple log boost.
    """
    if count <= 1:
        return 1.0
    return 1.0 + math.log(count)


def detect_promise_in_chunk(chunk: Chunk) -> bool:
    """
    Rule-based promise detection: looks for keywords signalling promises/commitments.
    """
    txt = chunk.text.lower()
    kw = ["i promise", "i vow", "i swear", "i will never", "i will not", "never again", "vowed", "swore", "pledged"]
    return any(k in txt for k in kw)


def compute_time_weighted_score(evidence_list: List[Evidence], total_chunks: int) -> float:
    """
    Combine evidence similarity, time decay, repetition, and promise signals into a single score.
    """
    # count repeats by chunk id
    counts = {}
    for ev in evidence_list:
        counts[ev.chunk.id] = counts.get(ev.chunk.id, 0) + 1

    total = 0.0
    for ev in evidence_list:
        tweight = time_decay_weight(ev.chunk.index, total_chunks)
        rboost = repetition_boost(counts.get(ev.chunk.id,1))
        pboost = 1.5 if detect_promise_in_chunk(ev.chunk) else 1.0
        contrib = ev.similarity * tweight * rboost * pboost
        total += contrib
    if len(evidence_list) == 0:
        return 0.0
    return total / len(evidence_list)
