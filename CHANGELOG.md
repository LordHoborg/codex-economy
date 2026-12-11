# Changelog

## 0.25.8

- Recover malformed Cloudflare workspace tool responses in validated JSON action mode.
- Recognize Persian requests to create items when counting discovery progress.
- Give linked chats a direct route to staged Smart planning and label the separate free-agent action.

## 0.25.7

- Preserve the selected Full access level when saving the same workspace. Reuse an approved local project in another linked chat with one confirmation.
- Show the free-only lock beside the mode selector and keep routing availability independent of project access.
- Accept project workflow briefs up to 24,000 characters.

## 0.25.6

- Continue staged Smart projects with eligible free models when Codex quota is exhausted, reserved, unavailable, or the approved call count runs out. Record the routing reason in the workflow result and UI.
- Use the installed Codex CLI's approval flag ordering and JSON event stream. Record the input and output tokens when the CLI reports them.
- Refresh a visible linked chat from its local Codex or Claude Code transcript while idle.

## 0.25.5

- Keep Aider's project-relative paths rooted in the disposable snapshot, including edits to files in nested folders. Deny requests to add or edit unselected files and return a final error when the routing budget is exhausted.
- Use the approved project test and exact-diff approval for focused edits with tests. Recognize explicit Python contract references and send only those references when named.
- Add an optional free-only lock for chat and project work. Staged projects keep planner, worker and reviewer progress and record up to 16 model attempts per run.

## 0.25.4 — Isolated project test environments

- Discover a unique project-wide test module by direct import when conventional test filenames are absent; support local test inputs up to 256 KiB independently of model context.
- For a linked Git project with simple exact public PyPI pins in requirements.txt, plan a bounded snapshot of tracked UTF-8 source and templates (up to 256 files / 8 MiB). Reject sensitive or linked inputs. After explicit approval, build or reuse a local Docker dependency image from a generated recipe and pinned package list only, using wheels. No project Dockerfile or source in the dependency build. Transitive versions are resolved by pip, not fully locked.
- Run baseline and candidate unittest suites offline in separate read-only snapshots, report actual counts, and recheck source hashes before and after the approved write. Do not run project-environment tests directly on the host. Missing dependencies, unsupported package specifications or missing files remain explicit blockers; no OS package installation or paid service.

## 0.25.3 — Pre-write contract and behavioral gates

- Detect newly missing JSON-schema property references in the narrow supported Python pattern of immutable section registries passed through direct helper calls into imported schema-property comprehensions. No project execution; unsupported patterns are not claimed verified. Reject and retry within the existing editor budget with concrete feedback, including saved-patch revalidation.
- When an existing authorized unittest is selected in ordinary chat, require a passing isolated candidate test before touching original files. Run the baseline separately for context, then the candidate in the existing no-network read-only Docker snapshot. Use only a verified local Linux engine and installed image. Missing tests, dependencies or unsupported pytest preflight block test-requested writes; no silent fallback to unverified application.
- Preserve independent review, exact approval, source hash guards and post-write test; no new model, dependency or permission expansion.

## 0.25.2 — Independent-review continuation

- Give independent reviewers the full model-specific editor output allowance instead of a fixed 1200 tokens; use up to three eligible reviewer attempts within the existing six-route total budget.
- When a saved single-file candidate passed syntax, Git replay and Ruff but independent review was unavailable, an explicit `continue` in the same linked chat retries only review. Validate the saved patch identity, replay in a disposable snapshot, check exact regenerated diff and current source/reference fingerprints, and repeat Git/Ruff checks before a fresh independent review. Older receipts without fingerprints are re-reviewed against freshly read sources, not assumed unchanged.
- Keep original files untouched until exact in-chat approval. Reviewer concerns or unavailable review remain blockers; no automatic replay of writes or test commands.

## 0.25.1 — Editor provider failover and diagnostics

