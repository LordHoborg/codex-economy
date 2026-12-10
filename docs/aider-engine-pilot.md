# Coding tools lab (experimental, desktop and CLI)

This is a parallel engine experiment, not the default desktop agent. In Studio, open Integrations > Code editing lab.
Studio still owns free/local routing, connection-specific private-source
consent and provider usage accounting. Aider owns the edit format and editing
of a temporary copy of explicitly selected existing files.

## Focused edits in ordinary chat

With a linked local project and write access, ask normal chat to fix an existing
Python file by its project-relative name, optionally requesting tests.
For example: "Fix studio/ai.py and run tests/test_studio.py. Respect the
contract in rubric.py." The route sends the task, editable file and named
direct imports to Aider. When you omit references, it selects bounded local
imports. It checks syntax, Git replay, Ruff and known schema contracts before
showing the exact patch for approval.

If a single conventional existing test or an explicit test_*.py is identified
and authorized by the saved command policy, the approval displays the test
command. The candidate must pass the approved isolated test before Studio
applies it. For supported Git projects with pinned Python dependencies, Studio
tests a project snapshot offline in Docker and verifies the applied source
against that snapshot. The lightweight path also checks the actual project
with the approved command after applying the tested patch.

The test and exact-diff approval act as the verification gates on this route.
A task without a requested test still requires independent model review.
Verified completion requires observed passing tests. If a requested test
cannot be selected, Studio stops before calling Aider. Proposal and execution
receipts remain local.

This direct route is intentionally limited to one named existing local Python
file (up to 32 KB), direct approved dependencies and the existing 48 KB context
budget. Multi-file changes, new files, SSH and other task types still use the
prior workflow. The separate lab remains available for explicitly selected
multi-file proposals and restricted Docker acceptance.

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

On Windows, run `Install Studio.cmd` from the extracted preview. It automatically installs the pinned Aider, Ruff and ast-grep packages into a separate tool environment and prepares a missing official test image if the local Linux Docker engine is running. Python 3.11/3.12 and any needed system-level Git/Docker Desktop installation remain prerequisites. The following manual instructions are only a fallback or for portable setups.

On Windows PowerShell, create a separate tool environment under the Studio state
directory (honors CODEX_ECONOMY_HOME). These versions are pinned for the
integration tests, not claimed to be the newest versions.

    $state = if ($env:CODEX_ECONOMY_HOME) { $env:CODEX_ECONOMY_HOME } else { Join-Path $HOME ".codex-economy" }
    py -3.11 -m venv (Join-Path $state "tool-env")
    & (Join-Path $state "tool-env\Scripts\python.exe") -m pip install aider-chat==0.84.0 ruff==0.11.13 ast-grep-cli==0.51.3

If Python 3.11 is unavailable, use Python 3.12. Studio detects executables in
this environment before looking on PATH. The tool inventory also detects
OpenCode, Git, Docker and ripgrep, but detection is not engine integration.
The normal Windows installer now handles these pinned packages. The editor itself never installs dependencies.

Run from the Studio source directory (or use the installed
economy-aider-pilot entry point). Example on Windows PowerShell:

    python aider_pilot.py --root "G:\GitHub\ghasemi" --file studio/ai.py --task "Identify and fix one necessary incomplete content strategist behavior in this file. Keep the edit minimal." --approve-source

The command uses existing Studio provider settings; it does not ask for API
keys and does not send source to connections that have not been approved for
private projects. The source approval flag explicitly authorizes this selected
file set. The desktop lab instead asks for exact source confirmation and requires an existing linked local project with read access. If Studio is already running, close it before the pilot to avoid
concurrent writes to its local provider-health/usage state.

Aider is launched as a trusted local executable. It receives a temporary
loopback credential, not real provider credentials. Only the selected UTF-8
files (up to six, 32 KB each, 48 KB combined) are copied into a temporary
workspace. Repo-wide discovery, automatic commits, shell suggestions, automatic
tests, URL detection and analytics are disabled. The bridge is NOT an OS
sandbox; do not use an untrusted Aider installation or treat its process as
security-isolated from your operating system.

