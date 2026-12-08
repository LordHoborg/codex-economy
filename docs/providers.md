# Provider setup

You only need one eligible provider to start. Every additional independent provider improves your fallback options. Never buy credits just to install this project. Provider free tiers, terms, region availability and quotas can change.

Set API keys in your shell using your operating system's environment-variable or secret-manager interface. The application stores only names of environment variables in its configuration. Keys may optionally be saved to a supported OS credential vault, never to the project or plaintext configuration. Do not paste a key into an AI conversation, command history or Git repository.

## OpenRouter (independent catalog and optional fallback)

For catalog-only discovery, click **Discover free model listings** or run `economy-studio catalog`. The public models endpoint is attempted without a key; if it rejects anonymous access, a configured OpenRouter key may be used for metadata. No completion is requested. To enable inference, get an official key at https://openrouter.ai/keys, set OPENROUTER_API_KEY, or click **Authorize OpenRouter in browser**. Open the official link, sign in and approve, then paste the single-use authorization code (not your password). This uses the documented headless PKCE exchange at https://openrouter.ai/docs/guides/overview/auth/oauth. The free model catalog is discovered automatically; models with unknown or nonzero listed prices are excluded. Explicit :free models and provider max_price are used, not a paid fallback. The provider data_collection restriction can reduce available endpoints. Your account's actual request limits still apply. The project never requires purchasing $10 of credit.

```sh
economy-studio setup openrouter --access discovery
# Or allow it as a fallback (default):
economy-studio setup openrouter --access fallback
economy-studio catalog
economy-studio chat --public
```

References: https://openrouter.ai/collections/free-models and https://openrouter.ai/docs/guides/routing/provider-selection.

## One-time provider setup

Open Providers and keys, select a provider and follow its official setup link. Connect the independent key; for Groq/Cloudflare, confirm your account cannot incur charges and opt into automatic discovery. For NVIDIA, fetch direct model IDs and select only models you have verified are eligible. No app can exchange a general Google sign-in for third-party API permissions without that provider's supported authorization flow. Do not scrape passwords, cookies or developer dashboards to create credentials. Existing keys in environment variables are detected. To remember keys on supported platforms, optionally install `keyring` using `python -m pip install 'keyring>=25,<26'` (use the same Python as launch.py), or install the package with its `vault` extra; then choose Remember in supported OS credential vault. OS credential vault failures do not fall back to plaintext. The Remove local key button removes the local value and supported vault entry; revoke the original key on the provider site if necessary. Environment keys defined outside Studio may reappear on restart.

## Groq (independent direct API)

Get a key from https://console.groq.com/keys and set GROQ_API_KEY. Confirm your organization is on the free-only plan, that it cannot incur paid usage, and which text models you are allowed to use. Check https://console.groq.com/docs/rate-limits and https://console.groq.com/docs/models.

```sh
economy-studio setup groq --model YOUR_ELIGIBLE_MODEL --model ANOTHER_ELIGIBLE_MODEL --confirm-free-account --verified-until YYYY-MM-DD
```

Replace placeholders with real eligible model IDs and a date from today through 30 days ahead. The catalog is refreshed automatically and removed models are skipped. By default, a new model requires explicit approval because the catalog alone cannot prove free account eligibility. If your account is genuinely free-only, cannot be charged and permits the available chat models, you can instead explicitly opt into automatic discovery:

```sh
economy-studio setup groq --auto-discover --confirm-free-account --verified-until YYYY-MM-DD
```

This discovers active candidate chat models with context metadata and filters known non-chat and hosted-agent families. It is an account-level attestation, not a machine-verified model price check. Do not enable it for a billed account. Reconfirm after changes to your plan or eligibility. Never use a paid account with this free-only setting.

## NVIDIA hosted NIM (independent direct API)

Get an official key via https://build.nvidia.com/ and set NVIDIA_API_KEY. Verify current prototype access, allowed use, model eligibility and billing conditions. Do not use prototype-only resources for commercial workloads unless the terms allow it.

