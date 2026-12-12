# Codex Economy / Economy Studio

**Free-first coding, smart model switching, and continuation of existing projects.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Version **0.23.1 preview** is a local, independent workspace for multiple model providers. It does not need Codex quota, OpenCode, a Google account or another paid subscription to start. It provides a dedicated desktop window, a focused chat workspace, searchable source/account/project conversations, native title repair, provider cards and refined form controls, separate project and settings views, local code preview, reviewed diffs, and persistent history. The same interface is available as a portable browser fallback.

## Start in minutes — no Codex required

Install and upgrade from the default `main` branch only. This is a source preview, not a signed release or a published PyPI package. For prerequisites, upgrades, troubleshooting, and clean installation see the [complete installation guide](docs/installation.md).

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

## Version 0.23.1 — Evidence-backed access and partial file edits

Linked agent prompts and receipts include authoritative effective access, and the UI reports the selected access rather than just the saved write checkbox. Explicit false claims of an unlinked workspace after successful tools are rejected locally and enter the existing bounded model correction/fallback path. Genuine permission and tool failures still stop as appropriate. For existing UTF-8 files up to 1 MB, read_range returns up to 120 lines/6 KB of exact text with a full-file hash; patch replaces a unique exact substring (up to 6 KB), checks the observed hash, validates Python/JSON syntax and atomically writes with readback. Full replacement remains limited to 12 KB. No expanded filesystem or command permission is granted; blocked/sensitive paths, symlinks, hardlinks and uncertain writes remain guarded. The receipt includes bounded actual failure details.

## Version 0.23.0 — Independent Self-Repair workbench

Open **Settings & quota → Open Self-Repair**, the Windows **Repair Economy Studio** shortcut, or run `python repair_manager.py gui`. Diagnose is offline and reports syntax, bundled test availability and recent execution counts without transmitting chats, keys or raw logs. Enter a concrete repair objective and 1–3 application module/symbol targets (e.g. `smart.py:Router.run`). Explicitly authorize sending selected source excerpts and the objective to existing trusted free/local connections. The independent process uses the original installed router, not the live execution agent. The model proposes bounded exact text replacements; all candidates are separate copies, never direct edits to the running installation. Use **Suggest target** to classify a recent local failure without sharing raw receipts. **Repair & test** prepares and tests a candidate and may make one additional proposal using only recognized failing test identifiers; neither round activates automatically. Review the diff; test with an already installed local Docker image `python:3.12-slim` (network disabled, read-only source, no credentials or home mounts). Activation requires a passing test result for the exact candidate and explicit review/authorization. Reopen using the installed Studio shortcut; it selects the tested candidate. Rollback selects the previous verified copy or original installation. A candidate crash requests rollback for the next launch. Manual install upgrades invalidate older candidate pointers. No automatic source upload, commits, dependency installation, paid calls or background repair; generated code is not trusted simply because tests passed. If Docker is missing, diagnosis and proposals remain available but activation is blocked. If the original router or all providers fail, offline diagnosis and rollback remain available, but model-generated fixes cannot be guaranteed.

Portable users can use `python repair_launcher.py` (browser) or `python repair_launcher.py --native` (native) to honor the active repair pointer. The original `launch.py` still starts the unmodified installation directly.

## Version 0.22.11 — Recover conversational objectives and explain local failures

Recognized explicit continuation phrases (including Persian and English) recover the original objective from the matching local receipt or paired historical user message. A fresh run inspects current state instead of replaying operations; uncertain or pending receipts are not resumed automatically. Recognized questions about the prior failure are answered locally from the receipt, without contacting any model. New receipts retain the original objective and bounded tool error categories (not raw command output), so failure analysis is more useful. A model that repeatedly proposes ineffective actions is deprioritized until verified progress. Native/structured agent requests and strict recovery streams use a shorter network timeout; when another provider is available a timeout prefers switching over retrying the same request. Persistent network outages or provider errors remain possible.

## Version 0.22.10 — Agent routing diagnostics and JSON compatibility