The gateway accepts complete text responses only. A no-change or invalid-edit
round may be retried on a fresh copy using a different eligible model; the
entire task is limited to three editing rounds, four editor requests, six
upstream routing attempts and a bounded editor runtime. Transport exhaustion
or editor execution failure stops the task. This does not bypass provider
quotas or promise zero charges beyond Studio's existing free-account policies.

The report lists each round's model IDs, edit-block counts and actual outcome.
The separate Private model and Aider diagnostics panel contains bounded local
excerpts of model responses and editor output. They may include project source
and should be reviewed before sharing; they are not sent back to models or
stored in routing statistics. CLI users can request them with --show-diagnostics.
Coding-specific ranking is informed by prior proposals and independent tests,
not merely successful HTTP responses; a mixed-model round is not credited to
an individual model. It
preserves message order and role labels in the existing Router text interface,
rather than sending native role-separated messages. That translation is a
compatibility limitation to evaluate.

## Project context and independent review

In the desktop lab, select the files to edit, then click **Find local Python
imports**. The scanner inspects the selected Python source locally and suggests
existing direct imports. It makes no model requests and does not discover
dynamic imports or a complete dependency graph. Review the suggested read-only
references before confirming the edit. The editable and read-only files share
the existing limit of six files / 48 KB total, 32 KB per file.
Aider receives references via its read-only option; changes to these references
or unexpected new visible files in the disposable snapshot are rejected.
References also participate in optional Docker tests, but tests remain separate
from the model's editing context. CLI users can supply repeatable --reference
paths.

Independent semantic review is enabled by default in the desktop lab
(--independent-review on the CLI). It reserves two of the six total upstream
route attempts. It reviews the actual normalized patch, task and approved
source with a distinct eligible routing identity, not the editor's claims.
It checks for possible schema mismatches, missing wiring, credential and quota
handling regressions, and other logical problems. A concern or unavailable
review produces review_required rather than an ordinary proposal. Review
findings are shown in the private diagnostics panel; a no-concerns result is
not proof of correctness. Existing behavioral tests remain the stronger gate.

Newline-only differences are not edits. The candidate preserves the original
LF/CRLF convention, including unchanged lines of mixed files, so real edits
do not appear as gratuitous full-file replacements.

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

When Git is installed, Studio independently replays the generated patch in a
second disposable directory and compares the resulting bytes. Optional Ruff
checks compare critical Python diagnostics with the original baseline. New
critical diagnostics require review; an unavailable checker is not a pass.
Structural search uses ast-grep on selected source via stdin, returns line
locations and does not send an inference request or change files.

Select trusted, disjoint test_*.py paths in the lab (or --acceptance-test on the
CLI) for an optional independent acceptance run using Studio's restricted
Docker PythonGate. The image python:3.12-slim must already be installed.
Tests are kept outside the editor's snapshot. Only the selected source and
tests are available in the container; this will not work for every dependency-
heavy project. Test failures are not hidden by a successful editor exit.

The live synthetic benchmark uses fixed source and independent tests, no real
project source. Use the lab's benchmark button or:

    python aider_pilot.py --benchmark --approve-source

The benchmark consumes a bounded amount of actual free/local inference and
requires Git and the existing Docker image. A single passing task is not a
general model ranking. Reports distinguish editor requests, actual route
attempts, elapsed time, verified patch replay and behavioral acceptance.
Review any patch before applying it, then run the project's own full tests.
The pilot never deploys or auto-applies code to the original project.

## Acceptance gates

1. Offline regression tests for authorization, scope, request limits, stale
   source detection, and actual patch creation.
2. Real Aider CLI integration with a deterministic synthetic completion,
   independently applying the patch and testing its behavior. This is an
   integration test, not a test of a live provider's coding ability.
3. Opt-in live evaluation with an approved free/local provider, measuring
   verified changes, request counts, elapsed time and task-specific tests.
4. Only after live evaluation: consider making the optional desktop lab the default coding workflow.

The editing engine deliberately does not install project dependencies, auto-apply code, support
SSH projects or silently replace the existing engine. The prior native
runtime changes are independent of this branch.
