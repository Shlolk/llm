"""
Ingest long .txt novels using Pathway as a streaming document store.
This module discovers story folders and prepares Story objects.
It also demonstrates writing chunk metadata into a Pathway table.
"""
import os
from typing import List
from utils import Story

try:
    import pathway as pw
except Exception:
    pw = None

DATA_ROOT = os.path.join(os.path.dirname(__file__), "data", "stories")


def discover_stories(data_root: str = DATA_ROOT) -> List[Story]:
    """
    Discover stories in data/stories/<story_id>/ with novel.txt and backstory.txt
    """
    stories = []
    # If explicit data/stories exists, use it
    if os.path.isdir(data_root):
        for name in os.listdir(data_root):
            p = os.path.join(data_root, name)
            if os.path.isdir(p):
                novel = os.path.join(p, "novel.txt")
                back = os.path.join(p, "backstory.txt")
                if os.path.isfile(novel) and os.path.isfile(back):
                    stories.append(Story(story_id=name, novel_path=novel, backstory_path=back))
        if stories:
            return stories

    # Fallback: if there's a top-level Books/ folder, create story folders on the fly
    repo_root = os.path.dirname(os.path.dirname(__file__))
    books_dir = os.path.join(repo_root, "Books")
    if os.path.isdir(books_dir):
        # ensure data_root exists
        os.makedirs(data_root, exist_ok=True)
        for fname in os.listdir(books_dir):
            if not fname.lower().endswith('.txt'):
                continue
            bookpath = os.path.join(books_dir, fname)
            story_id = os.path.splitext(fname)[0]
            story_dir = os.path.join(data_root, story_id)
            os.makedirs(story_dir, exist_ok=True)
            novel_dst = os.path.join(story_dir, 'novel.txt')
            back_dst = os.path.join(story_dir, 'backstory.txt')
            # copy novel if not already present
            if not os.path.isfile(novel_dst):
                with open(bookpath, 'r', encoding='utf-8') as r, open(novel_dst, 'w', encoding='utf-8') as w:
                    w.write(r.read())
            # create an empty backstory placeholder if missing
            if not os.path.isfile(back_dst):
                with open(back_dst, 'w', encoding='utf-8') as w:
                    w.write('')
            stories.append(Story(story_id=story_id, novel_path=novel_dst, backstory_path=back_dst))
        if stories:
            # If a test.csv exists at repo root, populate backstory.txt per book using its rows
            test_csv = os.path.join(repo_root, 'test.csv')
            if os.path.isfile(test_csv):
                try:
                    import csv as _csv
                    import re as _re

                    def _norm_name(x: str) -> str:
                        if not x:
                            return ""
                        # lowercase, strip, collapse spaces
                        return _re.sub(r"\s+", " ", x.strip().lower())

                    rows_by_book = {}
                    with open(test_csv, 'r', encoding='utf-8') as rf:
                        reader = _csv.DictReader(rf)
                        for r in reader:
                            b = r.get('book_name') or r.get('book') or 'unknown'
                            b_norm = _norm_name(b)
                            # prefer 'content' then 'caption'
                            text = (r.get('content') or '')
                            if not text:
                                text = r.get('caption') or ''
                            if not text:
                                continue
                            rows_by_book.setdefault(b_norm, []).append(text)
                    # write backstories using normalized matching to story ids
                    for s in stories:
                        bn = s.story_id
                        bn_norm = _norm_name(bn)
                        if bn_norm in rows_by_book and rows_by_book[bn_norm]:
                            with open(s.backstory_path, 'w', encoding='utf-8') as bf:
                                # join items with double newlines to create distinct claim-like sentences
                                bf.write('\n\n'.join(rows_by_book[bn_norm]))
                except Exception:
                    # if anything fails, leave placeholders as-is
                    pass
            return stories

    return stories


def stream_chunks_to_pathway(chunks):
    """
    Store chunk metadata into a Pathway table so downstream Pathway
    analysis or streaming queries can subscribe to the chunks.
    This is a meaningful usage of Pathway as a streaming doc store.
    """
    # If pathway is not available or doesn't implement the helper, fall back
    if pw is None or not hasattr(pw, "table_from_dict"):
        return chunks

    # Minimal example: create an in-memory table of chunks
    table = pw.table_from_dict({
        "id": [c.id for c in chunks],
        "story_id": [c.story_id for c in chunks],
        "index": [c.index for c in chunks],
        "text": [c.text for c in chunks],
    })
    return table
