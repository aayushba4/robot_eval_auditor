import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'eval'))
from review.server import Handler, ThreadingHTTPServer, Review, checksum


class SyntheticReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        rows = []
        for i in range(30):
            uid = f'ex_{i+1:04}'
            rows.append(dict(id=uid, reward=4, task='Move the cube', path='secret_score.mp4',
                             gpt5_mini_check='SECRET_CHECK'))
            path = root / (uid+'.mp4')
            path.write_bytes(b'synthetic')
            path.with_suffix('.json').write_text(json.dumps(dict(
                sha256=checksum(path), seconds=2, bytes=9, private='SECRET_METADATA')))
        self.create = lambda: Review(rows, root, root)
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.review = self.create()
        self.addCleanup(self.server.server_close)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)

    def call(self, path, data=None, **headers):
        url = f'http://127.0.0.1:{self.server.server_port}'+path
        body = None if data is None else json.dumps(data).encode()
        with urlopen(Request(url, body, {'Content-Type':'application/json', **headers}), timeout=3) as res:
            return res.read().decode()

    def test_blind(self):
        for path in ['/', '/state']:
            self.assertNotRegex(self.call(path), 'secret_score|SECRET|reward|gpt5_mini_check')
        self.assertEqual(set(json.loads(self.call('/state'))),
                         {'done','total','id','task','seconds','bytes','failures'})
        self.assertEqual(self.call('/clips/ex_0001.mp4', Range='bytes=1-3'), 'ynt')
        for route in ['/clips/ex_0031.mp4','/../data/test_index.jsonl','/compare','/notes/inspection.md']:
            with self.assertRaises(HTTPError):
                self.call(route)
        with self.assertRaises(HTTPError):
            self.call('/compare', {})
        with self.assertRaises(HTTPError):
            self.call('/save', dict(id='ex_0001', evidence='', score=1, failure='None'))

    def test_resume_and_compare(self):
        app = self.server.review
        for i in range(29):
            entry = dict(id=app.state()['id'], evidence='Synthetic test', score=4, failure='None')
            self.assertNotIn('reward', json.dumps(app.submit(entry)))
        self.server.review = self.create()
        state = json.loads(self.call('/state'))
        self.assertEqual(state['done'], 29)
        with self.assertRaises(HTTPError):
            self.call('/compare', {})
        entry.update(id=state['id'], score=1, failure='Other')
        self.assertEqual(json.loads(self.call('/save',entry)), {'total':30,'done':30})
        with self.assertRaises(HTTPError):
            self.call('/save', entry)
        report = json.loads(self.call('/compare', {}))['report']
        self.assertEqual(report, app.notes.with_suffix('.md').read_text())
        for text in ['29/30', 'error 0.100', 'more points 1', '-3', 'Other — 1']:
            self.assertIn(text, report)
