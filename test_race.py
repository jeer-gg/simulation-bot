import unittest, math
from race import select, quality
class RaceTests(unittest.TestCase):
    def test_reproducible(self): self.assertEqual(select(42),select(42))
    def test_seeds(self):
        for seed in (1,42,152,387,751):
            d=select(seed,12)
            self.assertTrue(quality(d)); self.assertEqual(len(d['frames']),288)
            self.assertEqual(sorted(d['order']),list(range(6)))
            self.assertTrue(all(math.isfinite(v) for f in d['frames'] for p in f for v in p))
            self.assertTrue(all(abs(p[0])<3.35 for f in d['frames'] for p in f))
            self.assertEqual(len(d['rotations']),288)
            for row in d['rotations']:
                for q in row: self.assertAlmostEqual(sum(v*v for v in q),1,places=4)
if __name__=='__main__': unittest.main()
