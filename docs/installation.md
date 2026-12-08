# Installation, upgrade and troubleshooting

Economy Studio 0.20 is an independent local source preview. Download only from the [main branch](https://github.com/LordHoborg/codex-economy/tree/main). No published release, signed installer, PyPI package, Codex subscription, or paid provider is required to open the interface. Inference requires a configured eligible model.

## Requirements

- Python 3.11 or newer (3.12 recommended); Git is optional for ZIP installation, useful for existing repositories.
- Windows desktop: Microsoft Edge WebView2 runtime, internet for initial Python dependencies, per-user installation without administrator privileges.
- macOS/Linux desktop: Python virtual environment, a supported pywebview system backend; Linux may need GTK/WebKit or Qt dependencies as described in the [upstream installation guide](https://pywebview.flowrl.com/guide/installation.html).
- Portable browser mode: standard Python only. Optional keyring requires a working OS credential vault.
- Native Codex/Claude functions require their separately installed and authorized official CLI on the machine with the relevant session and workspace. Docker is optional for the restricted acceptance-test gate.

## Windows

1. Download [main.zip](https://github.com/LordHoborg/codex-economy/archive/refs/heads/main.zip), extract the whole archive, and close running Studio windows.
2. In the extracted directory, run `Install Studio.cmd`. Review installation output. The installer uses a per-user isolated environment under `%LOCALAPPDATA%\EconomyStudio` and installs pywebview/keyring from PyPI. It creates Start menu and Desktop shortcuts.
3. Launch Economy Studio from the Start menu. If the desktop renderer is unavailable, install the official [WebView2 runtime](https://developer.microsoft.com/microsoft-edge/webview2/) or use `Start Studio.cmd` from the extracted source directory for portable browser mode.

## macOS/Linux

Clone or extract main, then enter its directory:

```sh
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install '.[desktop]'
.venv/bin/economy-studio desktop
```

If you prefer the portable browser UI, use `python3 launch.py` from the source directory instead. Keep its terminal open. The private UI binds to loopback only; do not share its session URL or expose its port.

## Install the optional CLI

From the source directory, in an isolated Python environment:

```sh
python -m pip install .
economy-studio --help
codex-economy --help
```

On macOS/Linux substitute your virtual environment's Python/commands as needed. The legacy `codex-economy install` command is **not** required to install Studio. It modifies only a managed block in Codex's AGENTS.md with backups; review [Codex integration](codex-integration.md) before choosing it. Only enable the optional upstream RTK hook explicitly.

## Configure the first connection

Open Providers, choose a provider, configure its official API key locally, then select permitted free models and confirm account eligibility where required. Save & connect persists settings; Test free connection makes one short synthetic model request. Do not paste credentials into GitHub, chat, logs or exported history. Saved keys use an available OS vault; if unavailable they remain session-only. See [provider guide](providers.md). Free mode is the default; no premium fallback occurs. Private access is a separate, revocable per-connection trust choice. Temporary public-only permission applies only to the current conversation and must not be used for confidential material.

Import existing history using [the history guide](history.md), verify the workspace, and start in Free mode. Native account operations have separate approval and quota requirements.

## Upgrade without losing data

Close Studio first. Local state is separate from application files: by default `~/.codex-economy` (or your configured `CODEX_ECONOMY_HOME`); remembered credentials remain in the OS vault. Keep that directory outside Git and back it up securely while Studio is closed. It contains private plaintext conversation data. Do not overwrite or reset it to fix an upgrade.

For a ZIP installation, download and extract fresh main, then run the same installer or portable launcher from the new folder. For a Git installation, check `git status` before updating; preserve local modifications. On a clean checkout use:

```sh
git switch main
git pull --ff-only origin main
python -m unittest discover -s tests -v
```

If a desktop or package installation is used, rerun its installation command against the updated checkout. Do not force-reset a modified checkout. Verify saved history, selected connection, trust settings and an explicitly authorized test connection before resuming private work. If native history appears incomplete, use the linked conversation refresh or Import history repair; do not alter original logs or databases.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Python not found | Install supported Python, then check `python --version` or `python3 --version`. |
| Desktop won't open | Verify WebView2 / pywebview backend, review terminal output, use portable mode to isolate rendering problems. |
| Key disappears at restart | Verify OS vault availability and saved-key state. Reenter a session-only key locally; no plaintext fallback. |
| No eligible model | Check free account verification, model catalog, per-connection privacy permission, input length and cooldown; use the synthetic connection test. |
| HTTP 429 or exhausted daily quota | Respect the provider reset/cooldown; wait or select an eligible different provider. Do not rotate accounts to evade limits. |
| Native CLI missing | Install and authorize the official CLI separately; for Codex use ECONOMY_CODEX_EXECUTABLE for a supported absolute executable path if needed. |
| Native history incomplete | Refresh linked history and inspect partial/cached/divergent status; use the original client or official export when unavailable. |
| Native turns unavailable | Verify linked Codex UUID, original login/provider, workspace, fresh quota, explicit premium allowance and compatible App Server. |

## Verify or uninstall

Run `python -m unittest discover -s tests -v` from the source directory. The repository CI includes browser and Windows installation checks; mocked inference is not a real provider or native desktop test. A local smoke test needs your own authorized account and device.

Close Studio before uninstalling. Windows: remove Economy Studio shortcuts and the application directory under LOCALAPPDATA. Portable: remove the extracted application files. A virtual environment can be removed separately. These actions intentionally preserve application data and OS vault credentials. Remove those separately only after reviewing and backing up what you need. If the optional managed Codex policy was installed, use `codex-economy uninstall`; review upstream RTK instructions separately.

[README](../README.md) · [Security](../SECURITY.md) · [Architecture](architecture.md) · [Providers](providers.md) · [History](history.md)