Agent decisions now try up to six candidates and prefer independent eligible providers before another model on the same provider. Groq's documented JSON Object Mode is used for Qwen 3.8 27B and GPT-OSS text-action compatibility; local validation still controls execution. Up to two bounded validation repairs and two native compatibility fallbacks per decision remain subject to the time/stop/quota guards. Check agent eligibility in Providers reads catalog metadata and reports missing inference policy, private trust, cooldown and actual model IDs without inference. NVIDIA's save flow shows these results. Automatic mode requires an empty manual model list. No settings or privacy consent are silently changed. See https://console.groq.com/docs/structured-outputs and https://console.groq.com/docs/reasoning.

## Version 0.22.9 — automatic NVIDIA discovery

NVIDIA can discover free text/chat models automatically after the user confirms a free-only developer account. Keep Model IDs empty and enable Automatic discovery; existing manual allowlists still restrict routing. Studio intersects the live authenticated /models catalog with a dated snapshot of official free hosted chat endpoints (2026-12-09, expires after 30 days), and checks additional IDs against bounded public NVIDIA model-page metadata without credentials or inference. New models require positive availability, exact hosted chat example and text input/output; non-chat, explicitly inactive, retired or unknown entries are excluded. The known snapshot is not a live guarantee of current price or account entitlement. Public HTML checks are best effort and fail closed on layout changes, timeouts or missing evidence; the user may still manually approve verified models. Public model-page checks are capped at 32 IDs per refresh with a per-hour cache; official account catalog remains required. Native agent tools are enabled for documented supported NVIDIA models; usage, account verification, cooldown, private trust and free-only guards remain unchanged.

Sources: https://build.nvidia.com/models?page=1&pageSize=96 ; https://docs.api.nvidia.com/nim/docs/product ; official individual model pages under https://build.nvidia.com/ (including nvidia/nemotron-3.5-super-vl-120b-a12b, nvidia/nemotron-3.5-lightning-30b-a3b and nvidia/nemotron-3-ultra-550b-a55b). The deprecated DeepSeek v4.1 Flash endpoint is excluded from automatic discovery.

## Version 0.22.8 — NVIDIA key-first setup

Save an NVIDIA key before selecting models. Studio saves or detects the credential and fetches the official model catalog without inference. Select eligible model IDs and explicitly verify free-only access before saving the inference configuration. Catalog presence alone does not establish free entitlement; automatic inference discovery remains disabled for NVIDIA. If the catalog request fails, the key remains available for retry. This version also corrects the agent progress tracker so receipt field names do not overwrite logical operation identities.

## Version 0.22.7 — progress-aware agent budget

The agent starts with 16 decisions and extends in 16-decision blocks up to 64 when distinct successful operations demonstrate progress. A 30-minute cooperative time budget and an eight-decision stagnation limit bound work. Identical declined commands are not proposed to the user again in the same run; repeated exact operations without a verified project change are bounded. The operation identity includes exact argv and cwd, so a different successful command no longer clears an unrelated failure. Receipts record budget extensions and suppressed repeats. These are decision budgets, not hard provider token limits; a decision can involve several model requests. No additional permission is granted; manual approvals and uncertain execution stopping rules remain in force.

## Version 0.22.6 — Full access ordinary command automation

Full access grants now authorize a conservative set of ordinary machine inspection and trusted project build/test commands without repeated approval. Existing Full access grants require a one-time explicit upgrade on the next send. Unknown, shell, privileged, destructive, installation, network transfer and other commands outside the fixed policy still require exact approval; the policy is not a sandbox. Build/test commands execute project code and may have side effects. Read only and Can edit project retain their previous permissions. Automatic commands do not count against the manual approval limit; all commands remain subject to the overall run budget. Receipts record the approval mode.

## Version 0.22.5 — provider list cleanup

Direct Anthropic API is temporarily hidden and excluded from active routing, including previously configured connections. Its adapter and stored credentials/settings remain intact for possible future reactivation. Historical usage is retained.

## Version 0.22.4 — recover interrupted agent decisions

An interrupted free Cloudflare/Groq non-streaming decision can recover once per decision using a strict text stream and the compact context when available. Only a complete response is sent to the same action validator; incomplete streamed JSON is discarded. No operation is replayed, and no new command or file permission is granted. Authentication, rate limits, TLS and provider-wide failures are not bypassed. A recovery request can consume free usage; it cannot guarantee recovery of a persistent provider or network outage. The cross-platform absolute-path regression fixture uses the approved canonical path rather than an OS-specific temporary directory alias.

