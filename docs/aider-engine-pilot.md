# Aider engine pilot (experimental, local CLI)

This is a parallel engine experiment, not a replacement of the desktop agent.
Studio still owns free/local routing, connection-specific private-source
consent and provider usage accounting. Aider owns the edit format and editing
of a temporary copy of explicitly selected existing files.

## Why this experiment

The native agent consumed 53 model-request attempts without a verified write
on a narrowly scoped real task. More discovery operations were not the desired
outcome. Aider's mature text-edit workflow can ask for code edits directly,
without requiring a model decision for every source read.

Aider is an external, separately installed tool. Its CLI scripting interface
and OpenAI-compatible API support are documented at:
- https://aider.chat/docs/scripting.html
- https://aider.chat/docs/llms/openai-compat.html
- https://aider.chat/docs/config/options.html

## Install and invoke

Use a dedicated Python 3.11 or 3.12 environment. Install the tested target
version separately; the normal Studio installation does not download Aider.

    python -m pip install aider-chat==0.84.0

Run from the Studio source directory (or use the installed
economy-aider-pilot entry point). Example on Windows PowerShell:

    python aider_pilot.py --root "G:\GitHub\ghasemi" --file studio/ai.py --task "Identify and fix one necessary incomplete content strategist behavior in this file. Keep the edit minimal." --approve-source

The command uses existing Studio provider settings; it does not ask for API
keys and does not send source to connections that have not been approved for
private projects. The source approval flag explicitly authorizes this selected
file set. If Studio is already running, close it before the pilot to avoid
concurrent writes to its local provider-health/usage state.

Aider is launched as a trusted local executable. It receives a temporary
loopback credential, not real provider credentials. Only the selected UTF-8
files (up to six, 32 KB each, 48 KB combined) are copied into a temporary
workspace. Repo-wide discovery, automatic commits, shell suggestions, automatic
tests, URL detection and analytics are disabled. The bridge is NOT an OS
sandbox; do not use an untrusted Aider installation or treat its process as
security-isolated from your operating system.

The gateway accepts text completions only, at most four editor requests with
up to three Studio routing attempts per request. A failed routing decision
stops further upstream requests. This does not bypass provider quotas or
promise zero charges beyond Studio's existing free-account policies. It
preserves message order and role labels in the existing Router text interface,
rather than sending native role-separated messages. That translation is a
compatibility limitation to evaluate.

## Review and apply

A successful process exit is not success by itself. A valid proposal requires
an actual changed selected file, at least one successful editor response,
freshness of original files and syntax checks for Python/JSON. A report lists
the number of editor requests, actual selected model IDs, changed files, and
whether tests ran. Other file formats are checked for bounded UTF-8 content,
not semantic correctness.

A proposal produces a local patch in the Studio state directory under
aider-proposals. Original files are not changed by the bridge. Review the
patch yourself, then from the project directory:

    git apply --check "PATH_FROM_REPORT.patch"
    git apply "PATH_FROM_REPORT.patch"

Run the project's own relevant tests and review the diff before committing.
Do not apply a stale or unexpected patch. The pilot neither runs project code
nor deploys anything. A proposal is not evidence that the task is complete.

## Acceptance gates

1. Offline regression tests for authorization, scope, request limits, stale
   source detection, and actual patch creation.
2. Real Aider CLI integration with a deterministic synthetic completion,
   independently applying the patch and testing its behavior. This is an
   integration test, not a test of a live provider's coding ability.
3. Opt-in live evaluation with an approved free/local provider, measuring
   verified changes, request counts, elapsed time and task-specific tests.
4. Only after the live gate passes: connect the engine to Studio's desktop
   workflow with explicit engine selection, diff review and test approval.

The pilot deliberately does not install dependencies, auto-apply code, support
SSH projects or silently replace the existing engine. The prior native
runtime changes are independent of this branch.
