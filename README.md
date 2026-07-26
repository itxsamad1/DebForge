<p align="center">
  <img src="docs/images/logo-full.png" alt="DebForge" width="220">
</p>

<h1 align="center">DebForge</h1>

<p align="center">
  <strong>Forge your perfect Debian desktop</strong><br>
  One-click local setup for Ubuntu, Kali, and Parrot — powered by <code>apt</code>, Flatpak, and curated scripts.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Ubuntu-supported-E95420?style=for-the-badge&logo=ubuntu&logoColor=white" alt="Ubuntu">
  <img src="https://img.shields.io/badge/Kali-supported-557C94?style=for-the-badge&logo=kalilinux&logoColor=white" alt="Kali">
  <img src="https://img.shields.io/badge/Parrot-supported-35C37D?style=for-the-badge" alt="Parrot">
  <img src="https://img.shields.io/badge/apt-supported-A80030?style=for-the-badge&logo=debian&logoColor=white" alt="apt">
  <img src="https://img.shields.io/badge/Flatpak-supported-4A86CF?style=for-the-badge&logo=flatpak&logoColor=white" alt="Flatpak">
  <img src="https://img.shields.io/badge/license-MIT-0a0908?style=for-the-badge" alt="MIT">
</p>

---

Tick the tools you want — Node via nvm, VS Code, Docker CE, PostgreSQL, Claude Code, and more — press **Install**, and DebForge runs the **best** install path for each app while wiring the env glue people usually forget: `JAVA_HOME`, Android SDK paths, nvm, corepack, Git identity, docker group.

Sibling of [**WinForge**](https://github.com/itxsamad1/WinForge) for Windows. Think **Ninite**, but for a Debian-family developer / security desktop.

## Quick start

1. Clone this repo onto an **Ubuntu / Kali / Parrot** machine (or a disposable VM).
2. Run:

```bash
chmod +x DebForge.sh
./DebForge.sh
```

3. Browser opens at `http://127.0.0.1:47114`.
4. Pick apps or a preset, press **Install**, approve the one sudo prompt in the terminal.

```text
./DebForge.sh                 normal launch
./DebForge.sh --port 47120    use a specific port
./DebForge.sh --no-browser    start the server without opening a browser
```

Stop with `Ctrl+C` in the terminal.

### Requirements

- Ubuntu 22.04 / 24.04, Kali Linux, or Parrot OS
- `python3` (stdlib only — no pip install to run DebForge)
- Network access for apt / Flathub / vendor repos
- Nothing else — no Node, no npm build step

## Features

- **Curated catalog** — editors, runtimes, databases, AI CLIs, security tools, media, utilities
- **One-click presets** — Essentials, Web Dev, Android, Python & AI, Backend, AI Agents, Security, Media
- **Live install UI** — per-app logs, percent, phase, elapsed time, and ETA
- **Already-installed detection** — PATH + `dpkg` + Flatpak
- **Post-install env setup** — docker group, JAVA_HOME, Android paths, nvm/corepack, Git defaults
- **Safe by design** — localhost only, session token, catalog allowlist (no raw shell from the browser)

## Package strategy (no junk)

| Kind | Use for |
| --- | --- |
| **apt** | System packages, CLIs, services — distro or vendor apt repos |
| **flatpak** | Desktop GUI apps via Flathub (Snap is not the default) |
| **script** | Only when apt/Flatpak are worse (nvm, Docker CE, official .debs, some AI CLIs) |

## How it works

```text
Browser  ──fetch /api/*──▶  Python server (unelevated)
                                │
                                ├─ catalog/apps.json
                                ├─ detect (dpkg / flatpak / PATH)
                                │
                                └─ launch job ──▶ run_job.py (sudo / root)
                                                      │
                                                      ├─ apt / flatpak / scripts
                                                      ├─ catalog/postinstall/*
                                                      │
                             UI polls ◀── state/jobs/<id>/ ◀┘
```

## Catalog

Apps live in [`catalog/apps.json`](catalog/apps.json). Presets are in [`catalog/presets.json`](catalog/presets.json).

Validate after edits:

```bash
python3 tools/validate_catalog.py
```

## Testing

**Safe smoke test** (installs nothing — OK on a Windows/dev host that only checks the API):

```bash
python3 tools/smoke_test.py
```

**Disposable Ubuntu container** (throwaway — see [`tools/sandbox/README.md`](tools/sandbox/README.md)):

```bash
./tools/sandbox/run-sandbox.sh
```

Do **not** run full install jobs against a WSL distro or Windows host you rely on. Use a VM or the sandbox container.

## Security

1. **Loopback only** — non-local requests are refused
2. **Session token** — minted at launch, required on every `/api/*` call
3. **No CORS for foreign origins**
4. **Catalog allowlist** — request bodies carry catalog keys only; no user string reaches a shell

## Layout

```text
DebForge.sh                 launcher
start.py                    port, token, browser
LICENSE / README / .gitignore
server/                     HTTP API + elevated runner
catalog/                    apps, presets, postinstall, scripts
web/                        UI (no build step)
tools/                      validate + smoke + sandbox
docs/                       assets / notes
state/                      runtime only (gitignored)
```

## Notes

- Targets **Python 3** + bash on Debian-family systems.
- Installs run **sequentially** so logs stay readable and `after` ordering works.
- Open a **new terminal** (or re-login) after installing — PATH and group membership need a fresh session.
- Scope is intentional: **Ubuntu · Kali · Parrot only** in v1.
- Not yet: uninstall/upgrade manager, Fedora/Arch, Snap-as-default, exportable profiles.

## Pairing

| OS | Repo |
| --- | --- |
| Windows | [WinForge](https://github.com/itxsamad1/WinForge) |
| Ubuntu / Kali / Parrot | **DebForge** |

## License

MIT — see [LICENSE](LICENSE).
