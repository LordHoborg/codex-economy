# Security and privacy

- This project does not request Google credentials, browser cookies, session tokens or your OpenAI password. It does not read Codex authentication files.
- Keep provider API keys local. The optional OpenRouter adapter reads OPENROUTER_API_KEY from the environment, never saves it, and does not print it.
- Only public or synthetic text explicitly approved for external processing may be sent to OpenRouter. The tool does not read repository files by itself. A basic secret-pattern check is defense in depth, NOT data loss prevention.
- OpenRouter routes to third-party providers. A data_collection deny request is not a guarantee of zero retention or confidentiality. Read the current terms and provider policies.
- Model outputs are untrusted text; the free adapter has no tools and does not execute suggestions. Review diffs and tests yourself.
- The adapter only selects advertised free models or the documented free router and requests zero prompt/completion pricing. Use a separate zero-credit account/key with a zero spending limit where available. Provider rules can change; verify them before use. No paid fallback is implemented.
- The Codex wrapper uses the installed official CLI and removes common API-key environment variables from its child environment. It does not inspect or override existing provider/billing configuration. Confirm the CLI uses your intended subscription before launching.
- The quota guard uses manual observations; it cannot detect every quota change or stop an active session. It is not a security sandbox or a provider-enforced spending limit.
- RTK is a separate dependency. Review its upstream instructions and hook changes before enabling it.
- Report security issues through GitHub private vulnerability reporting if enabled. Do not include live credentials or sensitive project content in public issues.
