# Architecture and roadmap

Current version: 0.1.0, early preview.

    User -> CLI task router -> public/simple -> OpenRouter free text advice
                           -> private/complex -> quota guard -> official Codex CLI (read-only)
                           -> insufficient quota -> defer
    Normal Codex session -> global AGENTS.md policy -> targeted reads and RTK hook (optional)

The router is deterministic, not an LLM classifier. The user supplies complexity and explicitly marks public/synthetic text. No external model gets workspace tools or executes code. Free advice remains available when the subscription quota is exhausted, subject to provider limits. Private/complex tasks never silently fall back to a third party.

## Implemented
- Install/uninstall a marked global AGENTS.md block while preserving existing instructions and backing up the original.
- Optional upstream RTK integration when RTK is already installed.
- Manual five-hour/weekly quota observations, freshness checks, weekly reserve, daily target and a guarded CLI launcher.
- Independent OpenRouter text API adapter, free model discovery, explicit consent and fail-closed routing.
- Doctor command, handoff template, offline unit tests and cross-platform CI.

## Not implemented yet
- Live quota synchronization, in-session enforcement, accurate token billing telemetry, desktop request interception.
- Full autonomous free coding agent, automatic patch application, MCP server, shared multi-agent sessions or graphical Studio.
- Automatic free-tier key provisioning; this is intentionally a user action.
- Native NVIDIA API and other adapters; add only after validating their official access terms and spending controls.
- Measured quota savings on actual projects.

Potential future work: official Codex App Server quota integration when supported; isolated free code-editing workspace with explicit consent and test gates; metadata-only usage history; additional official API adapters; optional unified frontend. Prioritize improvements that save more quota than they cost to maintain. Do not bypass provider limits or access controls.
