# Research Lab: Practical Algorithm Solutions

This repository tracks focused research-style coding problems and production-minded solutions.

## Solution #1 — Rate-Limit-Aware Task Scheduler

### Problem
When multiple clients/jobs share a strict API rate limit, naive FIFO or fixed-priority queues often cause:
- starvation of low-priority jobs,
- bursty retries,
- unstable latency under load.

### Goal
Build a scheduler that is:
- **rate-limit compliant** (token bucket),
- **fair** (weighted deficit round-robin),
- **stable under pressure** (bounded queue + retry backoff hook).

### What’s implemented
- `TokenBucket` for hard throughput control
- `WeightedFairScheduler` for fair service across tenants
- deterministic simulation script to inspect dispatch behavior
- unit tests for fairness + safety properties

## Quick start

```bash
PYTHONPATH=. python3 -m examples.simulate
python3 -m unittest discover -s tests -v
PYTHONPATH=. python3 benchmarks/compare.py
```

## Benchmark snapshot

Under a skewed flood workload (`vision` overproducing), benchmark comparison:

- **FIFO share:** vision 83.4%, control 8.3%, logging 8.3%
- **WeightedFair + TokenBucket share:** vision 56.2%, control 25.0%, logging 18.8%

This demonstrates anti-starvation behavior and policy-driven fairness under the same global throughput cap.

## Why this is useful
This pattern is directly applicable to:
- robotics telemetry uplink batching
- multi-model AI API brokers
- edge devices with shared cloud quotas
- any multi-tenant worker pool under external limits

## Roadmap
- [ ] Dynamic weight adaptation from observed SLA misses
- [ ] Deadline-aware queue discipline
- [ ] Distributed token leasing across nodes

---
Maintained by Astra + Thomas.
