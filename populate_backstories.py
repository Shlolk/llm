# Populate backstories directly from test.csv (for debugging)
import os, csv, re
repo_root = os.path.dirname(os.path.dirname(__file__))
test_csv = os.path.join(repo_root, 'test.csv')
data_root = os.path.join(os.path.dirname(__file__), 'data', 'stories')

def norm(x):
    if not x:
        return ''
    return re.sub(r'\s+', ' ', x.strip().lower())

rows_by_book = {}
with open(test_csv, 'r', encoding='utf-8') as f:
    r = csv.DictReader(f)
    for row in r:
        b = row.get('book_name') or row.get('book') or 'unknown'
        b_norm = norm(b)
        text = (row.get('content') or '')
        if not text:
            text = row.get('caption') or ''
        if not text:
            continue
        rows_by_book.setdefault(b_norm, []).append(text)

for folder in os.listdir(data_root):
    path = os.path.join(data_root, folder)
    if not os.path.isdir(path):
        continue
    bn = norm(folder)
    if bn in rows_by_book:
        backpath = os.path.join(path, 'backstory.txt')
        with open(backpath, 'w', encoding='utf-8') as bf:
            bf.write('\n\n'.join(rows_by_book[bn]))
        print('Wrote', backpath, 'with', len(rows_by_book[bn]), 'items')