## Version 0.22.3 — recover missing reads and reduce agent context

The agent now receives the exact approved project root and a compact alternative prompt that preserves the complete current objective, tool permissions and operation metadata. Bulky historical results are explicitly omitted or shortened; full source is never presented as complete if cut. Groq can use the reduced context when it fits its conservative free-tier request budget. A write proposed before reading is converted to a safe read, discarding the proposed replacement; the next decision must produce a new edit using the observed hash. Literal absolute paths within the approved root normalize to relative paths. Terminal cwd "." or a relative project subdirectory resolves against the approved root before exact approval. Traversal and outside-project file operations remain blocked. Stale hashes are still rejected. Recovery is bounded; external rate limits, unsupported files and invalid model output can still stop work.

## Version 0.22.2 — Stop current response

The composer shows Stop next to Send/Queue during a running chat or linked execution agent. Stop is cooperative: it stops reading streamed text at the next chunk and prevents new model attempts or agent operations. A blocking HTTP request or already executing command may need to finish or time out; completed changes are not undone, and provider usage may still be counted. Partial streamed text is saved as incomplete. Waiting messages remain paused until Resume queue; they are neither discarded nor automatically executed. Completed or uncertain mutations still require review. Native Codex and staged project workflow retain their own stop controls.

## Version 0.22.1 — idle send and DNS recovery

An idle failed request no longer labels the composer Queue. A fresh explicit Send with no other waiting messages retires the previous failure without replaying it. If the previous agent may have changed files, run commands, or returned an uncertain outcome, review confirmation is required. Existing waiting work remains paused until explicitly resolved. Provider tests are available after an idle failure. DNS resolution failures get one bounded retry through the normal system resolver; explicit provider retest clears DNS cooldown, not rate limits. Persistent DNS failure still requires working network/DNS access on the computer running Studio. No TLS bypass, alternate IP, proxy or paid fallback is introduced.

## Version 0.22 — reliable agent actions

The agent advertises native local function tools to supported Cloudflare Gemma 4, GLM-4.7-Flash and GPT-OSS-20B models and Groq GPT-OSS models. This is a typed proposal interface, not provider-hosted tool execution. Studio still validates every action and enforces the saved permissions, observed file hashes and exact command approvals. Other models use JSON actions; a single complete JSON code fence is accepted, but ambiguous/multiple objects and duplicate fields are rejected. A native HTTP 400/422 can fall back to JSON once per decision; 403/429 and trust restrictions are never bypassed. The model receives a fixed local validation reason and gets one bounded same-model correction per decision before fallback. Agent-specific validation history influences model selection. Observed file hashes are retained in the action context, and local receipts record rejection reasons and stop reason without raw rejected output. Provider entitlements and live account quota still need to be valid. Native API behavior is tested with fixtures, not a live paid or private account.

## Version 0.21 — simplified access and resilient chat

The chat composer now has No project, Read only, Can edit project and Full access. Full access must be enabled in the reviewed saved grant for the selected local computer or SSH server, then selected explicitly. It adds terminal commands with an absolute working directory outside the project; each new command needs exact one-use approval. It is not GUI control or privilege elevation. No project uses ordinary text chat even when a grant is saved. The remaining project settings are under Project access; advanced exact commands are collapsed. Detected SSH targets, literal ports and unambiguous literal remote cd paths are suggested from Codex execution history (including uniquely matched edited copies). Only inert metadata is recovered, not credentials or remote commands. A manual host and port are available if detection fails. Existing noninteractive SSH authentication and verified host keys remain required. Failed messages stay in the transcript or recoverable queue state, not the list of waiting messages. A compact failure bar exposes Details and Dismiss; waiting work still requires explicit resume. One interrupted free streaming request can fall back to non-streaming; permission/quota failures are not bypassed.

## Version 0.20 — agent-native chat and access levels

Select **Link project** once in the chat composer (or **Custom access…** in the access selector). Choose an existing local directory or detected SSH destination and its project directory. Review and save the exact permissions. Studio checks the directory and connection without inference. The grant belongs to this conversation and persists across restart; imported history and edited branches never grant access automatically. Send and Enter now invoke the free/local agent for ordinary conversation and real work. Questions may return plain answers without tools.