- After an unsuccessful editor-model attempt, prefer a different eligible free/private or local provider, including an already approved fallback, before another model from the same provider. Preserve existing permission checks and request budgets.
- Record fixed per-route failure categories (HTTP status, timeout, DNS, TLS, incomplete response, validation), and provider eligibility/context summaries, separately from private model and editor excerpts.
- Show the actual failed editing stage and individual quality-check statuses in normal chat. A routing failure is not a rejected code proposal.
- For the three documented NVIDIA editor models, privately collect complete SSE responses instead of waiting for a single non-streaming response, with an 8192-token maximum and explicit final-stop validation. Other models keep the existing output ceiling. Increase the gateway client timeout to avoid premature abandonment of bounded routing. No additional per-request retries.
- Add regression tests for provider diversification, privacy-safe diagnostics and chat failure reporting. Provider availability and live model correctness remain external dependencies.

## 0.25.0 — Focused coding from ordinary chat

- Route a recognized edit of one named existing local Python file directly to Aider from normal linked write-enabled chat. Select direct local imports as bounded read-only context without a planning-model call. No automatic fallback to the old discovery loop when this specialist fails.
- Require real patch replay, syntax and Ruff checks and a distinct-model review before offering the exact patch in the existing in-chat approval panel. Approval is single-use; the original and reference hashes are rechecked before an atomic verified write.
- When the user requests tests and a matching existing test is unambiguous and permitted by the saved scope, show the exact test command alongside the patch and execute it only after approval. Report passing test cases, failures, unavailable tests or uncertain execution distinctly; no tests means no verified completion.
- Preserve the native agent for other tasks, read-only and SSH scopes. Add normal-chat end-to-end tests, including actual Aider with deterministic simulated model responses and a real project test command.

## 0.24.4 — Bounded focused execution

- For a write task that explicitly names one existing project-relative Python file, prefetch its complete bounded source and exact hash once, without an inference request; preserve that source in every routing context until a write or command invalidates it.
- Reject redundant inspections of the already-supplied focused source. Count actual new line coverage and discovered file/match facts, not overlapping ranges or changing search phrases, as discovery progress.
- Do not automatically extend a mutation task that has no verified write or successful command. Bound the initial discovery stage to 16 decisions, 24 upstream model requests and six minutes before starting another request; report a concrete stop rather than continuing an inspection loop.
- Keep existing scoped permissions, read-only workflows and independent Aider review. Add regression tests for the reported no-write loop and focused source editing. Live model correctness remains unverified.

## 0.24.3 — Native agent discovery and productive routing

- Reconcile the independent native-agent improvements with the Aider coding lab now on main.
- Add bounded local project inventory and literal code search, adaptive large-file reads, and independent read-only native tool batches (up to four).
- Prefer productive models, reject known redundant proposals before validation credit, count actual model request attempts, and preserve continuation checkpoints without replaying completed commands.
- Preserve the coding lab's separate outcome-based routing, full-response requirement, read-only context and independent review. Neither engine gains additional access or premium fallback.
- Add regression coverage for native discovery, adaptive reads and continuation. Live native-agent project completion remains unverified.

## 0.24.2 — Context-aware patch review

- Discover direct local Python imports without model calls; suggest explicitly approved read-only reference files within the existing context budget.
- Include these references in Aider and optional isolated acceptance tests, reject modified references and unexpected new non-hidden files, and recheck all approved source for staleness.
- Preserve source newline conventions to avoid full-file replacement diffs and ignore line-ending-only changes.
- Reserve two of six global route attempts for an optional distinct-model semantic review (enabled by default in the desktop lab). Validate its structured verdict; concerns or an unavailable review require human review. This is not a substitute for behavioral tests.
- Increase the bounded-session chat-history threshold to reduce unnecessary summary requests; add regression tests for reference scope, reviewer independence, newline preservation and real Aider read-only context.

## 0.24.1 — Outcome-aware editing retries

