# Measuring actual savings

The goal is more completed work per subscription cycle, not an impressive token-compression percentage.

Record a baseline for several representative tasks before enabling optimizations:
- task category and acceptance tests
- selected model and reasoning setting
- official five-hour and weekly quota remaining before/after
- elapsed time, retries and whether the result passed tests
- RTK gain output, where applicable

Then repeat comparable tasks with Codex Economy and RTK enabled. Compare the **change in official quota per successful task**. RTK gain estimates shell-output savings, not total reasoning usage or billable quota. Provider accounting can be rounded, shared across surfaces, or affected by unrelated concurrent usage. Avoid comparing across resets.

For a seven-day cycle, a user who normally exhausts quota in two days needs roughly 71.4% less quota per day to sustain the same work volume. This is a target, not a benchmark.

Use the default 20% weekly reserve as a starting policy. Refresh the manual quota observation before each guarded launch; it expires after 30 minutes. The daily target is advisory, not an enforced cap.

Report results as a small table of successful tasks, quota deltas, time and failure rates. Never post account screenshots or credentials containing personal data.

## Didban focused-edit trial

The task fixed a report parser that accepted unquoted `NaN` timestamps before
caching the response. The editable file was `studio/ai.py`, the read-only
reference was `studio/rubric.py`, and the independent acceptance test was
`tests/test_studio.py`. The test reproduced the bug on the original code and
also checked that ordinary report text may contain the words “NaN” and “Infinity”.

| Run | Model requests | Provider-reported input / output tokens | Wall time | Outcome |
| --- | ---: | ---: | ---: | --- |
| Original Studio incident | 16 | unavailable | unavailable | Discovery ended with zero writes or tests |
| Focused routing with the existing Cloudflare settings | 3 | 34,669 / 12,288 | 261 s | Three truncated responses |
| Focused routing with GPT-OSS 20B on low reasoning | 1 | 11,276 / 852 | 50 s | Review rejected a substring check that would also reject valid text |
| Same route with the precise parser requirement | 1 | 11,330 / 175 | 95 s | Git and Ruff passed, Docker baseline failed, candidate passed, Studio wrote and verified one file |

The successful run spent about nine seconds producing and checking the
proposal. Its wall time includes waiting for exact-patch approval and
first-time dependency setup. Docker collected 22 tests, passed 21, and skipped
the media test because its external binaries were absent. This run used an
isolated checkout and pinned the model in the trial configuration. The final
instruction was narrower than the original open-ended task. The result
demonstrates that the focused path can finish a real repair. It leaves
general token savings and a controlled comparison with standalone Aider
unmeasured.
