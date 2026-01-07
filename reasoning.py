"""
Apply HARD vs SOFT contradiction logic and aggregate final decision.

Rules (examples, extendable):
- HARD_CONTRADICTION: direct logical violation.
- SOFT_CONTRADICTION: emotional or situational mismatch.
- NO_CONSTRAINT: insufficient evidence.
Final decision: any HARD -> output 0, else output 1.
"""
"""
Apply HARD vs SOFT contradiction logic and aggregate final decision.

Rules (examples, extendable):
- HARD_CONTRADICTION: direct logical violation.
- SOFT_CONTRADICTION: emotional or situational mismatch.
- NO_CONSTRAINT: insufficient evidence.
Final decision: any HARD -> output 0, else output 1.
"""
from typing import List, Tuple
from utils import Claim, Evidence
import re

HARD = "HARD_CONTRADICTION"
SOFT = "SOFT_CONTRADICTION"
NONE = "NO_CONSTRAINT"


def rule_based_hard_contradiction(claim: Claim, evidence_texts: List[str]) -> bool:
    """
    Example hard rules:
    - Pacifist promise vs. evidence of murder/killing by character.
    - Explicit statement 'cannot X' vs events showing X done.
    TODO: Expand rule set or plug in a formal logic reasoner.
    """
    cl = claim.normalized.lower()
    pacifist_keywords = ["pacifist", "will not kill", "will never kill", "i will not kill", "i won't kill"]
    violent_keywords = ["kill", "murder", "stabbed", "shot", "slaughtered", "assassinated"]
    if any(pk in cl for pk in pacifist_keywords):
        for e in evidence_texts:
            if any(vk in e.lower() for vk in violent_keywords):
                return True
    m = re.search(r"can(?:'| not|not)?\s+([a-z]+)", cl)
    if m:
        action = m.group(1)
        for e in evidence_texts:
            if action and action in e.lower():
                return True
    return False


def rule_based_soft_contradiction(claim: Claim, evidence_texts: List[str]) -> bool:
    """
    Soft contradictions: emotional or situational mismatch heuristics.
    """
    if claim.category == "fear":
        fear_keywords = ["height", "heights", "spider", "spiders", "dark", "darkness", "crowds"]
        for fk in fear_keywords:
            if fk in claim.normalized:
                for e in evidence_texts:
                    if fk in e.lower():
                        return True
    if claim.category == "motivation":
        for e in evidence_texts:
            if "refuses" in e.lower() or "rejects" in e.lower():
                return True
    return False


def classify_claim_contradiction(claim: Claim, evidence_texts: List[str], score: float, hard_threshold: float = 0.5, soft_threshold: float = 0.2) -> str:
    """
    Combine rule-based signals and time-weighted score to classify claim contradiction.
    """
    if rule_based_hard_contradiction(claim, evidence_texts):
        return HARD
    if score >= hard_threshold:
        return SOFT
    if rule_based_soft_contradiction(claim, evidence_texts):
        return SOFT
    return NONE


def aggregate_story_prediction(claim_classifications: List[str]) -> int:
    """
    If any HARD_CONTRADICTION present -> 0 (inconsistent)
    Else -> 1 (consistent)
    """
    if any(c == HARD for c in claim_classifications):
        return 0
    return 1
