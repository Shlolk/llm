"""
Utilities, dataclasses and small helpers used across the project.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any
import re


@dataclass
class Story:
    story_id: str
    novel_path: str
    backstory_path: str


@dataclass
class Chunk:
    id: str
    story_id: str
    index: int  # chronological order index (0 = earliest)
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Claim:
    id: str
    story_id: str
    text: str
    category: str  # one of: belief, fear, motivation, assumption
    normalized: str = ""  # normalized logical form (optional)


@dataclass
class Evidence:
    chunk: Chunk
    similarity: float
    score: float  # time-weighted score


def normalize_text(s: str) -> str:
    s = s.strip()
    s = s.lower()
    s = re.sub(r'\s+', ' ', s)
    return s
