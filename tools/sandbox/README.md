# DebForge sandbox — disposable Linux testing

**Do not** run install jobs against your daily Windows desktop or a WSL distro you care about.

## Safe options

1. **This Docker sandbox** (Ubuntu 24.04 container) — throwaway; closing the container discards state.
2. **VirtualBox / Hyper-V / cloud VM** — clone DebForge into a disposable Ubuntu/Kali/Parrot VM.
3. **Host smoke test only** — `python tools/smoke_test.py` validates catalog + localhost API and installs **nothing**.

## Docker (on a Linux host or Linux VM)

```bash
chmod +x tools/sandbox/run-sandbox.sh
./tools/sandbox/run-sandbox.sh
```

Interactive:

```bash
docker build -t debforge-sandbox -f tools/sandbox/Dockerfile .
docker run --rm -it debforge-sandbox bash
./DebForge.sh --no-browser
```

## Full install drill (VM recommended)

Inside Ubuntu 24.04 Desktop (VM):

```bash
chmod +x DebForge.sh
./DebForge.sh
```

Pick the **Essentials** or **Web Dev** preset, approve sudo once, confirm packages land.
