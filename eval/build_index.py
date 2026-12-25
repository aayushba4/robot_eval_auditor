"""Index viewer metadata without accessing media."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.parse import unquote, urlsplit

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
REPO = 'teetone/RoboReward'
TOTAL = 2831
INDEX = DATA / 'test_index.jsonl'
META = DATA / 'test_metadata.json'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def atomic(path, content):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(content, encoding='utf8')
    tmp.replace(path)


def fetch(offset):
    for attempt in range(5):
        try:
            response = requests.get('https://datasets-server.huggingface.co/rows',
                                    params=dict(dataset=REPO, config='default', split='test',
                                                offset=offset, length=100), timeout=(10, 60))
            response.raise_for_status()
            return response.headers.get('x-revision'), response.json()
        except requests.RequestException as error:
            if attempt == 4:
                raise
            headers = getattr(error.response, 'headers', {})
            time.sleep(max(2 ** attempt, int(headers.get('Retry-After', '0'))))


def location(url):
    parsed = urlsplit(url)
    match = re.fullmatch(r'/datasets/teetone/RoboReward/resolve/([a-f0-9]{40})/(test/([^/]+)/[^/]+\.mp4)',
                         unquote(parsed.path))
    require(parsed.scheme == 'https' and parsed.netloc == 'huggingface.co' and match
            and match[3] not in ('.', '..'), 'Unexpected video URL structure')
    return match.groups()


def trajectory(path, source):
    stem = Path(path).stem
    if source == 'robo_arena':
        match = re.fullmatch(r'([a-f0-9-]{36})_.*', stem)
    else:
        match = re.fullmatch(re.escape(source) + r'_originalsplit_((?:train|test|val)_index_[0-9]+)(?:_.*)?', stem)
    require(match, 'Unrecognized trajectory pattern')
    return source + '/' + match[1]


def parse(item, i):
    row = item['row']
    require(item['row_idx'] == i and not item['truncated_cells']
            and set(row) == {'video', 'task', 'reward', 'gpt5_mini_check'}
            and type(row['reward']) is int and row['reward'] in range(1, 6)
            and isinstance(row['task'], str) and row['task'].strip()
            and isinstance(row['gpt5_mini_check'], (str, type(None))), f'Invalid viewer row at offset {i}')
    url = row['video']['src']
    revision, path, source = location(url)
    base = dict(id=f'ex_{i+1:04}', row_index=i)
    return (dict(**base, task=row['task'], reward=row['reward'], video_url=url,
                 video_revision=revision, path=path, source=source, trajectory=trajectory(path, source)),
            dict(**base, gpt5_mini_check=row['gpt5_mini_check']))


def digest():
    return hashlib.sha256(INDEX.read_bytes()).hexdigest()


def load_index():
    meta = json.loads(META.read_text())
    require(digest() == meta['sha256'], 'Index hash mismatch')
    rows = [json.loads(line) for line in INDEX.read_text().splitlines()]
    require(len(rows) == TOTAL and all(r['id'] == f'ex_{i+1:04}' for i, r in enumerate(rows)),
            'Incomplete or duplicate index')
    return rows


def build(limit):
    cache = DATA / 'test_pages'
    cache.mkdir(exist_ok=True)
    rows, checks = [], []
    for offset in range(0, limit, 100):
        page = cache / f'{offset}.json'
        if page.exists():
            rev, payload = json.loads(page.read_text())
        else:
            rev, payload = fetch(offset)
        if offset == 0:
            revision = rev
        require(revision == rev and not payload['partial'] and payload['num_rows_total'] == TOTAL
                and len(payload['rows']) == min(100, TOTAL-offset),
                f'Expected {TOTAL} rows, consistent revision and complete pages at {offset}')
        for item in payload['rows'][:limit-offset]:
            row, check = parse(item, len(rows))
            rows.append(row)
            checks.append(check)
        if not page.exists():
            atomic(page, json.dumps([rev, payload]))
            time.sleep(.25)
    print(len(rows), 'rows;', len(rows)-len({r['path'] for r in rows}), 'reused paths')
    require(len({r['path'] for r in rows}) == len(rows), 'Duplicate video path')
    if limit == TOTAL:
        for key in ('source', 'reward'):
            print(key, sorted(Counter(r[key] for r in rows).items()))
        for path, records in [(INDEX, rows), (DATA/'test_checks.jsonl', checks)]:
            atomic(path, ''.join(json.dumps(r, sort_keys=True)+'\n' for r in records))
        meta = dict(viewer_revision=revision, sha256=digest(),
                    video_revisions=sorted({r['video_revision'] for r in rows}))
        atomic(META, json.dumps(meta, indent=2))
        print(meta)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, default=TOTAL)
    limit = parser.parse_args().limit
    require(0 < limit <= TOTAL, 'Invalid row limit')
    build(limit)
