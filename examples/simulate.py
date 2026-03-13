from collections import Counter
from time import monotonic, sleep

from src.ratelab.scheduler import Task, TokenBucket, WeightedFairScheduler


def main() -> None:
    bucket = TokenBucket(rate=20, capacity=20)
    sched = WeightedFairScheduler(bucket=bucket, weights={"vision": 3, "control": 2, "logging": 1})

    for _ in range(300):
        sched.submit(Task("vision"))
        sched.submit(Task("control"))
        sched.submit(Task("logging"))

    counts = Counter()
    start = monotonic()
    while monotonic() - start < 3.0:
        task = sched.dispatch_one()
        if task:
            counts[task.tenant] += 1
        else:
            sleep(0.01)

    total = sum(counts.values()) or 1
    print("Dispatch counts:", dict(counts))
    print("Share:", {k: round(v / total, 3) for k, v in counts.items()})


if __name__ == "__main__":
    main()