- Treat a successful API response without changed files as no edit, not a verified coding result.
- Retry no-change or invalid edits in fresh snapshots using different eligible models, bounded across the entire task to three editing rounds, four editor requests and six upstream route attempts. Stop on transport or editor errors rather than looping.
- Rank coding models separately by observed edit proposals and independent acceptance outcomes; mixed-model rounds are not attributed to one model.
- Show bounded private model responses and Aider diagnostic excerpts separately from the result report. Do not send these excerpts back to models automatically.
- Add regression tests for no-change recovery, strict response completion and global budgets, including real Aider integration with simulated model responses.

## 0.24.0 — Coding Tools Lab preview

- Add an optional Aider editing engine, local structural search, independent Git patch replay, critical Ruff diagnostics and explicitly approved Docker acceptance tests.
- Add a bounded synthetic live-model benchmark and a separate graphical lab. Proposals do not automatically modify original project files.
- Windows Install Studio.cmd now installs or updates pinned Aider, Ruff and ast-grep in a dedicated per-user tool environment, preserves state and prepares a missing official test image on a running local Linux Docker engine. System-level prerequisites remain explicit.
- Add integration and installer tests; live provider effectiveness is still an evaluation gate.

## 0.23.2 — Agent recovery and persistent discovery

- Recover bounded directory and large-file inspection failures without a new model decision.
- Preserve directory and range discovery across model switches; suppress repeated scans without discarding real source results.
- Keep recent historical requirements in compact context, narrow oversized read requests, and resolve local working-directory spelling before automatic command policy checks.
- Detect premature generic handoffs and unsupported completion claims, retain command failure diagnostics, and preserve explicit approval boundaries.
- Add regression coverage for recovery, stalled decisions, Persian continuation and context retention.

## 0.23.1 — Effective access and partial file editing

- Record effective link and access facts, reject explicit contradictory unlinked-workspace reports after successful tools, and display concrete tool errors.
- Add bounded range reads and exact hash-checked patches for larger project files, preserving permission gates and uncertain-write review.
- Correct the UI to show selected effective access.


## 0.23.0 — Independent Self-Repair workbench

- Add a separate standard-library repair manager, GUI and stable launcher with offline diagnostics, suggested repair targets, bounded source patch proposals, diff review and isolated full bundled unit tests. Repair & test allows at most two explicitly authorized proposal rounds.
- Activate only explicitly reviewed, tested candidate snapshots; retain original install, local settings, history and credentials; support rollback.
- Install an independent Repair Economy Studio shortcut and bundled tests; add Settings entry and CLI.
- Model-assisted repair uses existing trusted free/local routing in a separate process; no background autonomous code execution or claim of guaranteed repair.


## 0.22.11 — Agent continuation and local diagnostics

- Recover the exact prior objective on explicit continuation, with fresh inspection and no replay of uncertain execution.
- Answer recognized stop-reason questions locally from matching receipts without inference.
- Preserve bounded tool errors in receipts, deprioritize stalled models and prefer independent providers after timeouts.


## 0.22.10 — Agent routing diagnostics and JSON compatibility

- Prefer independent providers for agent decisions, with six bounded candidate attempts.
- Use Groq JSON Object Mode for documented models, retain local validation and bounded per-candidate repair.
- Show actual catalog/agent eligibility and explain unconfigured NVIDIA connections, privacy restrictions and cooldowns without inference.


## 0.22.9 — Automatic NVIDIA free chat discovery

- Enable account-confirmed automatic NVIDIA discovery from live model IDs and positive public endpoint evidence, excluding non-chat and retired models.
- Add a dated fallback snapshot of verified official hosted chat models, bounded anonymous public model-page checks, and native agent tool support for documented NVIDIA models.
- Preserve manual allowlists, free-only attestation and private-data trust; no inference during discovery.


## 0.22.8 — NVIDIA onboarding and progress tracking

- Accept NVIDIA key-only saves and guide users through official catalog lookup, model approval and free-only verification without sending inference.
- Use the entered key directly when fetching a direct-provider catalog.
- Fix the agent progress identity being overwritten during execution-receipt field copying, restoring distinct-operation budget extensions.


## 0.22.7 — Progress-aware agent budget

