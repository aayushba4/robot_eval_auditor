"""Loopback-only manual scoring. No static directory or arbitrary file routes."""
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
from threading import RLock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build_index import ROOT, atomic, require
from download_videos import CLIPS, checksum, select
from make_splits import locked

FAILURES = ['Wrong object', 'Incorrect placement', 'Grasp failure', 'Incomplete release',
            'Incomplete task sequence', 'Visibility ambiguity', 'Early termination', 'Other', 'None']


class Review:
    def __init__(self, rows, clips, notes):
        self.lock = RLock()
        self.rows = rows
        self.notes = notes / 'inspection.jsonl'
        self.media = {}
        self.info = {}
        for r in rows:
            uid = r['id']
            path = clips / (uid+'.mp4')
            meta = json.loads(path.with_suffix('.json').read_text())
            require(path.is_file() and checksum(path) == meta['sha256'], 'Run downloader again')
            self.media['/clips/'+path.name] = path
            self.info[uid] = dict(seconds=meta['seconds'], bytes=meta['bytes'])
        self.saved = []
        if self.notes.exists():
            for line in self.notes.read_text().splitlines():
                self.saved.append(self.validate(json.loads(line)))

    def state(self):
        n = len(self.saved)
        state = dict(done=n, total=len(self.rows))
        if n < len(self.rows):
            row = self.rows[n]
            uid = row['id']
            state.update(id=uid, task=row['task'], failures=FAILURES, **self.info[uid])
        return state

    def validate(self, entry):
        require(isinstance(entry, dict) and len(self.saved) < len(self.rows)
                and entry.get('id') == self.rows[len(self.saved)]['id']
                and type(entry.get('score')) is int and 1 <= entry['score'] <= 5
                and entry.get('failure') in FAILURES, 'Invalid or stale submission')
        fields = {key: entry.get(key, '') for key in ('evidence', 'uncertainty', 'provenance')}
        require(all(isinstance(v, str) for v in fields.values()) and fields['evidence'].strip(),
                'Evidence required')
        return dict(id=entry['id'], score=entry['score'], failure=entry['failure'], **fields)

    def submit(self, entry):
        updated = self.saved + [self.validate(entry)]
        atomic(self.notes, ''.join(json.dumps(item)+'\n' for item in updated))
        self.saved = updated
        return self.state()

    def compare(self):
        require(len(self.saved) == len(self.rows), 'Review incomplete')
        counts = Counter(x['failure'] for x in self.saved)
        diff = [x['score']-r['reward'] for x, r in zip(self.saved, self.rows)]
        n = len(diff)
        lines = ['# Development inspection', '',
                 f'Exact agreement {diff.count(0)}/{n} ({diff.count(0)/n:.1%})',
                 f'Mean absolute error {sum(map(abs, diff))/n:.3f}',
                 f'Differences of two or more points {sum(abs(d)>=2 for d in diff)}',
                 '', '## Failure types', '']
        lines.extend(f'- {k} — {counts[k]}' for k in FAILURES)
        lines.extend(['', '## Scores', '', '| ID | Manual | Reference | Manual minus reference | Failure |',
                      '|---|---:|---:|---:|---|'])
        for x, r, d in zip(self.saved, self.rows, diff):
            lines.append(f"| {x['id']} | {x['score']} | {r['reward']} | {d:+d} | {x['failure']} |")
        report = '\n'.join(lines)+'\n'
        atomic(self.notes.with_suffix('.md'), report)
        return report


class Handler(BaseHTTPRequestHandler):
    def reply(self, data, kind='application/json', status=200):
        if kind == 'application/json':
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('X-Frame-Options', 'DENY')
        self.end_headers()
        self.wfile.write(data)

    def video(self, path):
        size = path.stat().st_size
        span = self.headers.get('Range')
        start, end = 0, size-1
        if span:
            match = re.fullmatch(r'bytes=(\d+)-(\d*)', span)
            if not match:
                return self.send_error(416)
            start, end = int(match[1]), min(end, int(match[2] or end))
            if start > end:
                return self.send_error(416)
        self.send_response(206 if span else 200)
        if span:
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(end-start+1))
        self.send_header('Content-Type', 'video/mp4')
        self.end_headers()
        with path.open('rb') as f:
            f.seek(start)
            try:
                self.wfile.write(f.read(end-start+1))
            except (BrokenPipeError, ConnectionResetError):
                pass

    def dispatch(self):
        app = self.server.review
        host = f'127.0.0.1:{self.server.server_port}'
        if self.headers.get('Host') != host or self.headers.get('Origin', 'http://'+host) != 'http://'+host:
            return self.send_error(403)
        if self.command == 'GET':
            if self.path == '/':
                return self.reply((HERE/'index.html').read_bytes(), 'text/html; charset=utf-8')
            if self.path in app.media:
                return self.video(app.media[self.path])
            if self.path == '/state':
                with app.lock:
                    return self.reply(app.state())
        elif self.path == '/save' and self.headers.get('Content-Type') == 'application/json':
            try:
                length = int(self.headers.get('Content-Length', '0'))
                require(0 < length <= 65536, 'Invalid size')
                entry = json.loads(self.rfile.read(length))
                with app.lock:
                    return self.reply(app.submit(entry))
            except ValueError:
                return self.send_error(400)
        elif self.path == '/compare':
            with app.lock:
                if len(app.saved) != len(app.rows):
                    return self.send_error(403)
                return self.reply(dict(report=app.compare()))
        self.send_error(404)

    do_GET = do_POST = dispatch


if __name__ == '__main__':
    review = Review(select(*locked(), 30), CLIPS, ROOT/'notes')
    server = ThreadingHTTPServer(('127.0.0.1', 8765), Handler)
    server.review = review
    print('Open http://127.0.0.1:8765/', flush=True)
    server.serve_forever()
