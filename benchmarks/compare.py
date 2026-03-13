from collections import defaultdict, deque
from dataclasses import dataclass
from statistics import mean

from src.ratelab.scheduler import Task, TokenBucket, WeightedFairScheduler


@dataclass
class TimedTask:
    task: Task
    enq_t: int


def build_workload(ticks: int = 600):
    arrivals = defaultdict(list)
    for t in range(ticks):
        # skewed input: vision floods queue, others risk starvation under FIFO
        for _ in range(10):
            arrivals[t].append(Task("vision", cost=1))
        arrivals[t].append(Task("control", cost=1))
        arrivals[t].append(Task("logging", cost=1))
    return arrivals


def run_fifo(arrivals, capacity_per_tick=4):
    q = deque()
    served = defaultdict(int)
    lat = defaultdict(list)

    for t in range(max(arrivals.keys()) + 1):
        for task in arrivals[t]:
            q.append(TimedTask(task, t))

        budget = capacity_per_tick
        while budget > 0 and q:
            item = q.popleft()
            served[item.task.tenant] += 1
            lat[item.task.tenant].append(t - item.enq_t)
            budget -= item.task.cost

    return served, lat


def run_weighted(arrivals, capacity_per_tick=4):
    bucket = TokenBucket(rate=capacity_per_tick, capacity=capacity_per_tick)
    sched = WeightedFairScheduler(bucket=bucket, weights={"vision": 3, "control": 2, "logging": 1})

    enq = {"vision": deque(), "control": deque(), "logging": deque()}
    served = defaultdict(int)
    lat = defaultdict(list)

    for t in range(max(arrivals.keys()) + 1):
        for task in arrivals[t]:
            sched.submit(task)
            enq[task.tenant].append(t)

        for _ in range(capacity_per_tick):
            out = sched.dispatch_one(now=float(t))
            if not out:
                break
            served[out.tenant] += 1
            enq_t = enq[out.tenant].popleft()
            lat[out.tenant].append(t - enq_t)

    return served, lat


def summarize(name, served, lat):
    total = sum(served.values()) or 1
    share = {k: round(v / total, 3) for k, v in served.items()}
    p50 = {k: round(mean(v), 2) if v else None for k, v in lat.items()}
    print(f"\n=== {name} ===")
    print("served:", dict(served))
    print("share:", share)
    print("avg_latency_ticks:", p50)


if __name__ == "__main__":
    arrivals = build_workload(800)
    s1, l1 = run_fifo(arrivals)
    s2, l2 = run_weighted(arrivals)
    summarize("FIFO", s1, l1)
    summarize("WeightedFair + TokenBucket", s2, l2)
