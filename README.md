# Codex Economy / Economy Studio

**Free-first coding, smart model switching, and continuation of existing projects.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Version **0.4.0 preview** is a local, independent workspace for multiple model providers. It does not need Codex quota, OpenCode, a Google account or another paid subscription to start. It adds a browser-based local UI, source/account conversation dropdown, read-only native history imports, persistent chat and project memory, and reviewed changes to existing project files.

## Start in minutes — no Codex required

You need Python 3.11+ (from https://www.python.org/downloads/). The portable UI has no mandatory third-party Python packages, Git, Docker, Node.js or server deployment.

### Option A — portable ZIP (simplest)

1. [Download the current preview ZIP](https://github.com/LordHoborg/codex-economy/archive/refs/heads/main.zip).
2. Extract it to a normal folder outside your private project.
3. On Windows, double-click **Start Studio.cmd**. On macOS/Linux, open a terminal in the extracted folder and run:

```sh
python3 launch.py
```

On Windows you can also run py -3 launch.py. A browser opens on a private 127.0.0.1 URL. Keep the launcher terminal open. Ctrl+C stops the local service. If the browser does not open, use the exact private URL printed by the launcher. Do not share that URL or expose the loopback server publicly.

### Option B — install a reusable command

If you already use pipx and Git:

```sh
pipx install git+https://github.com/LordHoborg/codex-economy.git
economy-studio
```

The same command opens the interface; economy-studio --help lists CLI features. This preview is not published to PyPI.

## First use

1. Open **Providers and keys**. Existing environment keys are detected. Choose an official provider, follow its setup link and connect its independent API key once (or use the official OpenRouter browser authorization and single-use code). Optional OS-vault persistence is available with keyring and a supported OS backend. No password, Google account session, purchased credits or OpenRouter key is required for independent direct inference. Confirm free-only account access and enable automatic model discovery where supported. See [provider setup](docs/providers.md).
2. In **Import existing conversations**, choose Codex files or Claude Code files. For Claude/ChatGPT web conversations, import an extracted official JSON export. Select an account label and the desired conversation in the grouped dropdown.
3. Confirm the existing project directory and add any persistent project notes under **Project workspace and memory**.
4. Choose Free only (default) or Smart. Private chats remain private by default; only explicitly trusted providers or a genuine local model may receive them. Mark a conversation public only when its history, notes, task and selected files can safely be shared.
5. Send a message or choose **Suggest project files** and generate a reviewed edit plan. Approve the diff to apply changes to the existing project.

You do not need to create a new project if you already have one. Importing history and opening the UI do not consume Codex model quota. Inference still requires at least one configured eligible provider or a real local model. Free access is subject to that provider's limits.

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

CI runs on Linux, Windows and macOS with Python 3.11 and 3.12, plus a Linux Docker acceptance job and a real Chromium browser smoke test with mocked inference. Provider requests are mocked in tests; real API compatibility, savings, account terms and native CLI behavior require local verification. See [measurement](docs/measurement.md).

## Important limitations

- Early preview, not a full replacement for Codex or Claude Code. No autonomous general shell agent, fully automatic repository editing, complete cloud history sync, or cross-provider native transcript writing.
- The browser is a local interface, not a public SaaS. Use it on the machine holding the code and history. No remote deployment by default.
- Durable chat, source snapshots, notes and plans are local and unencrypted by this application. Read [SECURITY.md](SECURITY.md) before importing private history.
- Actual quota and monetary savings have not been established. The premium allowance counts invocations, not money or internal Codex turns.
- No Google login, Antigravity, OpenCode dependency, scraped credentials, account sharing or paid fallback in Free mode. Independent providers do not share authorization or quotas; no automatic registration or universal key is available.

[Architecture](docs/architecture.md) · [History](docs/history.md) · [Providers](docs/providers.md) · [Security](SECURITY.md) · [Install with Codex (optional)](docs/install-with-codex.md) · [Changelog](CHANGELOG.md)

MIT-licensed independent project; not affiliated with OpenAI, Anthropic, NVIDIA, Groq, Google, RTK or OpenRouter.