- Extend the initial 16-decision budget automatically on genuine progress up to 64 decisions, with a 30-minute cooperative ceiling and stagnation detection.
- Suppress repeated declined commands and bound identical operations without verified project changes; distinguish exact command outcomes.
- Record extensions and suppression in execution receipts; fix provider count browser regression.


## 0.22.6 — Full access ordinary command automation

- Authorize fixed ordinary inspection and project build/test commands without per-command prompts under an explicitly upgraded Full access grant.
- Preserve exact approvals for unknown and sensitive commands, read-only/workspace limits, and overall run limits.
- Record approval mode in execution receipts.


## 0.22.5 — Provider list cleanup

- Temporarily remove direct Anthropic API from provider selection and routing without deleting saved credentials, settings or historical usage.


## 0.22.4 — Interrupted decision recovery

- Recover a dropped free Cloudflare/Groq model decision once via strict streamed text and compact context; validate only complete results.
- Retain cancellation, quota, private trust, command approval and file hash guards. Never retry an executed operation.
- Correct the cross-platform absolute-path regression fixture to use the verified canonical workspace.


## 0.22.3 — Agent context and automatic read recovery

- Supply verified project root and normalize in-scope literal paths and terminal working directories before validation/approval.
- Convert a premature write to a bounded read; never apply the rejected replacement or silently replace a stale hash.
- Add compact agent context preserving the exact current task and operation metadata; choose it for smaller free-tier request budgets and explicitly mark omitted content.
- Deduplicate routing diagnostics and preserve more of the stop reason; retain permissions, trust and free-only guards.

## 0.22.2 — Stop current response

- Add a composer Stop control for ordinary queued chat and linked execution agents.
- Scope cancellation to the active request, prevent additional fallback/model calls and agent operations, preserve incomplete streamed text and pause waiting work.
- Cancellation is cooperative; already running network calls or commands may finish. No automatic rollback or guarantee of quota refund.

## 0.22.1 — Idle send and DNS recovery

- Restore Send when no work is active or waiting; a new explicit message can recover an empty paused queue without replaying the old task. Require review after possible mutations or uncertain outcomes.
- Allow provider retest after idle failure; retry DNS resolution once in both streaming and non-streaming transports, retaining normal TLS and authorization checks.
- Fix Windows newline-dependent hash in the native execution regression fixture.

## 0.22.0 — Native tool proposals and action repair

- Add native single-action function calling for documented Cloudflare and Groq models, with bounded JSON compatibility fallback.
- Accept one complete fenced JSON object; reject duplicate fields, ambiguous batches and unsafe actions.
- Provide fixed actionable validation feedback, one bounded same-model repair, and agent-specific routing statistics.
- Preserve observed hashes and decision rejection metadata in local receipts. Keep file permissions, command approval, quota and data-trust checks unchanged.

## 0.21.0 — Simpler chat permissions and SSH recovery

- Add explicit Full access with one-use approved terminal commands in an absolute working directory on the selected machine; no GUI or OS privilege elevation.
- Simplify composer access, allow text-only mode without revoking a grant, collapse advanced settings, clarify local chat controls.
- Recover inert SSH target/port/remote directory hints from Codex history, including uniquely identified edited copies; manual fallback.
- Separate failed requests from waiting queue display; concise error details and dismissal.
- Retry an interrupted free streaming request once without streaming; preserve quota and authentication guards.

## 0.20.0 — Agent-native chat

- Link and verify local or SSH workspace once, with explicit persistent per-conversation permission. Ordinary Send and Enter automatically expose the scoped runtime.
- Add a composer access selector: read-only, workspace, and custom permission editor. Capture access per queued message, without escalating the saved grant.
- Answer normal questions without tool execution; retain automatic file tools and exact command approval inside the shared chat UI.
- Bind queued requests to the permission revision, pause on blocked/uncertain execution and reject blind execution replay. Edited branches/imports do not inherit grants.
- Keep free/local private-trust routing; explicit recurring command grants and revocation. No premium usage or silent access to unlinked projects.

