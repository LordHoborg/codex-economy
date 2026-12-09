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

## Chat queue

Waiting chat payloads are held only in the running local process. They are not written to conversation history until dispatched; images are not retained after an attempt. A failed request pauses its queue. No automatic replay after server restart or a failed model response. Provider configuration changes are restricted while queued work is pending. The existing per-request trust and quota checks still apply.

## Project checkpoints

Resumable workflows retain task, staged source, approved path list and source/test fingerprints in the Studio-owned state directory. These files are local plaintext like the existing saved plans. Resume explicitly after reviewing the recorded task and scope; changed source or tests require a new workflow. Opt-in free-only quota-cooldown auto-resume is bounded to the running process, checked against the selected provider policy and capped at three attempts. No automatic retry of an interrupted premium request, no remote tool execution or automatic deployment, and no raw acceptance-test log upload. At most two repair rounds; apply still requires explicit review.

## Agent action reliability (0.22)

Interrupted model decisions may be retried once via strict streaming in 0.22.4; incomplete JSON is never executed, no tool operation is replayed, and authorization or quota failures are not bypassed.

In 0.22.3 a premature write may become a read of the same validated project-relative path; the proposed replacement is discarded, and a later write still requires an observed hash. Relative terminal working directories are resolved to the approved root before one-use approval; absolute paths outside the project still require Full access and exact command approval. Compact prompts never grant new permissions.

Native tools are local proposals only. The same strict action validator and permission gates apply to native and text actions. A single fenced JSON object is accepted; no substring extraction or duplicate keys. Repair prompts carry fixed local validation errors, not raw rejected output. Native compatibility fallback is bounded and does not retry quota or authorization failures. Receipts store rejection metadata, not rejected source text.

## Agent partial file editing (0.23.1)

Range reads and exact patches stay within existing approved paths and permission checks. Existing UTF-8 files up to 1 MB can be read in bounded excerpts; each patch requires the observed whole-file hash, one unique exact anchor and syntax/readback validation. No arbitrary shell evaluation or new permission. A stale hash, ambiguous anchor, blocked path or uncertain write must not be bypassed.

## Independent self-repair (0.23.0)

The stable manager and launcher, installer and bundled tests are not model-editable. Repair proposals require explicit source/objective sharing consent and existing private-trusted free/local routing; no history, keys or raw local logs are automatically included. Proposed source is staged in a separate candidate directory. Docker tests use a preinstalled trusted image, network disabled, read-only source, no credential/home mounts and constrained resources; no host execution before explicit activation. Hashes bind tests to the candidate, not to an independent proof of correctness. A model-generated application may still execute arbitrary code under the user's OS permissions after activation; review its diff and trust only changes you understand. The original installation stays intact; rollback only switches the next launcher selection, not external side effects or user data.

## NVIDIA auto discovery (0.22.9)

Automatic discovery requires current free-only account attestation and live authenticated catalog membership. Public model pages are read anonymously, from a fixed HTTPS host without redirects, with bounded response size and caching. No credentials or conversation data are sent to those pages. Unknown entries require positive free endpoint and hosted chat evidence; missing evidence fails closed. Public metadata or a dated snapshot cannot independently guarantee account-level charges or entitlement.

## Agent budget (0.22.7)

Progress may extend the current authorized run up to 64 model decisions; no additional permissions are conferred. Exact denied commands are not re-approved automatically. Repeated operations are bounded and uncertain execution outcomes still stop the run. The decision budget is not a token/cost guarantee; free-only routing remains enforced.

## Full access automation (0.22.6)

Explicit Full access grants can authorize a conservative fixed set of routine commands without another prompt. Old grants require explicit upgrade. This is not a security sandbox: trusted project build/test code and installed executables can have side effects under the OS account. Unknown commands, shell programs, arbitrary interpreter code, destructive/privileged and network commands require exact manual approval. Use dedicated least-privilege accounts and trusted project code. Read only and workspace permissions remain unchanged.

## Full access (0.21)

Full access is a separate explicit permission ceiling. New terminal commands outside the project require exact one-use approval showing destination and working directory. Commands run under the selected account's OS permissions, not in a sandbox, and are not privilege elevation or GUI automation. Project-only typed file tools retain their path restrictions. SSH hints are inert and never replay old commands or credentials. Verify the destination and host key. No project disables execution without revoking the saved grant.

## Persistent execution scope (0.20)

A local SQLite grant belongs to exactly one conversation and binds to its current linked workspace root. An explicit verified save is required; imported history and edited branches do not confer permission. Queue jobs are bound to the grant revision, selected access and provider policy. Read-only disables all writes and commands; Workspace uses only the approved ceiling, which Custom access edits. Changing the selector affects future submissions, not active or queued messages. Recurring exact command grants remain until revoked, and new commands require separate approval. Blocked/uncertain execution pauses queued work; blind retries are rejected. Linked execution is free/local and requires saved private trust.