The composer access selector applies to each new message: **Read only** permits file listing/reading and disables all writes and commands (including pre-approved commands); **Workspace** enables only the saved project permissions; **Custom access…** opens the editor for that permission ceiling. The selected level is saved per conversation. Queue entries capture the selected level and grant revision when submitted. Changing the selector affects future messages, not earlier queued messages. Cancel waiting jobs or stop the active run if needed. Revoke/change the grant when the queue is resolved; changing the local project root revokes it automatically. Pre-approved exact commands are recurring permissions (at most twice per message), while new commands require an exact one-use approval displayed in chat. Commands are not sandboxed.

Linked chat uses free/local models with saved private-data trust; it does not spend Codex quota. Existing native Codex and staged project supervisor paths remain separate. Linked messages are text-only (up to 12,000 characters). Blocked/uncertain operations pause the queue; inspect the saved receipt and do not blindly retry. Unlinked conversations remain text-only and disclose that no tools are available. No unrestricted server access is granted by the selector.

## Version 0.19 — local and VPS execution agent (engine design)

In 0.20 the execution engine is accessed via **Link project**, then ordinary chat. Unlike ordinary chat or staged edit plans, this is a real bounded execution loop: a free/local model requests a typed operation, Studio validates the operation, runs it, records a receipt and returns its result to the next model step. No Codex quota is used. A saved per-connection private-data trust setting is required for cloud workers; public-only chat permission does not authorize tool output.

Select Local project or VPS via an existing SSH destination. Enter the absolute project directory on that machine. For VPS use a configured OpenSSH alias with existing noninteractive authentication, an already verified host key, and Python 3 on the remote host (Python 3.9+). The remote shell receives only the fixed Python helper invocation; structured input travels over stdin. No key files, passwords or credentials are extracted. A history-only destination may not recover its old port or identity options; use a configured SSH alias instead.

Approve file writes if desired. The agent can list directories, read small ordinary UTF-8 files, and create project subdirectories or create/replace approved project text files after reading the old hash. Writes are atomic and read back for verification; missing parents, symlinks, hardlinks, hidden/sensitive paths and oversized files are rejected. There is no deletion tool. These are real changes, not staged proposals. No automatic rollback.

Optionally authorize exact commands as one JSON argv array per line, for example:

```json
["git","status","--short"]
["python3","-m","unittest"]
```

Pre-approved exact argument arrays may run up to twice each. Alternatively enable new command requests: the model proposes an exact argv, and Studio displays the destination, project and arguments for one-click approval or denial. No command is executed before approval; approved new commands run once. No shell interpolation is performed by Studio. You do not have to type or copy the generated command. Commands use your existing OS identity, are not sandboxed and may affect anything the identity can access; review them carefully, especially service restart/deployment, Docker and privileged commands. Tool results may be shared with privately trusted model connections; the secret-pattern detector is incomplete. Keep credentials and production secrets out of the selected workspace and command outputs.

The run is bounded to 16 model decisions and a cooperative time budget. Stop prevents new operations; an active request/command may finish first. Timeout or lost execution receipt stops the run instead of replaying a possible write or command. Local receipt files in `agent-runs/` preserve pending/finished operation metadata, exit codes and file hashes. The transcript distinguishes model claims from Studio-generated execution evidence. A successful command is not proof of deployment or service health; approve relevant verification commands. In 0.20, linked ordinary chat and its FIFO use this engine automatically; unlinked conversations and native Codex sends remain separate. Live VPS acceptance requires the user's authorized machine.

## Chat queue

Send clears the composer immediately. Subsequent messages can be queued while a response is running. Waiting messages appear in a separate list and are not included in model context until their own turn starts. The local server executes one chat at a time; a failed request pauses that conversation. Retry the last saved message, or dismiss it and explicitly resume the queue. Cancel waiting messages without sending them. Queue settings are captured at submission and provider changes are blocked while work is pending. The queue survives a page reload while the same local server runs; pending messages are not saved across application shutdown. Native Codex sends are separate explicit operations and are not queued. Do not close the app with waiting messages.

## Version 0.18 — resumable project management

