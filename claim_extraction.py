"""
Claim extraction module.

This file contains two extraction modes:
 - LLM-assisted extraction (if OPENAI_API_KEY is set and `openai` is available).
 - Heuristic extraction fallback (local rule-based) used when LLM is not available.

The LLM path returns a JSON array of atomic claims with categories. The code
never embeds API keys in source; set OPENAI_API_KEY in your environment.
"""
from typing import List
from utils import Claim, normalize_text
import uuid
import re
import os
import json

try:
    import openai
    HAS_OPENAI = True
except Exception:
    openai = None
    HAS_OPENAI = False


CATEGORIES = ["belief", "fear", "motivation", "assumption"]


def split_statements(text: str) -> List[str]:
    """
    Very simple sentence splitter for claims.
    TODO: Replace with a semantic clause splitter or model that extracts atomic claims.
    """
    parts = re.split(r'[;\n]|(?<=\.)\s+', text)
    parts = [p.strip() for p in parts if p.strip()]
    return parts


def classify_claim_text(s: str) -> str:
    """
    Heuristic classification of claim into one of CATEGORIES.
    TODO: Replace with a trained classifier or rule list when available.
    """
    s_l = s.lower()
    if any(w in s_l for w in ["afraid", "fear", "dread", "terrified", "scared"]):
        return "fear"
    if any(w in s_l for w in ["want", "wish", "desire", "seek", "motivat"]):
        return "motivation"
    if any(w in s_l for w in ["believe", "think", "know", "is true", "isn't", "is not"]):
        return "belief"
    if any(w in s_l for w in ["might", "could", "would", "probably", "assume", "assumption"]):
        return "assumption"
    return "belief"


def extract_claims_heuristic(story_id: str, backstory_text: str) -> List[Claim]:
    """
    Extract atomic claims from backstory text using a local heuristic.
    """
    parts = split_statements(backstory_text)
    claims = []
    for p in parts:
        cid = str(uuid.uuid4())
        cat = classify_claim_text(p)
        norm = normalize_text(p)
        claims.append(Claim(id=cid, story_id=story_id, text=p, category=cat, normalized=norm))
    return claims


def _call_llm_extract(backstory_text: str) -> List[dict]:
    """
    Call an LLM to extract atomic claims and categories. Returns a list of
    dicts with keys: text, category.

    This function expects OPENAI_API_KEY to be set in the environment and the
    `openai` package to be installed. It returns an empty list on failure.
    """
    if not HAS_OPENAI or openai is None:
        return []
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return []
    try:
        openai.api_key = api_key
        system = (
            "You are a JSON generator that extracts atomic claims from a backstory. "
            "Given a backstory, return a JSON array where each item is an object"
            " with keys: 'text' (the atomic claim string) and 'category' (one of:"
            " belief, fear, motivation, assumption). Return only valid JSON."
        )
        prompt = (
            "Extract atomic claims from the backstory below. For each claim return its"
            " text and a single category from [belief, fear, motivation, assumption]."
            " Return a JSON array only. Backstory:\n\n" + backstory_text
        )
        resp = openai.ChatCompletion.create(
            model=os.environ.get("OPENAI_MODEL", "gpt-3.5-turbo-16k"),
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=0.0,
            max_tokens=1500,
        )
        text = resp['choices'][0]['message']['content']
        # Try to extract JSON from the response
        try:
            data = json.loads(text)
            if isinstance(data, list):
                # basic validation
                out = []
                for item in data:
                    if not isinstance(item, dict):
                        continue
                    t = item.get('text') or item.get('claim') or item.get('statement')
                    c = item.get('category')
                    if t and c:
                        out.append({'text': t, 'category': c})
                return out
        except Exception:
            # Try to find a JSON substring in text
            try:
                start = text.index('[')
                end = text.rindex(']')
                sub = text[start:end+1]
                data = json.loads(sub)
                out = []
                for item in data:
                    if not isinstance(item, dict):
                        continue
                    t = item.get('text') or item.get('claim') or item.get('statement')
                    c = item.get('category')
                    if t and c:
                        out.append({'text': t, 'category': c})
                return out
            except Exception:
                return []
    except Exception:
        return []


def extract_claims(story_id: str, backstory_text: str) -> List[Claim]:
    """
    Main extraction entrypoint. If an OpenAI key is available and the
    `openai` package is installed, attempt LLM extraction and fall back to the
    heuristic extractor on any failure.
    """
    backstory_text = (backstory_text or "").strip()
    if not backstory_text:
        return []

    # Try LLM if configured
    if HAS_OPENAI and os.environ.get('OPENAI_API_KEY'):
        items = _call_llm_extract(backstory_text)
        claims = []
        for it in items:
            t = it.get('text')
            c = it.get('category')
            if not t:
                continue
            # sanitize category
            c_norm = (c or '').strip().lower()
            if c_norm not in CATEGORIES:
                # try heuristic classification
                c_norm = classify_claim_text(t)
            claims.append(Claim(id=str(uuid.uuid4()), story_id=story_id, text=t, category=c_norm, normalized=normalize_text(t)))
        if claims:
            return claims

    # fallback
    return extract_claims_heuristic(story_id, backstory_text)
