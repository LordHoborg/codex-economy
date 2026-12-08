# Codex Economy / Economy Studio

**Free-first coding, smart model switching, and continuation of existing projects.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Version **0.15.0 preview** is a local, independent workspace for multiple model providers. It does not need Codex quota, OpenCode, a Google account or another paid subscription to start. It provides a dedicated desktop window, a focused chat workspace, searchable source/account/project conversations, native title repair, provider cards and refined form controls, separate project and settings views, local code preview, reviewed diffs, and persistent history. The same interface is available as a portable browser fallback.

## Start in minutes — no Codex required

### Windows — install the desktop application (recommended)

1. [Download the current preview ZIP](https://github.com/LordHoborg/codex-economy/archive/refs/heads/main.zip) and extract it.
2. Close any running Economy Studio instance and double-click **Install Studio.cmd**.
3. The installer creates an isolated Python environment under %LOCALAPPDATA%/EconomyStudio, installs pywebview and keyring from PyPI, and adds Start menu and desktop shortcuts. Open **Economy Studio** from the Start menu.

Python 3.11+ is required (3.12 recommended). The installer requires internet access for the initial desktop dependencies. No administrator access, Codex quota, Docker or Node.js is required. Windows uses the modern Microsoft Edge WebView2 runtime, which must be installed. If missing, obtain it from https://developer.microsoft.com/microsoft-edge/webview2/. The app runs in its own OS window; it uses an embedded web renderer, not a separate browser tab.

To update, close Studio and run Install Studio.cmd from a new ZIP. Your local history and provider configuration are kept separately. To uninstall, close Studio, remove the Economy Studio shortcuts and the %LOCALAPPDATA%/EconomyStudio application folder. This intentionally preserves ~/.codex-economy data and OS vault credentials; remove those separately only if desired.

### macOS/Linux — desktop window (optional)

From the extracted folder, use an isolated virtual environment and install the desktop extra:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install '.[desktop]'
.venv/bin/economy-studio desktop
```

Linux also needs a supported pywebview GTK/WebKit or Qt system backend; see https://pywebview.flowrl.com/guide/installation.html. A signed macOS installer and native Linux package are not provided in this preview.

### Portable fallback — no extra Python packages

On Windows, **Start Studio.cmd** opens the same redesigned interface in your browser. On macOS/Linux:

```sh
python3 launch.py
```

This fallback binds only to 127.0.0.1. Keep the launcher terminal open. Never share the session URL. The desktop window also uses this private local server internally and closes it when the window closes.

## Version 0.15 — clean chat and local native sync

The chat header is a single title row with a routing indicator and an on-demand conversation details menu (⋯). History coverage, refresh and paging controls, source information and diagnostic status live in that menu. The composer no longer contains repeated policy text or a public-data checkbox. Set the persistent, connection-specific **Trust this provider with private project data** option in Providers if you trust that provider to receive project context. Untrusted cloud providers remain blocked for private data. The optional temporary public/synthetic conversation permission is still available in Settings & quota. Neither existing trust decisions nor credential storage are changed automatically.

When Studio regains focus or starts with a linked chat selected, it checks that chat's existing local native transcript for new visible messages. This is a read-only operation with no model request. It reconciles exact matching history, retains Studio messages, and refuses divergent snapshots rather than guessing. The details menu reports the sync result. Official refresh remains available; existing native history retention and format limits apply. Opening a linked Codex UUID still attempts the official reader. Other linked chats are refreshed as they are opened or selected and revisited; this is not a continuous all-account/cloud sync service.

Studio-generated responses are still stored in Studio and are NOT automatically written to the original Codex/Claude conversation. Codex App Server exposes thread/inject_items for model-visible history, which does not promise a visible desktop transcript or portable execution state. We deliberately do not rewrite native rollout files or databases. The existing reviewed native handoff remains available and can consume native quota. True two-way visible history requires a compatible, verified official write path, provenance and duplicate/conflict handling.

## Version 0.14 — chat presentation

A cleaner conversation header, provider label, message cards, compact composer and footer work in both themes and narrow windows. Persian and mixed-direction paragraphs use automatic text direction; code stays left-to-right. The built-in, dependency-free Markdown subset renders headings, emphasis, lists, quotes, simple tables and fenced code, with separate Copy code and raw message Copy actions. Raw HTML is displayed as literal text; links are readable text, not navigation, and external images are not loaded. This is intentionally not a complete CommonMark renderer. The model router, account credentials and stored conversation text are unchanged.

## Version 0.13 — long chat and verified settings

Cloudflare chat now uses the documented OpenAI-compatible SSE endpoint when streaming is selected, and automatically for prompts over 4,000 characters. Non-stream JSON replies remain supported. Cloudflare inference socket timeout is 120 seconds, and a stream has a 180-second soft processing limit; socket reads may extend that limit. The router stops starting additional attempts after its 240-second soft budget. These are client settings, not guarantees of provider runtime. Timeout, DNS, TLS, incomplete response, and invalid JSON are reported separately without logging raw exception strings or credentials. A timeout does not block unrelated Cloudflare models. The current task is preserved; no automatic summarization of user instructions.

Explicitly approved known Cloudflare model IDs are considered even if the first catalog page omits them. Known paid-only IDs remain blocked; unknown IDs still need catalog confirmation. Actual account entitlement and quota are not inferred from a model name. Save & connect now reads back provider settings and shows saved model IDs, connection profile and verification expiry beside the form. A saved configuration is not proof of working inference. Existing valid free-account confirmation is reflected when reopening the editor. Existing credentials and local history are retained.

References: https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/ and https://developers.cloudflare.com/workers-ai/models/glm-4.7-flash/. Regression tests simulate a long Persian request through the real SSE client, first-model timeout, second-model fallback and settings readback. Live account behavior remains unverified.

## Version 0.12 — history visibility and provider recovery

The conversation sidebar separates original chats from Studio edited snapshots. Edited branches are hidden by default except the selected branch; use **Show edited branches** to inspect them. New branches no longer accumulate repeated "(edited)" suffixes. Branch labels have a short unique ID. No existing conversation is deleted or merged by title.

The chat displays the latest 60 locally retained messages, with **Load earlier messages** and an explicit coverage count. Local imported retention has increased to 4,000 messages / 4 million characters, independent of inference context limits. Existing truncated snapshots must be refreshed from their original source to recover additional text. Opening a linked Codex UUID attempts a read of the official native history (no inference request), falling back to compatible local files. The official reader uses bounded newest-first item pagination when supported; older CLI versions fall back to thread/read. Partial, unavailable or cached history is reported; exact native/cloud parity is not guaranteed. Studio turns and edited snapshots remain independent.

Cloudflare discovery excludes the documented paid-only models, and automatic discovery is restricted to a small documented free-plan candidate set that is intersected with the live catalog. Explicitly verified model IDs remain supported except known paid-only models. This is a conservative static policy, not a guarantee of current account entitlement. References: https://developers.cloudflare.com/workers-ai/platform/pricing/ and https://developers.cloudflare.com/changelog/post/2026-07-28-models-require-workers-paid/. Model-level Cloudflare 403 responses no longer lock the whole provider. Explicit connection testing clears classified non-quota failures, not known 429 quota blocks or unknown legacy account locks. Cooldown diagnostics show remaining seconds and a recorded reason. If you have an older unknown account-wide cooldown, wait for its displayed expiry.

Known Groq free-plan models have an estimated request-size budget (8,000 TPM as documented at https://console.groq.com/docs/rate-limits). The router reduces optional history and output budget before routing, or skips the provider if the current task is too large. HTTP 413 does not imply an account outage; repeated oversized requests to models with the same provider are avoided. Estimates are not authoritative token counts. Real account quotas, token permissions, network reachability and availability still require testing with the user's own credentials.

## Version 0.11 — native runtime and integration discovery

Open **Integrations** to inspect the existing local environment. The scan does not request model inference or open a remote SSH session. It detects the installed Codex binary (including common per-user Windows locations), local CODEX_HOME, global/project MCP and plugin names, skill names, known memory/instruction files, installed GitHub/Vercel/Claude CLIs, literal SSH aliases and simple SSH targets in the selected original Codex log. It does not read authentication stores, export secrets, or execute discovered commands. If necessary set ECONOMY_CODEX_EXECUTABLE to the absolute path of an official local Codex executable. CODEX_CLI_PATH is also recognized.

**Memory:** select a local memory file and preview it, or use Read native thread memory on a linked idle Codex thread. The latter uses the experimental thread/memory/read RPC after native resume; availability depends on the installed CLI and memory configuration. Explicitly review a short excerpt before appending it to local project notes. Notes may be included in later permitted model requests. No native memory is automatically transferred to another provider.

**Existing connections:** Check selected identity uses the installed CLI's existing OS login without exposing raw output. Test selected SSH connection uses a detected alias/target, existing SSH configuration/agent, strict known-host verification and a fixed remote marker after confirmation. It does not import historical passwords, private keys, explicit ports, or identity-file options. Existing SSH aliases are preferred. Read native Codex tool status uses the original thread's native MCP metadata after explicit approval; configured MCP servers may initialize. Only names, auth states, status and tool counts are displayed, not endpoint URLs or credentials. Hosted-only or remote-environment connections may not be reusable.

**Send via Codex:** select an imported native Codex conversation with a valid local workspace. Refresh the official quota, grant a premium invocation in Settings, type a message and explicitly choose Send via Codex. The preview checks the existing native ChatGPT login and OpenAI provider, resumes the same idle thread through the official app-server, streams visible events, and can request turn interruption. It requires a verified read-only shell policy with network disabled and declines native approval requests. Existing configured MCP tools may have their own remote action permissions: use only trusted sessions. It does not auto-copy Studio-only messages into the native thread; use the existing reviewed handoff when needed. A completed native turn refreshes the local copy when supported. If the refresh fails, inspect the original session before retrying. Native turns consume real quota, not free credits. No automatic native fallback or token extraction is added.

**Agent tools:** select an operation yourself or request a one-step suggestion from an eligible free model. The bounded gateway supports local Git status, one approved UTF-8 project file, GitHub repository metadata, Vercel project listing and a detected SSH connectivity probe. It does not execute model-written shell commands. Every operation requires explicit approval; output is local-only until you review and attach it to the chat draft. Existing reviewed edit plans remain available. Full autonomous tool loops, arbitrary remote execution, deployment, independent native MCP calls and Claude native turn integration are not implemented. Existing Claude CLI detection and resume-command workflow remain available.

This is a local integration preview. A live compatible CLI, OS authentication, native session, and provider credentials have not been tested against each user's machine; CI uses deterministic fixtures.

## Version 0.10 — chat reliability

After updating, open **Providers**, select a saved free provider and click **Test free connection**. It sends one short synthetic inference, not private conversation data. A configured key is not proof of working inference. In Chat, cloud-data approval is visible beside the composer. For private projects, explicitly authorize a trusted provider; never mislabel confidential data as public. If no provider can answer, the error shows available diagnostics (privacy policy, missing key, cooldown, discovery, network, HTTP status, context size). Retry last reuses an unanswered stored text message rather than appending a duplicate. Streaming progress shows the active model or switch reason; ordinary length-limited replies are marked instead of discarded. An in-flight API call may still take time to finish. No hidden paid fallback.

The composer accepts up to 80,000 characters including text attachments. Older reference context is reduced first, never the current task. Model context limits are estimated and the upstream can still reject long prompts. Attach up to five UTF-8 text/code files under 100 KB each (within the total character limit) or one PNG/JPEG under 1 MB. Image inference is currently restricted to eligible OpenRouter models explicitly declaring image input capability and Groq’s documented qwen/qwen3.8-27b when present in its active eligible catalog; availability and data-policy compatibility are not guaranteed. Image bytes are not retained, and must be reattached for an edited/retried image message. PDF, Office documents and arbitrary binary files are not supported. Copy buttons copy raw message text; Edit · branch creates a separate Studio chat up to the edited turn, preserving the original and its plans. This is not a native Codex edit.

Click **Refresh original history** inside an imported chat, or run Scan all again. Compatible SQLite projections can now extend an existing snapshot when a matching latest message establishes an exact overlap. Rollout mirrors may also supply a verified newer suffix. Missing fork lineage, unrecognized formats, oversized records and retention caps can still leave partial imports; there is no guarantee of exact native parity. Tests exercise browser and local HTTP with the real router and simulated upstream responses; live provider credentials are not required by CI.

## Version 0.9 — native history reconciliation and secure key persistence

After upgrading, run **Import history → Codex files · scan all**. File counts are not conversation counts. Studio reads the local title index and the newest compatible `state_*.sqlite` threads table in read-only mode to resolve stable thread IDs and native titles. When a catalog entry points unambiguously to a rollout inside the selected local sessions roots, its stable ID is used for import. Duplicate rollouts do not create duplicate IDs or replace a newer snapshot with an older one. The scan also attempts bounded, read-only recovery of missing visible user/assistant items from a compatible `thread_history_*.sqlite` database, explicitly marked partial because projections can be stale or omit fork lineage. No Codex databases or original logs are modified.

**Native catalog coverage** distinguishes unique readable imports, matched native IDs, and indexed names whose text has not been recovered. Select a missing name and use **Read selected via Codex CLI** if the official CLI is available. If neither source can supply the text, Studio does not fabricate a conversation. The account label is a local grouping label, not a verified account identity. Previously imported copies are preserved, including potentially obsolete rollout-ID copies; they are not silently merged or deleted.

On supported OS credential vaults, secure saving is now checked by default. Review the checkbox before submitting a key. Existing in-memory keys can be persisted with **Save current key securely**; the provider page explicitly reports whether the active key is saved. Saved keys remain in the OS vault, under the same service name and profile IDs across updates. Upgrading does not remove the vault, history, preferences or provider configuration. Keys previously held only in an exited process cannot be recovered; re-enter them once. If the OS vault is unavailable, the UI says so and session-only keys still disappear at exit. No plaintext credential fallback.

## Version 0.8 — complete local scan and capacity dashboard

Open **Import history → Codex files · scan all** after upgrading. The UI follows all available local scan pages (60 files per batch), including archived sessions, and reports total files examined, partial imports and grouped skip reasons. Long Codex rollouts up to 256 MiB are read with bounded retained text; oversized individual records are omitted and flagged as partial. No native file is modified. Enumeration is bounded to 15,000 entries per root and the sidebar lists at most 3,000 imported conversations; the scan is best effort, not cloud history sync. Close or pause active native sessions during the scan to avoid changing file order.

The usage drawer shows configured account cards before the first inference. OpenRouter, Cloudflare and Codex refresh buttons request account metadata only; they do not generate model output. Cloudflare account-level Neuron usage is read through the GraphQL Analytics API (requires Account Analytics: Read). The free allowance is 10,000 Neurons/day with reset at 00:00 UTC. Missing, denied or empty analytics remain unknown. Reported usage may lag and is not an authoritative live billing meter. Previous-day readings are labeled rather than displayed as current capacity.

## Version 0.7 — icon, preferences and usage

The Windows installer generates and assigns a multi-resolution custom icon to the Desktop and Start menu shortcuts. The native window also attempts to apply it to the title bar on Windows; OS caching and native rendering may vary. The app remembers theme, context mode, routing mode, streaming, optional automatic quota refresh, last conversation and usage-drawer state in local ui-preferences.json, independent of the private webview. Premium authorization and per-conversation public-data consent are deliberately not restored.

In **Providers**, use **API connections → Add another key** to register named connections for OpenRouter, Groq, NVIDIA, Cloudflare and Anthropic. Each profile has its own model selection, account ID (where required), free-account verification and private-data permission. Select the connection explicitly and configure it before use. The original default environment/vault key is preserved. Opt into the OS vault to keep a named key after restarting; otherwise it is session-only. Multiple keys are not necessarily multiple independent allowances. The router automatically fails over across eligible providers, not between accounts of the same provider to bypass rate limits. A provider-wide cooldown remains in force when selecting another key.

The bottom **Usage & limits** panel shows Studio inference attempts for the current UTC day, per provider/connection/model, response token counts when reported, errors, and last reported Groq/Anthropic rate-limit snapshots. Codex percentages come from the existing quota guard. A snapshot is not a live balance, and quotas shared by an account/organization are never added together. Use **OpenRouter ↻** in the usage drawer to query the selected connection's official free daily requests used/remaining (when its API reports them); this is metadata only. NVIDIA capacity and other unreported balances remain unknown. Cloudflare analytics is available as described above. Cloudflare daily allocation exhaustion (error 3036) waits until the next UTC day. Catalog reads are not inference attempts. Usage from other apps is not included in local counts. See [provider guide](docs/providers.md).

## Upgrade from 0.5 — repair history

After closing Studio and reinstalling from the latest ZIP, open **Import history → Repair imported history**. This refreshes previously imported Codex snapshots using the linked local rollout and native `session_index.jsonl` titles, filters recognized injected context blocks, and preserves Studio conversation IDs, messages, notes and plans. Missing originals are reported as cached-only; empty invalid cached sessions are hidden, not deleted. Run Codex files again to import additional local sessions. A recognized text transcript is still a bounded snapshot; attachments, hidden reasoning, some newer schemas and cloud-only sessions may be absent.

## First use

1. On the welcome screen choose **Connect a model** (or open Providers in the sidebar). Existing environment keys are detected. Choose an official provider, follow its setup link and connect its independent API key once (or use the official OpenRouter browser authorization and single-use code). Optional OS-vault persistence is available with keyring and a supported OS backend. No password, Google account session, purchased credits or OpenRouter key is required for independent direct inference. Confirm free-only account access and enable automatic model discovery where supported. See [provider setup](docs/providers.md).
2. Choose **Import previous chats**, then Codex files or Claude Code files. Local file imports do not need the official CLI. The official list/resume/quota features do need the installed CLI on PATH. For Claude/ChatGPT web conversations, import an extracted official JSON export. Select an account label and the desired conversation in the grouped dropdown.
3. Confirm the existing project directory and add any persistent project notes in **Project & changes**.
4. Choose Free only (default) or Smart. Private chats remain private by default; only explicitly trusted providers or a genuine local model may receive them. Mark a conversation public only when its history, notes, task and selected files can safely be shared.
5. Select a chat and send a message from the bottom composer. For coding, choose **Project files** or **Project & changes**, describe the task, select suggested files, preview their local contents, then generate and approve the colored diff.

You do not need to create a new project if you already have one. Importing history and opening the UI do not consume Codex model quota. Inference still requires at least one configured eligible provider or a real local model. Free access is subject to that provider's limits.

## Mobile access

The interface adapts to narrow displays, but remote mobile access is intentionally not enabled. The server stays on loopback; a phone cannot connect directly. A future remote companion would require authenticated encrypted transport and scoped file permissions. Do not expose the port or share the private session URL.

## Context memory

Select Compact (8,000 characters), Balanced (24,000, default), or Extended (100,000). Studio combines recent turns with locally ranked relevant older messages and saved notes. Context preview shows how many messages and characters will be included. Extended mode can fall back to the balanced prompt for a model whose known context capacity is too small. These are character budgets, not token guarantees. Edit plans keep a smaller history budget to leave space for source files. This is deterministic retrieval, not a semantic embedding index or LLM summarizer; no inference is used to retrieve context.

## Conversation continuity

| Source | Import method | Continue inside Studio | Native resume |
| --- | --- | --- | --- |
| Codex | Local JSONL; optional official app-server list/read | Yes | Official CLI, when quota/auth allow |
| Claude Code | Local JSONL sessions | Yes | Official CLI, when quota/auth allow |
| Claude web | Official exported JSON | Yes | Not automatically |
| ChatGPT web | Official exported JSON | Yes | Not automatically |
| Other | Generic exported text JSON | Yes | Provider-specific; not implemented |
| Studio | Persistent local conversations | Yes | Not applicable |

The original transcript is never overwritten. Use Sync from original to refresh the linked native snapshot. On compatible Codex versions, explicitly review and queue a Studio-only handoff to the original native UUID using the official codex queue command, after authorizing a premium invocation and refreshing quota. Native processing is not guaranteed by queue acceptance. Claude Code uses native resume and the reviewed copyable handoff. Studio keeps a local snapshot and new Studio messages. For a supported native session it provides a resume command and copyable handoff. Refresh imports without losing your Studio turns. See [history guide](docs/history.md) for precise formats, bounds, remote-machine limitations and privacy.

## Intelligent routing

| Mode | Policy |
| --- | --- |
| Free (default) | Eligible free/local models only. Never invokes a premium adapter. |
| Smart | Free first; eligible premium provider may be used after failed attempts if the user authorized a call allowance. |
| Quality | Prefer an eligible authorized premium provider; otherwise use available free/local options. |

The local router ranks models by observed response success, validation, latency, quality prior and optional synthetic probes. It refreshes configured catalogs, observes rate-limit cooldowns, and tries other eligible candidates within a bounded attempt budget. No model is paid merely because it is listed in a catalog.

Use **Quota and premium permission** to authorize a bounded number of premium invocations in the current Studio process (default zero). This is not a monetary cap. Set hard spending limits at the provider before authorizing billing.

## Providers

**Direct-first routing:** Groq, NVIDIA, Cloudflare and local inference are independent of OpenRouter. OpenRouter defaults to Fallback only (used when direct routes are unavailable or after bounded failures). Choose Discovery only to prohibit all OpenRouter inference, including legacy helper commands, or Full access to compete normally. Discover free model listings reads catalog metadata only; anonymous access is attempted first, and a connected key may be used for metadata if required. A free listing on OpenRouter is not proof of direct API eligibility.


- OpenRouter: automatic zero-price :free catalog discovery. No credit purchase required by Studio.
- Groq: official direct API, confirmed free-only account and optional account-level discovery.
- Cloudflare Workers AI: independent direct API, confirmed Workers Free account, account ID and token; optional text-model catalog discovery. Hosted Workers AI models only; no external AI Gateway routing.
- NVIDIA NIM: official direct API, currently approved free-only models and expiring account attestation.
- Ollama-compatible loopback inference: explicitly approved truly local models.
- Codex: official installed CLI, optional subscription bridge with fresh quota snapshot.
- Claude API: official native Messages API, explicitly authorized paid models.
- Other OpenAI-compatible HTTPS endpoints: explicitly configured premium adapters.

See [provider setup](docs/providers.md). Free eligibility is not inferred from unknown price metadata. Groq/NVIDIA/Cloudflare require confirmation that the account cannot incur charges. If all legitimate capacity is exhausted, Studio stops rather than evading limits.

## Work on an existing project

The local file suggester uses Git when available or a bounded local directory scan; it ranks small text files by task terms. It never uploads files automatically. Select up to five files, optionally add explicit new filenames, and generate an edit plan. Python/JSON syntax is validated. An optional Docker gate can run unchanged trusted Python acceptance tests in a restricted container; the base application never installs Docker or pulls an image on its own.

Review the diff, then apply. Stale source hashes and unauthorized paths are rejected. Saved plans are linked to conversations and can be reopened. Work on a Git branch and run your trusted project tests before committing. Studio does not run arbitrary model-generated shell commands or deploy code automatically.

## Live quota and streaming

The optional **Read official Codex quota** action uses the installed app-server's read-only rate-limit RPC. You may opt into refreshing stale readings when eligible premium Codex routing is enabled. Unknown or unsupported quota schemas remain blocked; the manual reading is still available. No login/token scraping is used. Verify the official CLI is configured for the intended account and subscription. The bridge does not monitor every in-session quota change.

Chat can show live SSE text for supported HTTP providers; disable streaming if an endpoint does not support it. Failed partial streams are not saved as final answers. Codex, Cloudflare and validated code-edit plans use non-streaming completion in this preview.

## Existing Codex integration (optional)

```sh
codex-economy install
codex-economy doctor
```

If official RTK is already installed, codex-economy install --rtk enables its supported hook after you review the change. This preserves existing Codex instructions. The separate Studio router is not injected into normal Codex desktop chats. See [Codex integration](docs/codex-integration.md).

## Verification

From an extracted checkout:

```sh
python -m unittest discover -s tests -v
python launch.py --help
```

CI runs on Linux, Windows and macOS with Python 3.11 and 3.12, plus a Linux Docker acceptance job, a real Chromium browser smoke test with mocked inference, and a Windows per-user installation check. The embedded native window still needs real desktop validation. Provider requests are mocked in tests; real API compatibility, savings, account terms and native CLI behavior require local verification. See [measurement](docs/measurement.md).

## Important limitations

- Early preview, not a full replacement for Codex or Claude Code. No autonomous general shell agent, fully automatic repository editing, complete cloud history sync, or cross-provider native transcript writing.
- The browser is a local interface, not a public SaaS. Use it on the machine holding the code and history. No remote deployment by default.
- Durable chat, source snapshots, notes and plans are local and unencrypted by this application. Read [SECURITY.md](SECURITY.md) before importing private history.
- Actual quota and monetary savings have not been established. The premium allowance counts invocations, not money or internal Codex turns.
- No Google login, Antigravity, OpenCode dependency, scraped credentials, account sharing or paid fallback in Free mode. Independent providers do not share authorization or quotas; no automatic registration or universal key is available.

[Architecture](docs/architecture.md) · [History](docs/history.md) · [Providers](docs/providers.md) · [Security](SECURITY.md) · [Install with Codex (optional)](docs/install-with-codex.md) · [Changelog](CHANGELOG.md)

MIT-licensed independent project; not affiliated with OpenAI, Anthropic, NVIDIA, Groq, Google, RTK or OpenRouter.