The multi-step workflow now supports up to 20 explicitly approved small files (96 KB combined), up to eight implementation steps, and two automatic repair rounds after failed tests or model review. Individual steps still target at most five files within the original size limits. Large projects use a compact file/symbol map and staged source rather than repeatedly sending every file. The planner receives selected historical context once; implementation and review use the objective, project notes, and bounded stage summaries. Large diffs receive per-file free-model reviews followed by a summary review. The manager does not claim that a summary review is equivalent to inspecting the full diff.

Completed stages are checkpointed in the local Studio state directory. After interruption or quota exhaustion, choose Resume saved workflow; original source and test fingerprints must match. Only unfinished stages are repeated. An interrupted in-flight call may need to be repeated after fresh approval. An opt-in free-only workflow can automatically resume at a known provider quota cooldown while the same Studio process remains open (up to three attempts within 24 hours). Provider-policy changes prevent auto-resume; Cancel automatic resume keeps the checkpoint without scheduling more calls. Closing Studio preserves the checkpoint but requires manual resume; Codex-supervised work always requires fresh approval after interruption. The original workspace is unchanged until the final reviewed Apply operation. Raw test logs are not automatically uploaded. Tests require the optional trusted Docker gate. Larger repositories still require explicitly scoped batches.

## Version 0.17 — bounded multi-step project planning (original design)

In Project & changes, describe one concrete coding objective, select 1–5 approved files, then use **Run multi-step project plan**. The workflow plans up to three stages, implements each using eligible free/local models on staged source, and reviews the combined diff. Optionally select unchanged trusted Python tests for the existing restricted Docker gate. A successful review produces a saved edit plan; review and apply it once. Model approval is advisory, not proof of correctness. A rejected review, test failure, unavailable provider or cancellation stops without writing project files. Stop requests are observed between stages; the current model request may finish first. The original workflow used a ten-minute time budget. In 0.18, the resumed workflow uses a twenty-minute per-run budget checked between stages, not a hard in-flight timeout.

By default the planner and reviewer also use free/local models. To explicitly use Codex as supervisor, configure its existing CLI adapter, select Smart or Quality in Chat, authorize at least two premium invocations in Settings, and check **Use Codex as supervisor**. The supervisor uses up to two Codex CLI invocations (plan and review); worker stages remain Free only. The existing account check, quota guard and data permission apply. No other paid provider is a substitute for the supervisor. Codex runs in the existing read-only CLI adapter in a temporary working directory with approval requests denied and an explicit OpenAI provider override, not the original interactive native thread. Configured native integrations may still have separate external tool permissions; use only a trusted CLI configuration. Two invocations are not a hard cap on internal turns or quota consumed. This is a bounded selected-file workflow, not an unrestricted autonomous project agent, automatic remote deployment, or a guarantee of task completion. Ordinary chat remains single-response.

Integrations now displays optional RTK, ripgrep and Docker detection. The RTK version check does not verify its Codex hook or actual quota savings; see [Codex integration](docs/codex-integration.md).

## Version 0.16 — reviewed native context transfer

In the chat composer, Enter sends using the normal routing button. Ctrl+Enter (Cmd+Enter on macOS) or Shift+Enter inserts a new line. An Enter used to confirm IME composition is not treated as a send action.

For a linked local Codex conversation, open the chat details menu (⋯), choose **Review Studio context for Codex**, inspect the exact batch and explicitly choose **Transfer reviewed context**. Close other active native clients before transferring. The installed official App Server must confirm the original idle thread, ChatGPT account, OpenAI provider and read-only shell policy. The operation calls the documented `thread/inject_items` RPC without starting a model turn or spending a Studio premium invocation. It transfers only new Studio messages as a labelled, user-approved reference, not a forged native answer. The local receipt prevents automatic duplicate retries, even after restart. A lost acknowledgement blocks further transfers to that thread; inspect the original rather than retrying. Possible secrets are rejected; review all text yourself. The result distinguishes accepted model history from a reference marker visible through the official reader. Native desktop bubble parity and actual local CLI compatibility remain unverified. For visible native user turns, use the separate explicit Send via Codex or reviewed handoff, which can consume quota.

## Version 0.15 — clean chat and local native sync

