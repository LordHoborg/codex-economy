# Codex Economy

**Free-first coding, intelligent model switching, and optional premium escalation.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Codex Economy is an independent, local-first coding toolkit. Its **Economy Studio** terminal interface can run without Codex, OpenCode, a Google account, or an additional subscription. Configure the official providers you already have access to, then let the router select eligible models, recover from rate limits and validate proposed code changes.

**Version 0.2.0 preview.** The router is implemented, not an unlimited inference service. Free access can end. No unofficial login bridge, shared keys, quota bypass or hidden paid fallback is included.

## Install

Python 3.11+ and Git are required. No runtime Python packages, database, daemon or GPU are required for cloud APIs.

With [pipx](https://pipx.pypa.io/stable/installation/):

```sh
pipx install git+https://github.com/LordHoborg/codex-economy.git@v0.2-smart-router
economy-studio --help
```

Without pipx:

```sh
git clone --branch v0.2-smart-router https://github.com/LordHoborg/codex-economy.git
cd codex-economy
python -m unittest discover -s tests -v
python studio.py --help
```

Use python3 or py -3 where appropriate. Substitute python /absolute/path/to/studio.py for economy-studio in the examples. The branch is a development preview; review the pull request before production use.

## Start in two steps

1. Set at least one official API key in your local environment, or configure a trusted local inference server. Never paste API keys into the chat or repository. If OPENROUTER_API_KEY is already set, no further configuration is needed for its free catalog.
2. Open the independent terminal chat:

```sh
economy-studio chat --public
```

Only send public or synthetic material with --public. Omit it for private data: only explicitly trusted providers or a configured local server will be eligible. No free key? Use a real local model or obtain an independent official key for one provider. No charge or $10 credit purchase is required by this project. Provider-specific signup requirements still apply.

## Choose a mode

| Mode | Decision policy |
|---|---|
| free (default) | Free catalog, verified free-only direct accounts, or local inference. Never invokes a premium adapter. |
| smart | Try free first. Escalate after one hard-task failure or two ordinary failures when premium invocations have been authorized. |
| quality | Prefer an eligible premium model when authorized, then fall back to eligible free/local models. |

```sh
economy-studio chat --public --mode smart --premium-calls 2
```

The premium call allowance covers the entire command or interactive session, including failures and timeouts. Default: zero. It is not a dollar cap. Set hard spending limits at the provider before authorizing paid requests. Codex calls can include multiple internal model turns; the allowance counts CLI invocations, not internal requests. See [routing and safety](docs/architecture.md).

## Connect more providers (optional, one-time)

| Provider | API key environment variable | Eligibility |
|---|---|---|
| OpenRouter | OPENROUTER_API_KEY | Discovers explicit :free models with zero advertised prices; requests zero prompt/completion pricing. |
| Groq | GROQ_API_KEY | Official direct API; confirmed free-only account, approved models or opt-in catalog discovery, expiring attestation. |
| NVIDIA hosted NIM | NVIDIA_API_KEY | Official direct API; confirmed free-only access, approved models, expiring attestation; prototype terms may restrict commercial usage. |
| Local Ollama-compatible server | None | Explicit local model allowlist; trusted loopback service, cloud routing must be disabled. |
| Codex | Existing official CLI authentication | Optional subscription bridge; manual fresh quota reading and premium authorization. |
| Anthropic Claude API | ANTHROPIC_API_KEY | Explicit paid model allowlist, premium authorization. |
| Other OpenAI-compatible APIs | User-defined | Explicit HTTPS endpoint, key variable, paid model allowlist and premium authorization. |

Direct APIs are independent of OpenRouter. Model discovery does not create accounts or assert that an arbitrary API is free. On direct APIs without machine-verifiable price metadata, free mode requires user-confirmed free-only access; recheck current terms and account status. New zero-price OpenRouter models are discovered automatically. On a confirmed free-only Groq account, optional account-level discovery also enables newly available chat models; it does not prove individual model pricing. NVIDIA and other unknown-price endpoints require explicit model approval.

Examples, provider links and instructions: [provider setup](docs/providers.md).

## How routing works

```text
User task -> local policy and difficulty hint
          -> discover eligible catalogs concurrently
          -> rank models using validation, reliability and latency
          -> free/local candidate -> local validation -> result
          -> on failure: cooldown, alternate candidate
          -> optional authorized premium escalation
          -> bounded failure: defer, no hidden spending
```

```sh
economy-studio providers
economy-studio radar --public
economy-studio health
economy-studio probe --limit 3
```

Catalogs refresh on demand, with a 60-second in-session cache. Model history contains metadata only. Rate limits cool down the entire provider conservatively. Pricing changes and removed models are handled at catalog refresh; OpenRouter requests also include a zero-price filter. No repeated rapid retries to evade quotas.

The score is based on observed performance and explicit quality priors, not fabricated coding benchmarks. The optional probe spends up to three free/local calls by default on a synthetic Python semantics check, not a standardized benchmark. Free-form chat has no automatic correctness test. Code tasks can have syntax checks and an optional independent acceptance test gate.

## Work on code without Codex

From the target project directory, explicitly select up to five small UTF-8 files:

```sh
economy-studio edit "Fix the calculation in this module" --file calculator.py --public
```

For a new file, explicitly use both --file and --new. The engine submits only approved file contents, validates structured edits and Python/JSON syntax, retries another eligible model if validation fails, and displays a unified diff. It saves a plan locally, but does not touch the project until approved.

After reviewing the diff, use the actual plan path printed by the tool:

```sh
economy-studio apply /path/to/plan.json --root . --yes
```

Stale file hashes, invalid targets, symlinks, likely secrets and unsupported file types are rejected. Work on a Git branch, review the diff and run trusted tests before committing. Do not select private files with --public.

### Test-driven model switching (optional)

For small self-contained Python tasks, install Docker separately and obtain a trusted local Python image (for example python:3.12-slim). Then:

```sh
economy-studio edit "Fix the calculation" --file calculator.py --test-file test_calculator.py --public --mode smart --premium-calls 1
```

The gate executes selected source and unchanged, trusted test files in a temporary container without network, credentials or a writable host mount. If a candidate fails, the router tries another eligible model within the attempt budget. Tests are never modified by the model. A passing test is not a security guarantee. Docker isolation and image trust have limits; use an appropriately isolated machine for untrusted code.

The engine is deliberately constrained. It does not recursively scan a repository, execute model-generated shell commands, install dependencies, autonomously edit an entire project or run production deployment commands. Larger projects need explicit context and human review.

## Continue using Codex (optional)

```sh
codex-economy install
codex-economy doctor
```

If Rust Token Killer (RTK) is installed from its official repository, enable supported Codex integration with codex-economy install --rtk after reviewing changes. This adds the upstream hook. Normal Codex chats use the local policy and RTK compression, not the independent Studio router.

To authorize Codex as a premium candidate:

```sh
economy-studio setup codex --model default --allow-private
codex-economy quota --weekly 80 --five-hour 95 --days 5
economy-studio chat --mode smart --premium-calls 1
```

Example quota values are illustrative; enter actual percentages remaining and refresh the observation before using Codex. Its bridge uses the official read-only CLI with an empty temporary working directory and selected prompt content. It does not read authentication files or intercept the desktop app. Confirm that your CLI is using the intended subscription rather than a paid provider.

See [legacy CLI and Codex integration](docs/codex-integration.md) and [installation with Codex](docs/install-with-codex.md).

## Tests and measurement

```sh
python -m unittest discover -s tests -v
```

Offline tests mock providers. An optional Linux CI job exercises the Docker gate. Live API behavior, actual model quality and subscription savings require real-account testing. Do not confuse RTK tool-output compression with total subscription quota savings. See [measurement](docs/measurement.md).

## Privacy and limitations

- Free-first is not infinite capacity; if all authorized models are unavailable, the task fails cleanly.
- No Google login, Antigravity, OpenCode dependency, scraped session cookies or account credentials.
- No hidden paid fallback; direct provider free eligibility depends on the account and confirmed terms. Premium call limits are not dollar limits.
- Only explicitly approved files are read; secret detection is not comprehensive DLP.
- Local inference requires a truly local backend. A loopback proxy can still forward requests to the cloud; configure and verify the backend yourself.
- Local plans contain original and proposed source text. Keep CODEX_ECONOMY_HOME outside your Git repository and delete plans when finished. Do not publish them.
- No streaming UI, full autonomous terminal agent, live Codex quota integration, automatic pricing verification for arbitrary providers, or desktop interception in this preview.

More: [Architecture](docs/architecture.md) · [Providers](docs/providers.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md).

MIT-licensed. Independent project, not affiliated with OpenAI, Anthropic, NVIDIA, Groq, Google, RTK or OpenRouter.
