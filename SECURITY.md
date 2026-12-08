# Security and privacy

## Credentials and spending

- Provider credentials are read from named environment variables, not stored in configuration or displayed. No Google account, browser cookies, unofficial subscription proxies or credential extraction.
- Free mode excludes premium adapters. Smart/quality mode requires explicit premium invocations, reserved before the call. A call budget is not a dollar cap. Set provider spending limits separately.
- OpenRouter free discovery requires explicit :free model IDs and zero listed prices; requests include a price ceiling. Direct free-tier APIs lack a universal billing-proof catalog. Confirm free-only access, allowed model IDs and an expiration date. Stop using them if conditions change.
- The Codex bridge uses the official CLI and removes common secret environment variables. Existing local Codex configuration and authentication still apply; verify billing mode. The quota guard uses manual observations.
- Do not use provider access in violation of terms, including prototype-only models in unauthorized commercial workloads.
- API adapters use fixed official endpoints or a user-specified HTTPS endpoint. Redirects and environment HTTP proxies are disabled in Studio's HTTP client. Only configure endpoints you trust. Legacy economy.py commands have their own narrower behavior.

## Data

- Remote providers are public-only by default. --public authorizes all selected input for external processing; --allow-private explicitly trusts a specific provider. Local inference needs a genuinely local service, not a forwarding proxy.
- Never send passwords, account data, private keys or proprietary material to providers not authorized for that data. Secret-pattern detection is incomplete.
- Local plans contain original and proposed text; keep the state directory outside repositories, restrict local access and delete unneeded plans.
- Health statistics store model IDs, outcomes, latency and cooldown, not prompts or completion content.

## Code execution and review

- Model-generated content is untrusted. Edit plans may only target explicitly selected small text files. Paths, symlinks, likely secrets, syntax and stale hashes are checked.
- Review all changes before applying. Work in a Git branch. Do not run in a directory controlled by an adversarial concurrent process; path checks are not a complete race-proof sandbox.
- Optional Python acceptance tests run only on selected snapshots and unchanged trusted tests in a restricted container: no network, read-only host mount, reduced privileges and resource limits. A malicious program may still exploit runtime vulnerabilities or fool tests; passing is not proof of correctness or security. Use an isolated machine for untrusted workloads. Never mount the Docker socket or secrets into the test container.
- No arbitrary model-controlled shell commands or automatic dependency installation. Do not deploy generated code without review.

Report vulnerabilities privately through GitHub if enabled. Never publish live secrets or confidential source in issues.