The chat header is a single title row with a routing indicator and an on-demand conversation details menu (⋯). History coverage, refresh and paging controls, source information and diagnostic status live in that menu. The composer no longer contains repeated policy text or a public-data checkbox. Set the persistent, connection-specific **Trust this provider with private project data** option in Providers if you trust that provider to receive project context. Untrusted cloud providers remain blocked for private data. The optional temporary public/synthetic conversation permission is still available in Settings & quota. Neither existing trust decisions nor credential storage are changed automatically.

When Studio regains focus or starts with a linked chat selected, it checks that chat's existing local native transcript for new visible messages. This is a read-only operation with no model request. It reconciles exact matching history, retains Studio messages, and refuses divergent snapshots rather than guessing. The details menu reports the sync result. Official refresh remains available; existing native history retention and format limits apply. Opening a linked Codex UUID still attempts the official reader. Other linked chats are refreshed as they are opened or selected and revisited; this is not a continuous all-account/cloud sync service.

Studio-generated responses remain stored in Studio. In 0.16, the explicit reviewed context transfer above can append a labelled reference to Codex model history; it does not automatically write native Codex/Claude conversation bubbles. Codex App Server exposes thread/inject_items for model-visible history, which does not promise a visible desktop transcript or portable execution state. We deliberately do not rewrite native rollout files or databases. The existing reviewed native handoff remains available and can consume native quota. True two-way visible history requires a compatible, verified official write path, provenance and duplicate/conflict handling.

For earlier milestones see [historical preview notes](docs/release-notes.md) and [changelog](CHANGELOG.md).

## First use

1. On the welcome screen choose **Connect a model** (or open Providers in the sidebar). Existing environment keys are detected. Choose an official provider, follow its setup link and connect its independent API key once (or use the official OpenRouter browser authorization and single-use code). Optional OS-vault persistence is available with keyring and a supported OS backend. No password, Google account session, purchased credits or OpenRouter key is required for independent direct inference. Confirm free-only account access and enable automatic model discovery where supported. See [provider setup](docs/providers.md).
2. Choose **Import previous chats**, then Codex files or Claude Code files. Local file imports do not need the official CLI. The official list/resume/quota features do need the installed CLI on PATH. For Claude/ChatGPT web conversations, import an extracted official JSON export. Select an account label and the desired conversation in the grouped dropdown.
3. Confirm the existing project directory and add any persistent project notes in **Project & changes**.
4. Choose Free only (default) or Smart. Private chats remain private by default; only explicitly trusted providers or a genuine local model may receive them. For a wholly public or synthetic conversation, use its temporary permission in Settings & quota. For private work, explicitly save trust for the selected connection in Providers; never mark confidential data public. Review that trust before changing providers.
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

The original transcript is never overwritten. For linked local conversations, Studio checks native history on focus or selection; use the conversation details menu to refresh on demand. A divergent snapshot is not silently reconciled. On compatible Codex versions, explicitly review and queue a Studio-only handoff to the original native UUID using the official codex queue command, after authorizing a premium invocation and refreshing quota. Native processing is not guaranteed by queue acceptance. Claude Code uses native resume and the reviewed copyable handoff. Studio keeps a local snapshot and new Studio messages. For a supported native session it provides a resume command and copyable handoff. Refresh imports without losing your Studio turns. See [history guide](docs/history.md) for precise formats, bounds, remote-machine limitations and privacy.

## Intelligent routing

| Mode | Policy |
| --- | --- |
| Free (default) | Eligible free/local models only. Never invokes a premium adapter. |
| Smart | Free first; eligible premium provider may be used after failed attempts if the user authorized a call allowance. |
| Quality | Prefer an eligible authorized premium provider; otherwise use available free/local options. |

The local router ranks models by observed response success, validation, latency, quality prior and optional synthetic probes. It refreshes configured catalogs, observes rate-limit cooldowns, and tries other eligible candidates within a bounded attempt budget. No model is paid merely because it is listed in a catalog.

Use **Quota and premium permission** to authorize a bounded number of premium invocations in the current Studio process (default zero). This is not a monetary cap. Set hard spending limits at the provider before authorizing billing.

Enable **Settings → Lock Studio to free/local models** to use Free for all Studio inference and revoke the current premium allowance. The lock persists across launches and blocks Codex supervision and native turns initiated by Studio. Free-provider rate limits still apply. The previous mode and quota-refresh preferences return when the lock is turned off.

