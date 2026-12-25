"""Fetch only the requested prefix of the locked development manifest."""
import argparse
import hashlib
import json
import os
import shutil
import struct
import time
from build_index import DATA, REPO, atomic, location, require
from make_splits import locked

os.environ['HF_HUB_DISABLE_PROGRESS_BARS'] = '1'
os.environ['HF_HUB_DISABLE_XET'] = '1'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
from huggingface_hub import hf_hub_download

RAW = DATA / 'raw'
CLIPS = RAW / 'clips'


def select(rows, dev, held, limit):
    require(0 < limit <= len(dev), 'Limit must be between 1 and 60')
    by_id = {r['id']: r for r in rows}
    selected = []
    for uid in dev[:limit]:
        require(uid not in held, 'Held-out access forbidden')
        r = by_id[uid]
        require(location(r['video_url']) == (r['video_revision'], r['path'], r['source']),
                'Invalid media path')
        selected.append(r)
    return selected


def duration(path):
    # Read only the ISO BMFF movie header, skipping encoded media.
    with path.open('rb') as f:
        while header := f.read(8):
            size, kind = struct.unpack('>I4s', header)
            if kind == b'moov':
                continue
            if kind == b'mvhd':
                wide = f.read(4)[0] == 1
                f.seek(16 if wide else 8, 1)
                rate, ticks = struct.unpack('>IQ' if wide else '>II', f.read(12 if wide else 8))
                return round(ticks/rate, 3) if rate else None
            if size == 1:
                size = struct.unpack('>Q', f.read(8))[0] - 8
            if size < 8:
                return None
            f.seek(size-8, 1)


def checksum(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def transfer(row, dry):
    uid = row['id']
    path = CLIPS / (uid+'.mp4')
    info = path.with_suffix('.json')
    if path.is_file() and info.exists():
        record = json.loads(info.read_text())
        if record['sha256'] == checksum(path):
            print(uid, 'cached', record['bytes'])
            return
    result = hf_hub_download(REPO, row['path'], repo_type='dataset', token=False,
                             revision=row['video_revision'], cache_dir=RAW/'hub', dry_run=dry)
    if dry:
        print(uid, 'planned bytes', result.file_size)
        return
    tmp = path.with_suffix('.part')
    shutil.copyfile(result, tmp)
    size = tmp.stat().st_size
    with tmp.open('rb') as f:
        require(f.read(8)[4:] == b'ftyp', 'Invalid MP4')
    record = dict(bytes=size, seconds=duration(tmp), sha256=checksum(tmp))
    tmp.replace(path)
    atomic(info, json.dumps(record))
    print(uid, size, record['seconds'], flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--split', choices=['dev'], required=True)
    parser.add_argument('--limit', type=int, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    plan = select(*locked(), args.limit)
    CLIPS.mkdir(parents=True, exist_ok=True)
    failed = []
    for row in plan:
        for attempt in range(3):
            try:
                transfer(row, args.dry_run)
                break
            except Exception as error:
                if args.dry_run:
                    print(row['id'], 'planned, size unavailable', type(error).__name__)
                    break
                if attempt == 2:
                    failed.append(row['id'])
                    print(row['id'], type(error).__name__)
                else:
                    time.sleep(2**attempt)
    if failed:
        raise SystemExit(f'Retry the same command for {failed}')


if __name__ == '__main__':
    main()