## 0.19.0 — Scoped local / VPS execution agent

- Add an explicit free/local execution loop with typed directory listing, file read, atomic hash-checked file write and exact user-approved command execution.
- Add optional model-proposed command requests with exact one-click approval, denial and expiry; support ordinary project directory creation.
- Reuse existing OpenSSH authentication with strict known-host checks and fixed remote Python invocation; no credentials copied to providers.
- Require connection-specific private trust, explicit target/project/write/command approval, bounded steps and durable execution receipts. Stop on uncertain results; do not blindly retry.
- Show actual execution evidence separately from model summaries. Keep normal chat and staged project workflows unchanged.

## 0.18.0 — Resumable project workflow and chat queue

- Add local FIFO chat submissions, immediate composer clearing, cancellable waiting messages and pause on failure.
- Persist project checkpoints and resume unfinished stages with source/test fingerprint verification.
- Expand approved workflow scope to 20 small files / 96 KB and eight stages; use compact project maps and bounded per-file reviews for large diffs.
- Add up to two automatic repair rounds after actual test failure or rejected review; free/local repair workers only.
- Preserve explicit final apply, fresh premium authorization and per-connection trust. Add opt-in free-only auto-resume at known quota cooldowns while Studio is open; automatic restart and unrestricted remote agent execution remain unsupported.

## 0.17.0 — Bounded multi-step project workflow

- Add a local sequential chat queue with immediate composer clearing, cancellable waiting messages, request-ID deduplication, and pause on failure. Waiting payloads are process-local; a server restart does not resend them.

- Add an explicit project workflow with 1–3 sequential free/local implementation stages, combined model review, optional trusted isolated tests and one final reviewed edit plan.
- Optional Codex-only supervisor uses at most two authorized CLI invocations for planning and review; no premium worker fallback.
- Keep project writes behind existing explicit apply and stale-file guards. Stop between stages, reject unapproved paths and failed reviews, and report limits. No automatic resume or unrestricted agent execution.
- Add RTK, ripgrep and Docker inventory, and explicit RTK version check; hook activation remains separate.
- Add deterministic workflow and permission tests.

## 0.16.0 — Reviewed native context transfer

- Chat keyboard shortcuts: Enter sends, Ctrl/Cmd+Enter inserts a newline, Shift+Enter retains standard multiline editing. Ignore IME composition and repeated send keydown; test multiline input and Enter submission.

- Add explicit, incremental Studio-only context preview and transfer to an idle linked Codex thread using the documented history-only App Server RPC. Label provenance; do not generate or impersonate a native response.
- Store a local intent/acknowledgement receipt, reject stale reviews and possible secrets, and block duplicate/uncertain retries across restarts. No automatic inference, native database edits, or premium fallback.
- Report official history marker visibility separately from RPC acknowledgement. Live desktop parity remains unverified.
- Avoid late conversation-selection navigation overriding a user's subsequent project-page choice; retain offline regression coverage.

## 0.15.0 — Clean chat and local native sync (consolidated main)

- Consolidate the prior development branch histories; keep the clean-sync implementation and the safer temporary conversation permission rather than the alternate persistent global public-data approval.
- Make main the single installation source, separate historical notes from current setup, and document upgrades, troubleshooting, native integration limits and permissions.
- Fix browser test navigation locators to identify navigation buttons instead of also matching the body page marker.

- Reduce chat chrome to a single title row and a compact composer. Move diagnostics, history paging, and refresh into a conversation details menu.
- Remove repetitive chat consent text; use existing persistent per-connection private-data trust in Providers. Optional public-only permission remains in Settings.
- On returning to Studio, reconcile the selected linked local transcript without inference, preserving Studio messages and refusing divergent history. No native writes or claims of bidirectional desktop sync.
- Add local sync regression tests and update browser fixtures for the compact UI.

## 0.14.0 — Chat presentation

