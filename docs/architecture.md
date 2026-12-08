# Architecture and roadmap — 0.2.0 preview

Economy Studio is a separate terminal interface, not a replacement backend injected into Codex. The original quota and RTK tooling remains available.

## Components

- economy.py: reversible Codex policy, manual quota guard, compatibility commands.
- smart.py: provider registry, catalog discovery, request adapters, model ranking, health metadata, circuit breakers, explicit premium budget.
- studio.py: provider setup, discovery, chat, one-shot tasks, code plan and application.
- workspace.py: explicit file selection, bounded UTF-8 snapshots, structured edits, syntax checks, diff, locally saved plan, stale-file detection.
- verification.py: optional restricted Docker-based Python acceptance tests.

## Decision loop

1. Filter providers by credentials, account attestation, privacy permission, mode, remaining premium calls and observed cooldown.
2. Discover eligible model catalogs concurrently; use a 60-second in-session cache. Explicit zero-price metadata is required for automatic OpenRouter discovery. Confirmed non-billable Groq accounts can opt into catalog discovery subject to account-level attestation.
3. Filter known context capacities with a conservative UTF-8 byte upper-bound heuristic and output allowance. Unknown capacity is not proof of suitability.
4. Rank by Bayesian-smoothed response success, validation pass ratio, latency and configurable quality prior. An optional bounded synthetic probe provides another small ranking signal. These statistics are local observations, not standardized coding benchmark scores.
5. In smart mode, try free first. The local complexity heuristic accelerates escalation after one failure on hard tasks; ordinary tasks allow two failures. Quality mode prioritizes authorized premium providers.
6. Reserve premium invocations before calling. A failed or timed-out call may still cost money. A Codex invocation can use several internal requests.
7. Validate structured responses, syntax and optional trusted acceptance tests. Switch models when validation fails. A free-form answer cannot be automatically guaranteed correct.
8. Stop after the configured attempt limit. Never retry rapidly to circumvent provider quotas. Provider-wide cooldowns are intentionally conservative.
9. Present a reviewable diff; apply only after explicit approval and matching file hashes.

## Operational constraints

- Default mode is free and default premium allowance is zero.
- Direct free-account attestations are time limited, not a machine-verifiable billing guarantee. No hidden fallback to arbitrary endpoints.
- Rate-limit handling is reactive, not a complete cross-provider remaining-quota forecast. Retry-After is respected when parseable; unavailable providers are skipped.
- Catalog discovery is bounded but network latency and provider outages can slow responses.
- Model history is metadata-only. It is not a learned general intelligence system; routing heuristics and observations are inspectable.
- Chat holds a small in-memory conversation window; no durable automatic conversation resume.
- Workspace editing covers up to five explicitly selected files and optional explicit new files. It does not recursively discover project dependencies.
- Tests use separately selected unchanged Python files and an already-installed trusted image. Docker isolation is defense in depth, not a proof of safety.
- No arbitrary model-controlled shell commands, package installs or deployment actions.
- Local saved plans contain source text and must remain private. Single-process operation is supported; concurrent edits and metadata writes are not fully synchronized.
- Real-world provider access, quality, latency and Codex quota savings are not established by mocked unit tests.

## Future work

1. Provider-side verified usage and cost limits, richer capability/price feeds and additional official adapters.
2. Task-category-specific learning, synthetic benchmark suites and measured quality escalation.
3. Repository-aware context selection, resumable task checkpoints, isolated worktrees, broader acceptance-test runners and explicit shell permissions.
4. Streaming responses and a unified graphical client.
5. Official live Codex quota integration where supported; no credential interception.

Prioritize reliability, verifiable savings, data protection and simple installation over feature count.
