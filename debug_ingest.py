# Debug script: show normalized book names from test.csv and story folders
import os, csv, re
repo_root = os.path.dirname(os.path.dirname(__file__))
test_csv = os.path.join(repo_root, 'test.csv')
data_root = os.path.join(os.path.dirname(__file__), 'data', 'stories')

def norm(x):
    if not x:
        return ''
    return re.sub(r'\s+', ' ', x.strip().lower())

print('test_csv:', test_csv, 'exists?', os.path.isfile(test_csv))
books = {}
if os.path.isfile(test_csv):
    with open(test_csv, 'r', encoding='utf-8') as f:
        r = csv.DictReader(f)
        for row in r:
            b = row.get('book_name') or row.get('book') or 'unknown'
            bn = norm(b)
            books.setdefault(bn, 0)
            books[bn] += 1
print('unique normalized book names from test.csv:')
for k,v in books.items():
    print(f"  '{k}' : {v} rows")

print('\nExisting story folders under data/stories:')
if os.path.isdir(data_root):
    for name in os.listdir(data_root):
        p = os.path.join(data_root, name)
        if os.path.isdir(p):
            print('  original:', name, 'normalized:', norm(name))
else:
    print('  data/stories does not exist')
