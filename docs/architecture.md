# Architecture — 0.22.0 preview

## Components

- launch.py / Start Studio.cmd / start-studio.sh: portable launch from an extracted ZIP.
- studio.py: CLI and optional browser launcher; official native resume command.
- desktop.py / ui_page.py: private loopback-only app, redesigned navigation, searchable grouped chat sidebar, onboarding, dedicated project/code/diff views, provider-specific setup, settings and live preview.
- native_window.py: OS webview window, no JavaScript-to-Python API bridge, loopback server lifecycle.
- install_desktop.py / Install Studio.cmd: per-user Windows application install and shortcuts with isolated optional dependencies.
- history.py: SQLite local conversation snapshots, account/source grouping, durable Studio turns, workspace paths, notes, transcript import and native CLI command.
- codex_reader.py: optional read-only official App Server list/read and rate-limit RPC client.
- native_runtime.py / integrations.py: explicit native Codex resume/turn bridge, local integration inventory and reviewed memory/MCP inspection.
- tool_gateway.py: allowlisted, approval-gated bounded tool operations.
- preferences.py / profiles.py / usage.py: local non-secret settings, connection-specific configuration and request metadata.
- project_index.py: bounded local file suggestions without upload.
- smart.py: provider registry, catalog discovery, health-aware ranking, cooldown, privacy filters, free-first or premium routing.
- connections.py: official provider directory, metadata-only catalog, direct model IDs, optional OS credential vault and OpenRouter headless PKCE authorization.
- streaming.py: bounded SSE support for compatible HTTP providers.
- workspace.py: explicit file selection, structured edit plans, diff, stale-file guards and saved-plan reopening.
- verification.py: optional restricted Docker-based Python acceptance tests.
- economy.py: reversible Codex policy, optional upstream RTK, manual quota guard and legacy compatibility commands.

## Decision loop

1. Load bounded recent conversation, locally ranked relevant older turns and user-maintained notes. Keep the complete supported local snapshot separately.
2. Determine task difficulty using inspectable rules; discover eligible providers, using a short in-process cache.
3. Filter credentials, current account attestation, privacy permission, mode, budget, context capacity and cooldown.
4. Rank models using smoothed reliability and validation pass ratios, latency, configurable quality priors and optional synthetic probes.
5. Smart tries direct free/local first. OpenRouter defaults to fallback after direct routes are unavailable or bounded attempts fail; discovery-only is excluded from all inference. Smart may escalate for validation failure or unavailable free sources; Quality prioritizes authorized premium. Free never invokes premium.
6. Reserve premium invocations before calling. Optionally refresh stale Codex quota via official read-only RPC; unknown readings block Codex routing.
7. For compatible chat APIs, stream local preview. Reset preview when switching models. Save only accepted complete responses. For edit plans, validate syntax and optionally unchanged tests before accepting.
8. Keep model identity on saved messages. Review and apply only explicitly selected file changes. Store plan and conversation locally so the work survives restart.

## Execution agent

`agent_runtime.py` implements a bounded free/local model → typed action → validated execution → result loop. Local and SSH paths use the same fixed Python helper. The scope is approved independently of the model; the helper handles ordinary text files and exact approved argv commands (pre-approved or proposed by the model with a separate expiring, one-use approval). SSH uses an existing known destination, no forwarding and strict host verification. Writes are hash-checked and verified; commands are not sandboxed. The local journal records pending and completed operation metadata; uncertainty ends the loop. In 0.20 a Studio-owned per-conversation execution grant is verified and saved once. Ordinary chat uses the runtime if a grant is present, and the FIFO checks grant revision and captures the access level. Read-only strips all mutation/command capabilities. Command approval and cooperative stop are shown in the shared chat UI. Staged edit plans and native Codex turns remain separate.

## Chat queue

A process-local FIFO serializes ordinary chat requests through the same application lock and router. Waiting messages are separate from the durable conversation until dispatch. Request IDs deduplicate repeated submissions within the process. Failure pauses a conversation and does not advance later messages. Cancellation removes only waiting/failed payloads; a running request is not interrupted. The browser polls local state and refreshes the transcript without clearing a subsequent draft. The queue is not persisted across server restarts.

## Bounded project workflow

The explicit multi-step project operation plans 1–3 steps against a snapshot of at most five user-selected files. Free/local workers modify only in-memory staged source within each approved step. A separate supervisor review evaluates the final combined diff. The optional supervisor is restricted to the configured Codex CLI adapter and two authorized premium invocations; otherwise it is free/local. No premium worker fallback is permitted. An optional isolated acceptance-test gate checks the final staged changes. Only the existing reviewed apply action writes to the project, after stale-file validation. Model review is advisory. Stop is cooperative between stages. In 0.18, up to 20 selected files and eight steps are supported, using a compact local project map, per-step source and two repair rounds. Checkpoints retain staged source and original file/test fingerprints; manual resume revalidates the scope and requires fresh permission for remaining premium calls. An opt-in free-only scheduler resumes known quota cooldowns in the running process (bounded retries and provider-policy checks); restart requires manual resume. Large diffs receive per-file reviews and a summary review.

## History boundaries

The Studio database is application-owned. Native Codex and Claude Code transcripts are read-only source snapshots. Reimport refreshes the source portion without modifying Studio turns. Native resume delegates to the original installed CLI; a user may copy a bounded Studio-only handoff into that conversation. Linked native snapshots can refresh on demand and when the selected conversation regains focus. Compatible appended history is reconciled without inference or writes to native history; divergent snapshots are reported. External-model Studio messages remain local unless the user uses a supported reviewed native handoff. The explicit context-transfer RPC in 0.16 appends a provenance-labelled user-approved reference to model history; a Studio-owned durable receipt tracks the exact batch and blocks retry on uncertain outcomes. No native turn starts and no native database is edited directly. Official history readback and native desktop display are distinct. A separately approved Codex queue operation can send the reviewed handoff through the official CLI, subject to quota guard and premium allowance; queue acceptance does not guarantee completion. Web account exports and arbitrary model APIs do not imply access to native chat history or the right to write into it.

## Security and operations

Desktop and portable browser requests bind to 127.0.0.1 on an ephemeral port. The private URL includes a random session token in its fragment; API calls require the correct Host, same Origin and token header. No CORS, external JavaScript, public listener or user-generated HTML rendering. This protects against ordinary cross-origin access but is not a hardened multi-user server; protect the URL and local machine.

No model-controlled arbitrary shell commands. Private-data trust is saved per connection and revocable; public-only permission is temporary and conversation-specific. Native inference, tool execution, and premium invocations require separate approvals. Selected source is validated, but model output and imported text remain untrusted. Docker isolation is defense in depth, not a security guarantee. Local files, history and plans are not encrypted by this app. Single interactive process is the supported operating mode.

## Remaining work

- Live-provider smoke tests and representative project benchmarks, including actual quota savings.
- More stable official native-session adapters and richer local import support, no credential scraping. Codex list pagination, search and archive selection are supported on compatible installed CLI versions.
- Task-specific performance learning, semantic retrieval and automatic summaries that retain provenance (local lexical recall is implemented).
- Larger repository planning, dependency-aware context, resumable multi-step agent tasks and broader isolated test gates.
- Verified financial spending caps and provider-side usage integrations. Current premium call limit is not a dollar cap.
- More official free model adapters with machine-verifiable eligibility, not arbitrary assumed free endpoints.
- Broader browser and native GUI end-to-end testing, accessibility improvements, signed distribution artifacts, and a separately authenticated remote/mobile companion.

Prioritize reliability, security, actual savings and simple installation over feature count.
