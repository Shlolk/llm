"""
Chunk novels into semantically meaningful, time-ordered segments with metadata.
This implementation uses paragraph/sentence heuristics and preserves ordering.
"""
from typing import List
from utils import Chunk
import uuid
import os

HAS_NLTK = False
nltk = None


def _ensure_nltk():
    """Try to import/download nltk punkt tokenizer on demand."""
    global HAS_NLTK, nltk
    if HAS_NLTK:
        return
    try:
        import nltk as _nltk
        nltk = _nltk
        try:
            nltk.data.find("tokenizers/punkt")
        except Exception:
            try:
                nltk.download("punkt")
            except Exception:
                pass
        HAS_NLTK = True
    except Exception:
        HAS_NLTK = False


def chunk_by_paragraph_and_sentences(story_id: str, text: str, max_chars: int = 3000) -> List[Chunk]:
    """
    Naive, time-preserving chunker:
    - Splits on double-newline for paragraph boundaries (preserving ordering).
    - Ensures chunk length is bounded by max_chars by splitting paragraphs into sentences.
    - Assigns increasing index numbers so earlier text -> lower index.
    TODO: Replace with semantic segmentation model for better semantic chunking.
    """
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks = []
    index = 0
    for para in paras:
        if len(para) <= max_chars:
            chunks.append(Chunk(id=str(uuid.uuid4()), story_id=story_id, index=index, text=para))
            index += 1
        else:
            # split into sentences and accumulate
            _ensure_nltk()
            if HAS_NLTK:
                try:
                    sents = nltk.tokenize.sent_tokenize(para)
                except Exception:
                    # punkt data may be missing or incompatible; fallback
                    sents = [s.strip() for s in para.replace("\n", " ").split('.') if s.strip()]
            else:
                # fallback naive sentence split
                sents = [s.strip() for s in para.replace("\n", " ").split('.') if s.strip()]
            cur = []
            for s in sents:
                if sum(len(x) for x in cur) + len(s) + 1 > max_chars and cur:
                    chunks.append(Chunk(id=str(uuid.uuid4()), story_id=story_id, index=index, text=" ".join(cur)))
                    index += 1
                    cur = [s]
                else:
                    cur.append(s)
            if cur:
                chunks.append(Chunk(id=str(uuid.uuid4()), story_id=story_id, index=index, text=" ".join(cur)))
                index += 1
    return chunks


def load_and_chunk_novel(story_id: str, novel_path: str) -> List[Chunk]:
    with open(novel_path, "r", encoding="utf-8") as f:
        text = f.read()
    return chunk_by_paragraph_and_sentences(story_id, text)
