# Benchmark Verification (On-Demand)

- **Load when:** Measuring, trusting, or reporting any latency, throughput, memory, speedup, regression, or eval metric.
- **Skip when:** Verifying functional correctness with no performance or evaluation metric.

Answer all seven questions from real runs before trusting or reporting a number.

## 1. Seven-Question Benchmark Checklist

1. **Limiter:** What limits this number right now, and why is it not twice as fast?
2. **Production tuning:** Did both sides run with production-equivalent flags, warmup, and config?
3. **Physical sanity:** Does the number respect hardware limits (disk I/O, network, CPU, memory)?
4. **Correctness:** Did timed runs emit zero errors and verified non-empty output?
5. **Repeatability:** Does the delta hold across **`≥ 5` alternating runs** (report `N ≥ 5`, median, and range)?
6. **End-to-end relevance:** Does the measured path affect wall-clock or resource budgets users wait on?
7. **Timed region integrity:** Did the intended work run inside the timed region (not cached or dead-code-eliminated)?

## 2. Verdict Rules

Return exactly one verdict: `faster`, `slower`, `no measurable difference`, or `inconclusive`, with `N ≥ 5`, median, range, and identified limiter.

- Return `inconclusive` if the limiter is unknown, one side ran untuned, errors occurred, `N < 5`, or delta sits inside noise.
- Never extrapolate a microbenchmark into an end-to-end claim without measuring the end-to-end path.
- Never relax a benchmark budget, threshold, or allowlist unilaterally; require verifier proof plus coordinator or human sign-off per [Ship and PR](../playbooks/ship-and-pr.md).
- For high-stakes claims or multi-iteration hillclimbs, dispatch an independent benchmark auditor per [Agent Dispatch](../../../agent-dispatch/SKILL.md) to inspect the harness, raw samples, and seven answers.