## Real execution agent (0.19 engine)

Execution scope is explicitly approved per linked conversation in 0.20; the compatibility one-off endpoint still requires separate per-run approval. Free/local models require saved private-data trust; ordinary public-only permission cannot expose tool results. The model may select only typed list/read/write operations within the selected project or an index into exact user-approved argv arrays. New argv proposals require a separate nonce-bound user approval, expire after 120 seconds and execute once. A command invoking a script the model just edited executes that script with the selected OS identity; review the implications. File writes require an observed hash and are read back, with basic path/type/size/secret checks. These guards are not an OS sandbox and cannot eliminate races on a concurrently modified or malicious filesystem. The approved commands are NOT sandboxed and can access resources permitted by the existing identity; do not approve untrusted scripts, privileged commands or broad deployment actions. SSH uses existing trusted config, known-host checks and no agent forwarding; existing ProxyCommand/Match configuration may execute local commands. Results may contain secrets the detector misses. Local execution receipts record intent before operation and outcome after; uncertain transport stops without replay. Real writes are not automatically rolled back. Use a dedicated least-privilege account and a version-controlled project, and inspect production changes before authorizing them.

## Code execution and review

- Model output is untrusted. Plans only target explicitly selected small text files. Check paths, symlinks, likely secrets, syntax and stale hashes before applying.
- Work in a trusted directory and Git branch. Path checks are not a complete race-proof sandbox; concurrent adversarial file changes are unsupported.
- Optional Python acceptance tests run only on selected snapshots and unchanged trusted tests in a restricted container with no network, reduced privileges, read-only host mount and resource limits. A malicious program may exploit runtime vulnerabilities or fool tests; passing is not proof of security.
- No arbitrary model-controlled shell commands, automatic dependency installation or deployment. Multi-step project planning (0.17) is explicitly approved, bounded to selected files and staged in memory. All worker inference is free/local under the existing data permissions. Optional Codex supervision requires two separately authorized calls, a verified ChatGPT CLI login and a fresh quota check; it uses the existing read-only CLI adapter with approval requests denied and explicit OpenAI provider selection. Configured MCP integrations can retain external permissions; the shell sandbox alone does not constrain those remote capabilities. Model plans and reviews are untrusted. No project file is written until the final reviewed apply action. Stop is cooperative between stages.
- Native CLI resume is an explicit interactive operation. Studio does not inject arbitrary turns into the original provider database. In 0.16, a separately reviewed action can submit only the next bounded batch of Studio messages as a labelled reference via the official thread/inject_items RPC, after verifying the original idle thread, account, provider and read-only shell policy. It requests no model turn. A pending receipt blocks retry if the outcome is uncertain; a secret-pattern match blocks submission. The detector is incomplete, so inspect the exact preview before approval. Close other active native clients first. Native desktop display is not guaranteed.

Report vulnerabilities privately through GitHub if enabled. Never publish live secrets or confidential source in issues.

## Connection profiles and persistent UI state

Named API connection profiles store labels, opaque IDs and non-secret settings separately from credentials. Remembered keys use supported OS vault entries; otherwise they live only in process memory. Selecting a different profile does not inherit free-only verification or private-data approval, and same-provider quota cooldowns remain shared. No automatic account rotation or credential harvesting. Only the selected profile participates in inference for that provider. UI preferences are allowlisted and stored independently of the webview; premium call grants and public-data consent are not persisted. Usage.sqlite3 contains request metadata, counts and allowlisted numerical rate-limit observations, not prompts, completions or raw headers. The local counts are not a provider billing statement.

## Native runtime and integration inventory (0.11)

Passive discovery reads allowlisted local config metadata, memory file names, SSH aliases and recognizable SSH destinations in the selected original log. It never reads auth.json, private key contents, credential vault data, raw SSH tool output or exports native secrets to model providers. Explicit memory previews may contain private content; review before sharing. CLI identity checks and native RPCs require explicit UI action. Native turns use the installed official CLI and existing ChatGPT login, require a valid quota guard and premium allowance, verify the read-only shell policy, and deny approval requests. Native configured MCP tools can retain external permissions; the shell sandbox is not a guarantee of remote read-only behavior. No unrestricted model-directed shell, automatic remote deployment or credential copying. The independent tool gateway validates exact tool names and arguments, requires per-operation confirmation, bounds subprocess output, and keeps results local until reviewed. SSH uses strict known-host verification and existing config/agent; no password recovery or host-key bypass. Existing SSH proxy settings may execute local commands on explicit connection. No access to hosted-only connections is presumed.
