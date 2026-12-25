import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'eval'))
from make_splits import sample, validate
import download_videos as downloader


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for i in range(600):
            path = f'test/source{i%2}/{i}.mp4'
            rev = 'a'*40
            self.rows.append(dict(id=str(i), source=f'source{i%2}', reward=i%5+1,
                                  trajectory=str(i//2), path=path, video_revision=rev,
                                  video_url=f'https://huggingface.co/datasets/teetone/RoboReward/resolve/{rev}/{path}'))
        self.dev, self.held = sample(self.rows)

    def test_splits(self):
        self.assertEqual(sample(self.rows), (self.dev, self.held))
        validate(self.rows, self.dev, self.held)
        for bad in [self.dev[:-1], [self.held[0]]+self.dev[1:]]:
            with self.assertRaises(ValueError):
                validate(self.rows, bad, self.held)
        self.rows[int(self.dev[0])]['trajectory'] = self.rows[int(self.held[0])]['trajectory']
        with self.assertRaisesRegex(ValueError, 'trajectory'):
            validate(self.rows, self.dev, self.held)

    def test_cap(self):
        for n in [0, -1, 61]:
            with self.assertRaises(ValueError):
                downloader.select(self.rows, self.dev, self.held, n)
        with patch.object(downloader, 'locked', return_value=(self.rows,self.dev,self.held)), \
             patch.object(downloader, 'transfer') as fetch, \
             patch.object(sys, 'argv', ['download','--split','dev','--limit','3']):
            downloader.main()
            self.assertEqual([c.args[0]['id'] for c in fetch.call_args_list], self.dev[:3])

    def test_heldout(self):
        with self.assertRaisesRegex(ValueError, 'Held-out'):
            downloader.select(self.rows, self.dev, self.held+self.dev[:1], 1)
