"""Freeze IDs using proportional sampling and conservative trajectory groups."""
from collections import Counter, defaultdict
import json
import random
from build_index import DATA, atomic, digest, load_index, require

DIR = DATA / 'splits'
FILES = [DIR / f'{name}_ids.json' for name in ('dev', 'heldout')]
LOCK = DIR / 'index.sha256'


def keys(row):
    return row['source'], row['reward'], (row['source'], row['reward'])


def counts(rows):
    return Counter(k for row in rows for k in keys(row))


def sample(rows):
    rng = random.Random(42)
    target = counts(rows)
    excluded = set()

    def draw(n):
        pool = defaultdict(list)
        for row in rows:
            if row['trajectory'] not in excluded:
                pool[keys(row)].append(row)
        for bucket in pool.values():
            rng.shuffle(bucket)
        result, used = [], Counter()
        for i in range(1, n+1):
            require(pool, 'Insufficient eligible examples')
            # Reward a reduction in squared quota error, weighting both margins.
            def priority(cell):
                return sum(w*(i*target[k]-used[k]*len(rows))
                           for w, k in zip((3, 3, 1), cell)), rng.random()
            cell = max(pool, key=priority)
            row = pool[cell].pop()
            if not pool[cell]:
                del pool[cell]
            result.append(row['id'])
            used.update(cell)
            excluded.add(row['trajectory'])
        return result
    return draw(60), draw(400)


def validate(rows, dev, held):
    by_id = {r['id']: r for r in rows}
    require(len(dev) == 60 and len(held) == 400 and len(set(dev + held)) == 460
            and set(dev + held) <= by_id.keys(), 'Invalid sizes, duplicates or unknown IDs')
    groups = lambda ids: {by_id[x]['trajectory'] for x in ids}
    require(groups(dev).isdisjoint(groups(held)), 'Shared trajectory')
    total = counts(rows)
    for ids in (dev[:30], dev, held):
        actual = counts(by_id[x] for x in ids)
        for k in total:
            require(abs(actual[k]-len(ids)*total[k]/len(rows)) <= 2,
                    'Distribution deviates by more than two examples')
        require(all(actual[k] for k in range(1,6)), 'Missing reward')


def locked():
    rows = load_index()
    require(digest() == LOCK.read_text().strip(), 'Index differs from locked revision')
    ids = tuple(json.loads(p.read_text()) for p in FILES)
    validate(rows, *ids)
    require(ids == sample(rows), 'Manifest differs from seed 42')
    return rows, *ids


if __name__ == '__main__':
    rows = load_index()
    ids = sample(rows)
    validate(rows, *ids)
    require(ids == sample(rows), 'Unstable sampling')
    if LOCK.exists() or any(p.exists() and p.read_text().strip() and json.loads(p.read_text()) != []
                            for p in FILES):
        locked()
        print('Existing manifests verified without changes')
    else:
        for path, values in zip(FILES, ids):
            atomic(path, json.dumps(values, indent=2)+'\n')
        atomic(LOCK, digest()+'\n')
        locked()
    print('Validated 60 development, 400 held-out and', len(rows)-460, 'reserve')
