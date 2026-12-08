# Codex Economy — legacy CLI and Codex integration

**Make your Codex quota last longer — without another subscription, a credential proxy, or a new IDE.**

[![Tests](https://github.com/LordHoborg/codex-economy/actions/workflows/test.yml/badge.svg)](https://github.com/LordHoborg/codex-economy/actions/workflows/test.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](../LICENSE)

Codex Economy is an independent, local-first toolkit for reducing wasted context and keeping a weekly quota reserve. It works alongside the official Codex CLI, with optional RTK integration and a separate free-model advice path. It is an early preview, not an OpenAI product or a promise of unlimited Codex.

## Quick start

Requirements: Python 3.11 or newer, Git, and an existing official Codex installation for Codex-specific features. No runtime Python dependencies. RTK and an OpenRouter API key are optional.

### Option A — install as a command

If you already have [pipx](https://pipx.pypa.io/stable/installation/):

```sh
pipx install git+https://github.com/LordHoborg/codex-economy.git
codex-economy install
codex-economy doctor
```

Review the repository before installing. The package is installed from GitHub, not published to PyPI.

### Option B — no package installation

```sh
git clone https://github.com/LordHoborg/codex-economy.git
cd codex-economy
python -m unittest discover -s tests -v
python economy.py install
python economy.py doctor
```

Use `python3` on systems where `python` is unavailable; on Windows, `py -3` may be appropriate. If using this option, substitute `python /absolute/path/to/economy.py` for `codex-economy` in the examples below.

The install command adds a small managed block to `$CODEX_HOME/AGENTS.md` (default `~/.codex/AGENTS.md`). Existing content is preserved and backed up. Restart Codex or open a fresh session to load the instructions. Existing project-level instructions and settings remain in place. The command does not create an account, enable an API provider, change model defaults or install background services.

### Optional: enable RTK

Install the correct [Rust Token Killer](https://github.com/rtk-ai/rtk) binary using its upstream instructions for your OS. Then run:

```sh
rtk --version
codex-economy install --rtk
rtk gain
```

This invokes the official `rtk init --global --codex` integration. Inspect changes and approve any hook prompts in Codex. Validate with a representative noisy command; inspect raw output when compression omits important detail. The hook requires a compatible installed RTK/Codex version. No remote installation scripts are executed by Codex Economy.

## Everyday use

| Command | What it does |
| --- | --- |
| `codex-economy doctor` | Checks local dependencies, managed policy and quota observation |
| `codex-economy quota --weekly 80 --five-hour 95 --days 5` | Records manually observed **remaining** percentages and days to weekly reset |
| `codex-economy status` | Displays reserve, freshness and advisory daily target |
| `codex-economy route --complexity simple --sensitivity public` | Recommends a route without using an AI model |
| `codex-economy codex` | Opens the existing CLI only if the manual quota guard permits |
| `codex-economy models` | Lists currently advertised zero-price `:free` OpenRouter models |
| `codex-economy ask --public` | Reads approved public text from stdin, returns free-model advice |
| `codex-economy task --public --complexity simple` | Routes approved simple public input to the free helper before invoking Codex |
| `codex-economy uninstall` | Removes only this project's managed AGENTS.md block |

### 1. Guard your subscription

Read the remaining quota from the official [Codex usage page](https://chatgpt.com/codex/settings/usage) or your installed client's usage display. Example values below are illustrative:

```sh
codex-economy quota --weekly 80 --five-hour 95 --days 5
codex-economy status
codex-economy codex
```

The default weekly reserve is 20%. Readings expire after 30 minutes. Update before a guarded task and recheck afterward. A missing, stale or exhausted reading blocks a new guarded Codex launch. The daily target is a planning recommendation, not a hard cap. The normal Codex app and direct `codex` command are not intercepted. Existing Codex billing/provider settings remain the user's responsibility.

### 2. Use free models independently

Create a separate official [OpenRouter API key](https://openrouter.ai/keys) if you want this feature. Use a zero-credit account/key and zero spending limit where available; do not enable paid billing for this workflow. Set `OPENROUTER_API_KEY` locally using your shell or secret manager. Do not paste it into a chat, a Git repository, an agent prompt or a command that will be logged. The toolkit does not store or print the key. An API account is needed for this optional service; Google login is not required.

```sh
codex-economy models
echo 'Write three unit test cases for a public function that adds two integers.' | codex-economy ask --public
echo 'Explain binary search in Python.' | codex-economy task --public --complexity simple
```

PowerShell supports the same pipeline with a quoted string instead of `echo`. You may choose an exact free model from the current catalog using `--model provider/model:free`. If an NVIDIA Nemotron variant is listed as free, you can select it this way. The default `openrouter/free` uses the provider's documented free router. The adapter checks advertised pricing for explicit models and requests zero prompt/completion pricing. It never falls back to a paid model or automatically calls Codex after a free request fails. Availability, privacy conditions and quotas are controlled by the provider and can change. If a data-collection restriction prevents routing, the request fails rather than weakening it.

Only explicitly approved public or synthetic text may be sent. Do not pipe private source files, proprietary strategies, logs, `.env` files, API keys, or personal data. A pattern detector cannot identify all sensitive data. The free adapter does not read or edit files, run tools, or apply patches. Its answer is untrusted advice.

### 3. Route a private read-only task

```sh
echo 'Inspect this repository and identify the cause of the failing test.' | codex-economy task --complexity complex
```

This uses the quota guard and the official `codex exec --sandbox read-only -` interface. It does not send the text to OpenRouter. Use an existing supported Codex installation; check `codex exec --help` if the version differs. For edits, use the normal Codex session with its existing approval and sandbox settings. Never relax permissions just to save tokens.

### 4. Keep context small

Continue chatting normally in Codex after installation. RTK (when enabled) filters supported shell outputs automatically; the global policy encourages focused reads, concise responses, fewer retries and targeted tests. Use [the handoff template](../HANDOFF.template.md) for a genuinely independent session. Do not restart every turn, because related context and caching can be useful.

Automatic routing *before* Codex is available through the separate `task` command, not the desktop chat box. Public/simple tasks go to free text advice; private/complex tasks use the guarded Codex path or are deferred. The complexity and sensitivity classification are supplied by the user. There is no hidden LLM classifier, account interception or paid fallback.

## What is and is not automatic

| Feature | Status |
| --- | --- |
| Global context-saving instructions | Implemented; model adherence varies |
| RTK output compression | Automatic after compatible upstream hook is enabled |
| Pre-request route selection | Implemented through explicit CLI task command |
| Independent free API advice | Implemented; key and explicit public consent required |
| Weekly reserve check | Implemented; manual quota data, guarded launches only |
| Live quota monitoring, desktop interception, automatic model switching inside Codex | Not implemented |
| Autonomous external code editing, GUI, MCP | Not implemented |
| Guaranteed percentage of quota saved | Not established |

## Test, measure and uninstall

Run `python -m unittest discover -s tests -v` from a checkout. Tests use mocked provider calls, temporary files and no account credentials. CI covers Linux, Windows and macOS with maintained Python versions. Actual API access and hook behavior depend on your installation and require separate smoke tests.

See [measurement](measurement.md) for comparing successful tasks per unit of official quota. `rtk gain` is not a measurement of subscription quota. Do not assume a particular savings percentage.

```sh
codex-economy uninstall
pipx uninstall codex-economy
```

If you enabled RTK through this project and want to remove its separate integration, inspect the upstream uninstall instructions (`rtk init --global --codex --uninstall`). Do not remove a pre-existing RTK installation you still use. The toolkit retains local quota observations in `~/.codex-economy` (or `CODEX_ECONOMY_HOME`) and original AGENTS.md backups; delete only those files you no longer need. If the managed block has been manually changed, inspect it before upgrading or removing it.

## Further reading

- [Install with Codex in one prompt](install-with-codex.md)
- [Architecture and roadmap](architecture.md)
- [Security and privacy](SECURITY.md)
- [Measurement guide](measurement.md)
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)
- Official references: [Codex](https://github.com/openai/codex), [RTK](https://github.com/rtk-ai/rtk), [OpenRouter free models](https://openrouter.ai/collections/free-models), [OpenRouter routing](https://openrouter.ai/docs/guides/routing/provider-selection).

MIT-licensed. Independent project, not affiliated with OpenAI, NVIDIA, Google, RTK or OpenRouter.
