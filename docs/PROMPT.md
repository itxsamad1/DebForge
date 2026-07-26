# DebForge — agent build prompt

Copy everything below the line into a new Cursor agent chat after opening the `DebForge` folder.

---

## Mission

Build **DebForge**: a zero-dependency local web app that sets up a fresh **Debian-family** Linux machine in one pass — same product idea as **WinForge** (https://github.com/itxsamad1/WinForge), but for Ubuntu, Kali Linux, and Parrot OS only.

Tagline direction: *Forge your perfect Debian desktop* (or similar). Think Ninite / WinForge, but for apt + Flatpak + curated scripts.

Do **not** target Fedora, Arch, openSUSE, or immutable atomic desktops in v1.

## Non-negotiable product rules (match WinForge quality)

1. **Zero install-time dependencies for DebForge itself** — no npm build, no pip install required to *run* DebForge. Prefer **Python 3 stdlib only** for the HTTP server (Python 3 is on Ubuntu/Kali/Parrot). Vanilla HTML/CSS/JS frontend (no React/Vite).
2. **Curated catalog only** — browser never sends raw shell. API accepts catalog `key`s; server resolves packages/scripts from allowlist.
3. **Localhost only** + session token on every `/api/*` call.
4. **One privilege prompt per batch** — collect sudo once (or detect already root), run the job; UI must not hang.
5. **Live progress UI** — per-step logs, phase, percent (best-effort), elapsed, ETA, Deselect all on selection bar.
6. **Already-installed detection** — `which`/PATH, `dpkg -l`, Flatpak list, optional version checks.
7. **Post-install env wiring** — docker group, nvm/Node LTS, corepack, git identity, JAVA_HOME / Android paths where relevant.
8. **Root layout hygiene** — repo root should only have entry scripts + LICENSE + README + `.gitignore`; everything else in folders (`server/`, `catalog/`, `web/`, `tools/`, `docs/`).
9. **Small commits**, push when the user asks (or when they have a standing “push small work” preference).
10. **No bloat** — every package source must be the *best* practical choice for that app on Debian-family, not “install somehow.”

## Target platforms (v1)

| Distro | Notes |
| --- | --- |
| Ubuntu 22.04 / 24.04 LTS (Desktop) | Primary |
| Kali Linux (rolling, current) | Same apt family; may need Flatpak enabled; careful with defaults |
| Parrot OS (Security / Home) | Debian-based; same stack |

Detect distro via `/etc/os-release` (`ID`, `ID_LIKE=debian`). Refuse or warn clearly on non-Debian-like systems.

## Package strategy (best source per app — no junk)

Use **three kinds only** in the catalog:

### 1. `apt` (default for system / CLI / libraries)

- `apt-get install -y` with noninteractive (`DEBIAN_FRONTEND=noninteractive`).
- Prefer **official distro packages** when quality is good.
- For newer stacks (Node, Docker CE, PostgreSQL official, etc.), add **vendor apt repos** via small idempotent setup scripts *before* install — still counted as `apt` kind with `preInstall` / repo keys, not random curl|bash in the browser.
- Never recommend Snap as the primary path unless the app is Snap-only *and* clearly noted.

### 2. `flatpak` (GUI desktop apps)

- Prefer Flathub.
- Ensure Flatpak + Flathub remote exist (bootstrap once with apt if missing).
- Install as user or system consistently; document the choice (prefer **user** Flatpak when possible to reduce sudo surface for GUI apps — but batch sudo for apt is fine).
- Examples: browsers, Discord, OBS, sometimes IDEs if Flathub build is the best UX.

### 3. `script` (only when apt/Flatpak are worse)

Use curated scripts under `catalog/scripts/` for:
- Official upstream installers that beat distro packages (e.g. some AI CLIs, Flutter, nvm-based Node if apt Node is too old, vendor .deb download when repo is painful).
- Same bar as WinForge PostgreSQL: if the “official” path is broken (403, bad package), **bypass with a controlled download + verify**, don’t ship a broken apt id.

### Explicitly avoid in v1

- Snap as default
- AppImage sprawl (optional later as `manual`)
- Nix / Homebrew-on-Linux as core
- Piping unknown `curl | bash` from the web UI
- Chocolatey/winget-style “install everything from one random mirror”

## Architecture (mirror WinForge, Linux-native)

```text
Browser  ──fetch /api/*──▶  server (unelevated Python)
                                │
                                ├─ catalog/apps.json
                                ├─ detect (dpkg / flatpak / PATH)
                                │
                                └─ launch job ──▶ run-job (sudo / root)
                                                      │
                                                      ├─ apt / flatpak / scripts
                                                      ├─ catalog/postinstall/*
                                                      │
                             UI polls ◀── state/jobs/<id>/ ◀┘
```

Suggested entrypoints:

- `./DebForge.sh` — chmod +x launcher (detect python3, start server, open browser)
- `start.py` or `server/main.py` — HTTP listener on localhost (e.g. port `47114` so it doesn’t clash with WinForge `47113`)

Job model:

- Write `plan.json` + `status.json` + per-step logs under `state/jobs/<id>/`
- Detach privileged runner so the HTTP server stays responsive
- One `sudo -v` / pkexec / askpass flow per batch (pick the most reliable UX on Ubuntu GNOME; document Kali/Parrot)

## Catalog shape

Reuse WinForge concepts:

```json
{
  "key": "postgresql",
  "name": "PostgreSQL",
  "kind": "apt",
  "packages": ["postgresql", "postgresql-contrib"],
  "category": "databases",
  "description": "...",
  "after": [],
  "postInstall": [],
  "detect": { "cmd": "psql" }
}
```

Flatpak example fields: `"kind": "flatpak", "id": "org.telegram.desktop"`.  
Script example: `"kind": "script", "command": "nvm-node"`.

Presets: Web Dev, Android, Python & AI, Backend, AI Agents, Hacking/Security toolkit (Kali/Parrot-friendly but useful on Ubuntu too), Media.

Aim for a **strong curated set** (quality > quantity). Port the WinForge catalog ideas where they make sense; swap Windows-only apps; add Linux-native staples (build-essential, curl, flatpak, gnome-tweaks, etc.).

## UI / UX

- Dark forge aesthetic sibling of WinForge (not a clone of purple AI-slop themes).
- Categories, search, presets, selection bar with **Install**, **Options**, **Deselect all**.
- Progress panel with realistic percent when possible; soft crawl between milestones if apt/flatpak output is coarse.
- Brand name **DebForge** as a hero-level signal in README; keep repo root clean.

## Security

- Bind `127.0.0.1` only
- Session token header/query required for API
- Catalog allowlist only
- No CORS wide open
- Scripts must be repo-local files, never remote body execution from the client
- Log passwords (if any generated) clearly once; don’t store in DebForge state by default

## Testing

- `tools/Smoke-Test.py` (or shell) — catalog validate, allowlist, detect API, no real installs
- Optional: document testing in a VM / container; Windows Sandbox equivalent isn’t required
- Validate `apps.json` schema

## README requirements

- Centered mark + capsules (Ubuntu / Kali / Parrot / apt / Flatpak)
- Quick start: `chmod +x DebForge.sh && ./DebForge.sh`
- Requirements: Debian-like OS, python3, network; Flatpak auto-bootstrap OK
- MIT license
- Honest about scope: Ubuntu, Kali, Parrot only

## Implementation order

1. Skeleton: launcher, Python localhost server, static web, session token, catalog API  
2. Detect installed + UI render catalog/presets/selection  
3. Job runner with sudo batch: apt installs  
4. Flatpak kind + Flathub bootstrap  
5. Script kind + a few high-value scripts (nvm/Node, Docker CE repo, etc.)  
6. Postinstall hooks + presets  
7. Progress polish, Deselect all, README, root cleanup  
8. Smoke tests  

## Reference

Study the sibling project layout and product decisions in WinForge (`d:\Dev-helper` or https://github.com/itxsamad1/WinForge): catalog allowlist, detached jobs, postinstall, UI selection bar, PostgreSQL-style “best path not official-broken path” mindset. **Do not copy PowerShell** — reimplement cleanly in Python/bash.

## Out of scope for v1

- Uninstaller / upgrade manager
- Multi-distro (Fedora/Arch)
- Mobile, WSL-as-primary (WSL Ubuntu can be a nice bonus later if detect works)
- Cloud sync of profiles

## Success criteria

A user on a fresh Ubuntu 24.04 Desktop can clone DebForge, run `./DebForge.sh`, pick a Web Dev preset, approve sudo once, and end up with git, a modern Node toolchain, Docker (if selected), VS Code or Flatpak editor, and sane PATH — without hand-editing sources.list or hunting Flathub by hand.
