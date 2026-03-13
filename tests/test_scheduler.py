import unittest

from src.ratelab.scheduler import Task, TokenBucket, WeightedFairScheduler


class SchedulerTests(unittest.TestCase):
    def test_unknown_tenant_rejected(self):
        s = WeightedFairScheduler(TokenBucket(10, 10), {"a": 1})
        self.assertFalse(s.submit(Task("b")))

    def test_dispatch_respects_bucket(self):
        b = TokenBucket(rate=1, capacity=1)
        s = WeightedFairScheduler(b, {"a": 1})
        s.submit(Task("a", cost=1))
        s.submit(Task("a", cost=1))
        self.assertIsNotNone(s.dispatch_one())
        # likely empty tokens immediately
        self.assertIsNone(s.dispatch_one())

    def test_weighted_fairness_shape(self):
        b = TokenBucket(rate=1000, capacity=1000)
        s = WeightedFairScheduler(b, {"x": 3, "y": 1})
        for _ in range(200):
            s.submit(Task("x"))
            s.submit(Task("y"))

        x = y = 0
        for _ in range(300):
            t = s.dispatch_one(now=0.0)
            if not t:
                continue
            if t.tenant == "x":
                x += 1
            else:
                y += 1

        self.assertGreater(x, y)
        ratio = x / max(1, y)
        self.assertGreaterEqual(ratio, 2.0)


if __name__ == "__main__":
    unittest.main()
