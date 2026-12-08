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