Use **Projects → Run multi-step project plan** for staged planning, implementation and review. Roles run sequentially and can use the same free model. Studio records up to 16 model attempts per run and keeps the checkpoint when it reaches the limit. Review the combined diff before applying it.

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

## Native runtime and tools

In Integrations, inspect locally installed CLIs, MCP/plugin names, memory files, and SSH targets without executing discovered commands or exporting credentials. Read native memory or MCP status only after explicit approval. Use **Send via Codex** on a linked idle Codex thread with a valid workspace, fresh quota and a premium invocation authorization. This uses the installed official App Server and a verified read-only shell policy; configured MCP servers may have their own permissions. The independent tool gateway supports bounded, individually approved read-only operations; it is not an autonomous shell agent. Review tool results before attaching them to chat. See [security](SECURITY.md) and [history](docs/history.md).

## Work on an existing project

The local file suggester uses Git when available or a bounded local directory scan; it ranks small text files by task terms. It never uploads files automatically. Select up to five files, optionally add explicit new filenames, and generate an edit plan. Python/JSON syntax is validated. An optional Docker gate can run unchanged trusted Python acceptance tests in a restricted container; the base application never installs Docker or pulls an image on its own.

Review the diff, then apply. Stale source hashes and unauthorized paths are rejected. Saved plans are linked to conversations and can be reopened. Work on a Git branch and run your trusted project tests before committing. Studio does not run arbitrary model-generated shell commands or deploy code automatically.

## Live quota and streaming

The optional **Read official Codex quota** action uses the installed app-server's read-only rate-limit RPC. You may opt into refreshing stale readings when eligible premium Codex routing is enabled. Unknown or unsupported quota schemas remain blocked; the manual reading is still available. No login/token scraping is used. Verify the official CLI is configured for the intended account and subscription. The bridge does not monitor every in-session quota change.

Chat can show live SSE text for supported HTTP providers; disable streaming if an endpoint does not support it. Failed partial streams are not saved as final answers. Cloudflare supports the documented OpenAI-compatible SSE chat endpoint and can also return non-streaming JSON. Native Codex turns can stream through the explicitly approved App Server integration. Validated edit plans use complete responses.

## Existing Codex integration (optional)

```sh
codex-economy install
codex-economy doctor
```

If official RTK is already installed, `codex-economy install --rtk` enables its supported hook after you review the change. See [Codex integration](docs/codex-integration.md).

Codex can hand a focused edit to Studio from its terminal with `studio.py edit --root <workspace> --file <relative-path> --local-model <id>`. Pass the task on stdin and add `--test-file` to run a trusted Python acceptance test in Docker. `--session <id>` shows the proposal in the matching Studio conversation. `studio.py review <saved-plan> --local-model <reviewer-id>` requests a separate verdict. Verify the diff before applying it with `studio.py apply`. These local-model commands require zero premium calls. The ongoing Codex conversation still uses its own quota.

For a local inference runtime on a different port, set `url` to its `http://127.0.0.1:<port>/v1` endpoint in the `local` provider configuration. List optional heavier models in both `models` and `manual_models`. **Project & changes** shows them under **Review model**, while ordinary chat and implementation use the other eligible models.

## Usage and provider limits

The bottom usage panel reports locally measured requests and reported tokens; it is not a billing meter. Provider-specific daily/minute limits and eligibility may change. Cloudflare Workers AI uses a daily Neuron allowance reset at 00:00 UTC; Groq limits are model/account-specific, including minute and daily request/token constraints. Observe provider responses and cooldowns instead of assuming a fixed reset clock for every provider. Unknown capacity stays unknown. See [provider setup](docs/providers.md) and [measurement](docs/measurement.md).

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

[Installation](docs/installation.md) · [Architecture](docs/architecture.md) · [History](docs/history.md) · [Providers](docs/providers.md) · [Security](SECURITY.md) · [Install with Codex (optional)](docs/install-with-codex.md) · [Changelog](CHANGELOG.md)

MIT-licensed independent project; not affiliated with OpenAI, Anthropic, NVIDIA, Groq, Google, RTK or OpenRouter.