- Refine conversation header, assistant and user cards, model labels, composer and footer in both themes.
- Render a safe Markdown subset with mixed Persian/English direction, LTR code blocks, raw message and code copying, and no active model-provided HTML or remote resources.
- Keep privacy confirmation visible; make explanatory text collapsible. Preserve provider configuration and routing.
- Prevent selecting conversations before initial setup completes; add browser regression coverage.

## 0.13.0 — Long chat and verified settings

- Enable Cloudflare SSE and prefer streaming for long chat; extend socket and routing budgets, distinguish safe transport failure categories, and avoid provider-wide blocking for model timeouts.
- Consider explicitly approved documented Cloudflare model IDs even when missing from the first catalog page; retain paid-only exclusions.
- Verify persisted provider settings and display confirmation, saved IDs and free verification expiry beside Save & connect.
- Test long Persian prompt preservation, SSE timeout/fallback and readback after a fresh application instance. Live provider connectivity remains unverified.

## 0.12.0 — History visibility and provider recovery

- Separate edited snapshots from original conversations, hide branches by default, shorten dropdown labels, and stop repeated edited suffixes without deleting user data.
- Paginate displayed local history independently of model context, increase retained native history limits, and prefer newest-first official Codex item reads when available.
- Preserve verified overlapping native history; show partial/cached source status and refresh linked threads on open.
- Exclude documented paid-only Cloudflare models and limit automatic free discovery to documented candidates. Classify model-specific 403, display cooldown reasons and expiry, retain real quota backoff, and avoid repeated oversized Groq requests.
- Include previous runtime preview and regression tests; real local account connectivity remains unverified.

## 0.11.0 — Native runtime and integrations preview

- Discover existing Codex executables, local memory/instructions, MCP and plugin names, skills, installed CLIs, SSH config aliases and recognizable historical SSH targets without inference or credential export.
- Preview native thread memory and MCP status via explicit app-server resume; review and save a memory excerpt in local project notes.
- Explicit Send via Codex resumes an idle original ChatGPT/OpenAI thread with quota guard, read-only shell policy, denied approval requests, streamed events and interrupt control.
- Approval-gated independent read-only tool gateway with free-model advisory proposals, local result review and attachment to composer. No arbitrary shell or remote mutations.
- Preserve 0.10 chat reliability changes and add desktop installation/fixture tests. Native live authentication and provider execution remain unverified.

## 0.10.0 — Chat reliability

- Full current task up to 80,000 characters; reduce history before rejecting an oversized current task. Token-sized routing estimates and explicit failure diagnostics.
- Visible privacy approval, elapsed routing/stream preview, retry unanswered text turn without duplicating it, synthetic free connection test. Preserve marked output-limited ordinary chat replies.
- Attach UTF-8 text/code and a bounded PNG/JPEG to eligible image-capable OpenRouter and documented Groq models; copy message and non-destructive edit branch. No persistent image bytes.
- Recover exact-overlap latest suffix from local transcript mirrors and compatible SQLite projections; refresh original from chat.
- Browser and local HTTP regression tests exercise real routing with simulated upstream responses.

## 0.9.0 — Native history reconciliation and credential persistence

- Distinguish files from unique threads, read native state metadata in read-only mode, resolve unambiguous stable IDs and prevent older duplicate rollout overwrites.
- Recover compatible completed-message events and missing visible SQLite history projections, marked partial; list missing catalog entries separately with an explicit native CLI read option.
- Left-align navigation buttons. Default to visible opt-in OS-vault saving when supported; show saved-key state, allow saving existing session keys, preserve prior vault entries during edits and upgrades.

## 0.8.0 — History coverage and capacity dashboard

- Desktop history scan follows all local pages, includes archived sessions, exposes total checked files, partial imports and skipped reasons.
- Codex large-rollout recovery up to 256 MiB with bounded retained messages and explicit oversized-record omission.
- Provider capacity cards before first inference, conversation count, OpenRouter/Cloudflare/Codex metadata refresh controls, timestamped Cloudflare account Neuron analytics and UTC reset.
- No inference required to read account metadata; missing analytics remain unknown. Local scan and analytics limits still apply.