```sh
economy-studio setup nvidia --model YOUR_ELIGIBLE_MODEL --confirm-free-account --verified-until YYYY-MM-DD
```

The same expiring account attestation and allowlist rules as Groq apply. Hosted API: https://integrate.api.nvidia.com/v1. See NVIDIA documentation at https://docs.nvidia.com/aiq-blueprint/2.2.0-rc1/customization/swapping-models.html. A catalog failure disables that provider temporarily rather than assuming a model is available.

## Cloudflare Workers AI (independent direct API)

Use https://dash.cloudflare.com/ and the official REST setup guide: https://developers.cloudflare.com/workers-ai/get-started/rest-api/. Create a scoped Workers AI token and find the 32-character account ID. Use only a verified Workers Free account that cannot incur charges; Workers Paid may bill overage. Free allocation is 10,000 Neurons per day as documented at https://developers.cloudflare.com/workers-ai/platform/pricing/ (limits may change). Some models require a paid plan and will reject free accounts; do not upgrade automatically.

Set CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID, or enter them locally in Studio. With an explicitly confirmed non-billable account, use:

```sh
economy-studio setup cloudflare --auto-discover --confirm-free-account --verified-until YYYY-MM-DD
```

Discovery reads the official model search API, bounded to the first 100 text-generation listings. It filters native @cf/ and @hf/ IDs and never routes external providers through the unified gateway. Use explicit model allowlists if preferred. The chat adapter uses the official Workers AI /ai/v1/chat/completions endpoint. Model discovery is metadata, not proof of account eligibility. HTTP 403/429 or other failures trigger conservative cooldown; no paid upgrade or quota bypass. Real-account testing remains necessary.

## Local inference (no API key)

Run a trusted local OpenAI-compatible Ollama service on 127.0.0.1:11434 and install a locally executed coding model yourself. Disable cloud routing and confirm that the selected model does not relay prompts elsewhere. See https://docs.ollama.com/. Hardware requirements depend on the chosen model; local inference is not zero electricity cost.

```sh
economy-studio setup local --model YOUR_INSTALLED_LOCAL_MODEL
economy-studio chat
```

Local models require an explicit allowlist; names commonly associated with cloud models are excluded as a second check, not as proof of locality.

## Codex subscription (optional premium)

Requires a supported official Codex CLI already authenticated through its official interface. No login or credential scraping by Economy Studio.

```sh
economy-studio setup codex --model default --allow-private
codex-economy quota --weekly 80 --five-hour 95 --days 5
economy-studio chat --mode smart --premium-calls 1
```

Enter actual remaining percentages. The quota reading expires after 30 minutes. Confirm your existing CLI uses your subscription rather than a billed API provider. The bridge runs the read-only CLI in an empty temporary directory with only the selected prompt; existing user-level CLI settings still apply. Reference: https://learn.chatgpt.com/docs/non-interactive-mode.

## Claude API (optional premium)

Set ANTHROPIC_API_KEY locally. Select a current model ID from your account and configure it:

```sh
economy-studio setup anthropic --model YOUR_CLAUDE_MODEL
economy-studio chat --public --mode smart --premium-calls 1
```

Uses the native Messages API, not a consumer subscription or an unofficial Claude account bridge. See https://platform.claude.com/docs/en/api/messages/create. Authorize private data with --allow-private only if you trust the provider and its policies.

## Other OpenAI-compatible API (optional premium)

Use a unique provider name, official HTTPS base URL ending at the API version prefix, environment-variable name, and supported model ID.

```sh
economy-studio setup my-provider --url https://YOUR_OFFICIAL_API/v1 --key-env MY_PROVIDER_API_KEY --model YOUR_MODEL_ID
economy-studio chat --public --mode smart --premium-calls 1
```

The endpoint must support Chat Completions. All custom remote APIs are premium by default. This is intentionally conservative: "free" cannot be asserted by setting an arbitrary configuration flag. For native APIs with other protocols, contribute a reviewed adapter. A call allowance is not a financial cap; enforce monetary limits at the provider.

## Trust and management

