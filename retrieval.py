"""
TF-IDF based retrieval index.

This module provides:
- TfidfIndex: builds a TF-IDF matrix over chunk texts and retrieves top-k by cosine similarity.
- build_index(chunks): convenience wrapper that returns a TfidfIndex instance.

TF-IDF is deterministic and works offline (no network/API keys).
"""
from typing import List, Tuple
from backend.utils import Chunk, Claim, Evidence
import numpy as np
import math

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity as sk_cosine
    HAS_SKLEARN = True
except Exception:
    TfidfVectorizer = None
    sk_cosine = None
    HAS_SKLEARN = False


class TfidfIndex:
    """
    TF-IDF index for chunk retrieval.
    - build with a list of Chunk objects
    - query(text, top_k) -> List[(Chunk, score)]
    """
    def __init__(self, chunks: List[Chunk], max_features: int = 20000):
        self.chunks = list(chunks)
        self.texts = [c.text for c in self.chunks]
        if HAS_SKLEARN:
            self.vectorizer = TfidfVectorizer(max_features=max_features)
            self.mat = self.vectorizer.fit_transform(self.texts)
        else:
            # fallback: store raw texts; scoring will use simple substring match
            self.vectorizer = None
            self.mat = None

    def query(self, text: str, top_k: int = 5) -> List[Tuple[Chunk, float]]:
        if HAS_SKLEARN and self.mat is not None:
            qv = self.vectorizer.transform([text])
            sims = sk_cosine(qv, self.mat).flatten()
            idxs = np.argsort(-sims)[:top_k]
            return [(self.chunks[i], float(sims[i])) for i in idxs]
        # fallback heuristic: score by simple normalized overlap
        scores = []
        q = text.lower()
        for c in self.chunks:
            s = c.text.lower()
            score = 0.0
            if q in s:
                score += 1.0
            # token overlap
            qset = set(q.split())
            cset = set(s.split())
            inter = qset.intersection(cset)
            if cset:
                score += len(inter) / (len(cset) + 1e-9)
            scores.append(score)
        idxs = np.argsort(-np.array(scores))[:top_k]
        return [(self.chunks[i], float(scores[i])) for i in idxs]


def build_index(chunks: List[Chunk], method: str = 'tfidf'):
    """Convenience builder. method currently supports 'tfidf'."""
    if method == 'tfidf':
        return TfidfIndex(chunks)
    # fallback to naive index that returns chunks in order
    return TfidfIndex(chunks)