## 0.7.0 — Desktop identity and usage transparency

- Custom multi-resolution Windows icon and shortcut assignment, best-effort native title-bar icon.
- Persistent theme, context, routing mode, streaming, quota-refresh preference, last conversation and usage panel state.
- Multiple named authorized API connections for official providers, separate configuration and optional OS vault storage, explicit active selection. Shared provider cooldowns prevent same-provider quota cycling.
- Bottom usage panel with locally measured attempts, reported input/output counts, errors, Groq/Anthropic rate-limit snapshots, optional official OpenRouter free-request balance and Codex quota snapshot. Unknown balances remain unknown; no cross-provider quota sum.
- Cloudflare daily-exhaustion reset handling and guarded legacy OpenRouter inference.

## 0.6.0 — History fidelity and desktop polish

- Read Codex native session index titles; filter recognized injected context, skip context-only/internal agent sessions, recover compatible omitted turns without concatenating mirrors.
- Repair previously imported local Codex chats in place; preserve Studio messages, notes, IDs and plans. Missing originals are reported separately.
- Group conversation sidebar by source/account/project, handle right-to-left titles, refine light/dark controls, navigation icons, provider cards and service-specific forms.
- Keep catalog diagnostics separate from connection setup and expose connection status. No changes to provider quota policy.

## 0.5.0 — Desktop workspace preview

- Dedicated pywebview OS window and Windows per-user installer with Start menu/desktop shortcuts; portable browser fallback retained.
- Welcome actions, searchable grouped conversation sidebar, separate chat, project, import, provider and quota/settings views, light/dark theme and keyboard submit.
- Local line-numbered code preview, colored diffs, clear local-history import fallback if official CLI is missing, provider-specific form fields.
- Narrow-screen responsive layout, but no remote mobile access or public listener. Native GUI requires local WebView2 on Windows; no signed standalone executable yet.

## 0.4.0 — Direct provider preview

- Separate OpenRouter metadata discovery from inference: discovery-only, fallback-only (default), and full-access policies.
- Direct Groq/NVIDIA/Cloudflare routing, Cloudflare native model search and official chat endpoint; account-level free-only confirmation and automatic Groq/Cloudflare catalog refresh.
- Official provider directory, existing key detection, direct model selection, optional supported OS credential vault, official OpenRouter headless PKCE authorization.
- No automatic third-party account creation or universal Google sign-in. Direct provider access still requires legitimate authorization; free account eligibility is not independently machine-verifiable.

## 0.3.0 — Workspace and History preview

- Portable ZIP launcher (Windows command file and Python entry point).
- Private local browser UI with source/account conversation dropdown, provider configuration, premium allowance, project notes and reviewable edits.
- Durable SQLite conversation snapshots and Studio turns, read-only Codex/Claude Code local imports, supported Claude/ChatGPT/generic exports.
- Optional official Codex app-server local thread list/read and rate-limit snapshots; native CLI resume and copyable handoff.
- Local existing-project file suggestions, persistent plan reopen/apply workflow, selectable 8k/24k/100k character context with older-turn retrieval and adaptive balanced fallback.
- Linked native history refresh and reviewed official Codex queue handoff, subject to quota and explicit premium allowance.
- Optional live streaming preview for supported HTTP APIs, model-switch reset and actual selected model label.
- Expanded offline and cross-platform tests; existing routing, quota, RTK and Docker acceptance features retained.
- Known limits: no full cloud chat synchronization, original-provider transcript injection, general autonomous shell agent, verified dollar cap or measured real-account savings.

## 0.2.0 — Smart router preview

- Independent terminal chat, free/smart/quality routing, model discovery, health metadata, cooldown and optional premium escalation.
- Official OpenRouter, Groq, NVIDIA, local, Codex, Claude and custom API adapters.
- Reviewable file edits and optional restricted Docker Python tests.

## 0.1.0 — Initial preview

- Local quota guard, OpenRouter text helper, reversible Codex policy, optional RTK integration.