Use economy-studio providers to inspect configured accounts and economy-studio radar --public to list eligible models. Optional economy-studio probe --limit 3 runs up to three synthetic free/local checks and updates ranking metadata; it consumes real provider allowance. No prompts are sent during catalog discovery. Provider metadata lives in providers.json inside CODEX_ECONOMY_HOME (default ~/.codex-economy). To disable a configured provider, set its enabled field to false in that file. For OpenRouter you can also unset its API key. Configuration is local; never share it along with plans or keys.

Use --allow-private only for a provider you explicitly trust with private data. The default is public-only for every remote API. A user who selects --public confirms the task AND all selected files are safe to send to any eligible public provider.

If all authorized free sources are unavailable, the tool stops instead of bypassing limits or silently charging you. Try again after the provider's cooldown or configure another legitimate source.

## Named connections and quota reporting (0.7)

In Providers, select an official API provider and open **API connections → Add another key**. Enter a recognizable label and an independently authorized API key; optionally choose the supported OS vault. Use **Use selected** to activate a saved connection. Configure its model list, free-tier eligibility, account ID and private-data permission separately. Named credentials are stored in the OS vault under separate identifiers if explicitly requested; metadata and preferences contain no raw keys. Session-only credentials must be re-entered after restart. The default profile continues to support environment variables and the original vault entry. Existing keys are not overwritten by adding named connections.

Each provider has at most one explicitly selected active connection. The router automatically switches among eligible models and providers within its bounded attempt limit. It does not create accounts or automatically rotate same-provider keys when a quota is reached; keys often share per-account/organization limits and provider terms must be respected. Provider-wide cooldowns remain shared, even after switching profiles. Cloudflare account IDs must be explicit for named profiles. Separate keys do not confer permission to access private data or a free plan.

### Usage and remaining capacity

Studio records UTC-day inference attempts, successful API responses, errors and provider-reported input/output token counts in local usage.sqlite3. Catalog requests are excluded. The footer and expandable Usage & limits panel show observed counts per provider, selected credential profile and requested model. Calls using native resume outside Studio and unrelated apps are not metered. Partial or absent usage fields are not estimated. Groq `x-ratelimit-*` headers supply requests/day and tokens/minute snapshots; Anthropic rate-limit headers supply provider-defined request/token windows. Snapshot timestamps are displayed. These windows may be shared across models and keys; do not sum them. Codex percentages are read from the existing fresh quota snapshot. Click **OpenRouter ↻** to query GET https://openrouter.ai/api/v1/key for the active connection's free_model_daily_requests fields. Only the numeric limit/used/remaining values and timestamp are cached; this is a metadata read, not inference. The returned quota may be shared; never sum profiles. Click **Cloudflare ↻** to request account-wide daily Neuron analytics via the official GraphQL endpoint (aiInferenceAdaptiveGroups.sum.totalNeurons). The configured token must have Account Analytics: Read on that account; inference-only permissions may not suffice. The free daily allocation is 10,000 Neurons, reset at 00:00 UTC. The snapshot is analytics-based, may lag, and is not authoritative billing. Missing or empty results stay unknown. Click **Codex ↻** for the official CLI quota read, if installed. NVIDIA capacity and other unreported balances remain unknown. The account cards are visible even before the first inference. Cloudflare error 3036 is treated as daily exhaustion until next UTC midnight. See official docs: https://console.groq.com/docs/rate-limits ; https://platform.claude.com/docs/en/api/rate-limits ; https://developers.cloudflare.com/workers-ai/platform/errors/ .

## Credential persistence across updates (0.9)

Official provider keys are saved securely by default when the supported OS credential vault is available and the user leaves the visible checkbox checked. Provider status distinguishes a detected key from one verified to be in the OS vault. Use Save current key securely to persist an already available session key without retyping it. Existing default and named vault entries retain their service/IDs during installation. Re-entering an already remembered named key with the checkbox off does not silently delete it; explicit removal is required. Previously unsaved keys from an exited process cannot be recovered. The app never falls back to plaintext. Custom API providers continue to use explicitly configured environment variables.
