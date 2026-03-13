from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from time import monotonic
from typing import Deque, Dict, List, Optional


@dataclass
class Task:
    tenant: str
    cost: int = 1
    payload: Optional[dict] = None


class TokenBucket:
    """Simple token bucket.

    rate: tokens per second
    capacity: max tokens
    """

    def __init__(self, rate: float, capacity: float):
        if rate <= 0 or capacity <= 0:
            raise ValueError("rate and capacity must be > 0")
        self.rate = float(rate)
        self.capacity = float(capacity)
        self.tokens = float(capacity)
        self.last = monotonic()

    def _refill(self, now: Optional[float] = None) -> None:
        now = monotonic() if now is None else now
        dt = max(0.0, now - self.last)
        self.last = now
        self.tokens = min(self.capacity, self.tokens + dt * self.rate)

    def consume(self, amount: float, now: Optional[float] = None) -> bool:
        if amount <= 0:
            return True
        self._refill(now)
        if self.tokens >= amount:
            self.tokens -= amount
            return True
        return False


class WeightedFairScheduler:
    """Weighted round-robin scheduler with token bucket enforcement.

    This approximates fairness by visiting each tenant proportional to its
    configured weight, then dispatching one task if available and permitted.
    """

    def __init__(self, bucket: TokenBucket, weights: Dict[str, int], max_queue_per_tenant: int = 1000):
        if not weights:
            raise ValueError("weights must not be empty")
        self.bucket = bucket
        self.weights = {k: max(1, int(v)) for k, v in weights.items()}
        self.queues: Dict[str, Deque[Task]] = {k: deque() for k in self.weights}
        self.order: List[str] = []
        for tenant, w in self.weights.items():
            self.order.extend([tenant] * w)
        self.cursor = 0
        self.max_q = max_queue_per_tenant

    def submit(self, task: Task) -> bool:
        if task.tenant not in self.queues:
            return False
        q = self.queues[task.tenant]
        if len(q) >= self.max_q:
            return False
        q.append(task)
        return True

    def pending(self) -> int:
        return sum(len(q) for q in self.queues.values())

    def dispatch_one(self, now: Optional[float] = None) -> Optional[Task]:
        if self.pending() == 0:
            return None

        n = len(self.order)
        checked = 0

        while checked < n:
            tenant = self.order[self.cursor]
            self.cursor = (self.cursor + 1) % n
            checked += 1

            q = self.queues[tenant]
            if not q:
                continue

            task = q[0]
            if not self.bucket.consume(task.cost, now=now):
                return None

            q.popleft()
            return task

        return None
