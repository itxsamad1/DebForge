<p align="center">
  <h1 align="center">DebForge</h1>
</p>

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
</p>

---

> **Status:** scaffold + build prompt only. Open this folder in Cursor and paste [`PROMPT.md`](PROMPT.md) to an agent to implement (sibling of [WinForge](https://github.com/itxsamad1/WinForge)).

## Why DebForge

Same idea as WinForge on Windows: tick the tools you want, press Install, get a working machine — including the env glue people usually forget.

**Scope (on purpose):** Ubuntu · Kali · Parrot only (Debian-family). Not Fedora/Arch.

**Install backends (best source per app, no junk):**

| Kind | Use for |
| --- | --- |
| **apt** | System packages, CLIs, services — official or vendor apt repos |
| **flatpak** | Desktop GUI apps via Flathub |
| **script** | Only when apt/Flatpak are worse (nvm, some upstream CLIs, etc.) |

No Snap-by-default. No random `curl \| bash` from the browser. Catalog allowlist only.

## How to build it

1. In Cursor: **File → Open Folder** → `D:\DebForge`
2. New agent chat → paste the full contents of [`PROMPT.md`](PROMPT.md) (or say “implement PROMPT.md”)
3. When it works on a real Ubuntu VM, create the GitHub repo and push

## Pairing

| OS | Repo |
| --- | --- |
| Windows | **WinForge** |
| Ubuntu / Kali / Parrot | **DebForge** |

## License

MIT (add `LICENSE` when the implementation lands).
