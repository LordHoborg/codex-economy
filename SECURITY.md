# Security and privacy

## Credentials and spending

- Provider credentials are read from named environment variables. Keys typed into the local Studio UI are kept in process memory until exit by default. Optional explicit persistence uses a supported OS credential vault through keyring; no plaintext fallback. Keys are not saved to configuration or intentionally logged. OpenRouter uses official headless PKCE with a single-use verifier/code; never paste credentials from other providers into that flow. Never enter account passwords, browser cookies or session tokens. No Google account or unofficial subscription proxy.
- Free mode excludes premium adapters. Smart/quality require explicit bounded premium invocations. The allowance is not a dollar cap. Set provider-side spending limits separately.
- OpenRouter catalog-only discovery never invokes inference. Discovery-only policy blocks legacy and Studio completion paths; fallback mode preserves direct-provider priority. Free inference checks explicit free IDs and zero listed prices. Direct free-tier APIs lack universal machine-verifiable price metadata; confirm truly free-only access and permitted models, including Workers Free rather than Workers Paid on Cloudflare. Account-level attestations expire after 30 days; account plan changes are not automatically verified. Stop using a provider if access terms change.
- Codex uses the official installed CLI and optional app-server read methods. No auth-file scraping. Verify the CLI account/provider configuration; unknown quota blocks the guarded premium bridge. Native interactive resume uses its own quota and approval controls.
- Only configure trusted official HTTPS endpoints or a truly local loopback model. Do not violate provider terms or use prototype-only resources for unauthorized commercial workloads.
- API failures and partial streams do not silently trigger paid fallback in Free mode.

## Local history and browser interface

- History import and automatic linked transcript refresh are read-only and limited to recognized visible user/assistant text. Studio rejects divergent local snapshots and does not write external-model replies into native history. Imported content may still contain secrets or confidential code.
- Remote providers are public-only by default. The temporary public-only permission in Settings & quota applies to the selected conversation, authorizing its selected history, notes, prompt and files for eligible public providers. It is not persisted across conversations/restarts. Trust a private provider only after reviewing its terms.
- The local SQLite database and saved plans contain plaintext source and conversations. Keep CODEX_ECONOMY_HOME outside Git repositories. Use disk encryption and OS-level permissions if needed; Studio does not encrypt these files. Back them up responsibly and remove unneeded plans separately.
- The desktop webview and portable browser server bind only to 127.0.0.1. The native window has no exposed JavaScript-to-Python bridge and uses private mode with debugging disabled. External provider sign-in opens the provider in the external browser. Remote mobile access is not enabled. The random fragment token, exact Host/Origin checks and token header protect ordinary local browser requests. Do not expose the port to the internet, embed it in another site or share the session URL. This is not a hardened multi-user server. It is not safe against malicious software already running as your OS user.
- The optional Windows installer downloads desktop dependencies from PyPI into a per-user isolated environment. No administrator privileges or account credentials are requested.
- No third-party assets or HTML injection from conversation content. Private keys or unrelated files must not be imported or selected. The secret-pattern check is incomplete.
- Model history statistics contain metadata, not prompts or completion text. Studio's local conversation store is intentionally different.

## Code execution and review

- Model output is untrusted. Plans only target explicitly selected small text files. Check paths, symlinks, likely secrets, syntax and stale hashes before applying.
- Work in a trusted directory and Git branch. Path checks are not a complete race-proof sandbox; concurrent adversarial file changes are unsupported.
- Optional Python acceptance tests run only on selected snapshots and unchanged trusted tests in a restricted container with no network, reduced privileges, read-only host mount and resource limits. A malicious program may exploit runtime vulnerabilities or fool tests; passing is not proof of security.
- No arbitrary model-controlled shell commands, automatic dependency installation or deployment.
- Native CLI resume is an explicit interactive operation. Studio does not inject arbitrary turns into the original provider database.

Report vulnerabilities privately through GitHub if enabled. Never publish live secrets or confidential source in issues.

## Connection profiles and persistent UI state

Named API connection profiles store labels, opaque IDs and non-secret settings separately from credentials. Remembered keys use supported OS vault entries; otherwise they live only in process memory. Selecting a different profile does not inherit free-only verification or private-data approval, and same-provider quota cooldowns remain shared. No automatic account rotation or credential harvesting. Only the selected profile participates in inference for that provider. UI preferences are allowlisted and stored independently of the webview; premium call grants and public-data consent are not persisted. Usage.sqlite3 contains request metadata, counts and allowlisted numerical rate-limit observations, not prompts, completions or raw headers. The local counts are not a provider billing statement.

## Native runtime and integration inventory (0.11)

Passive discovery reads allowlisted local config metadata, memory file names, SSH aliases and recognizable SSH destinations in the selected original log. It never reads auth.json, private key contents, credential vault data, raw SSH tool output or exports native secrets to model providers. Explicit memory previews may contain private content; review before sharing. CLI identity checks and native RPCs require explicit UI action. Native turns use the installed official CLI and existing ChatGPT login, require a valid quota guard and premium allowance, verify the read-only shell policy, and deny approval requests. Native configured MCP tools can retain external permissions; the shell sandbox is not a guarantee of remote read-only behavior. No unrestricted model-directed shell, automatic remote deployment or credential copying. The independent tool gateway validates exact tool names and arguments, requires per-operation confirmation, bounds subprocess output, and keeps results local until reviewed. SSH uses strict known-host verification and existing config/agent; no password recovery or host-key bypass. Existing SSH proxy settings may execute local commands on explicit connection. No access to hosted-only connections is presumed.
