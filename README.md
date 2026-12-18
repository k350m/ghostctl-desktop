<div align="center">

<img src="assets/banner.svg" alt="ghostctl-desktop banner" width="100%"/>

<br/><br/>

<a href="https://github.com/k350m/ghostctl-desktop/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-00ff66?style=for-the-badge&labelColor=060a07" alt="MIT License"/></a>
<img src="https://img.shields.io/badge/platform-Linux-2ce66b?style=for-the-badge&labelColor=060a07" alt="Linux"/>
<img src="https://img.shields.io/badge/python-3.10%2B-38f2ff?style=for-the-badge&labelColor=060a07" alt="Python 3.10+"/>
<img src="https://img.shields.io/badge/target-ESP32--S3-7dff9b?style=for-the-badge&labelColor=060a07" alt="ESP32-S3"/>

<p><strong>Standalone graphical control desk for ESP32-S3 boards running GhostESP over USB Serial.</strong></p>

<p>
  <a href="README.ru.md">Русская версия</a> ·
  <a href="#highlights">Highlights</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#controls">Controls</a>
</p>

</div>

---

## Highlights

- **Dedicated desktop window** — opens straight from the Linux app launcher with its own vector icon and zero terminal clutter.
- **Automatic port detection** — finds USB CDC and UART adapters automatically, or takes a device path directly on launch.
- **Threaded serial stream** — strips escape sequences, prepends timestamps, and counts outgoing commands and incoming bytes without freezing the UI.
- **Clean copy & log export** — normal mouse selection, right-click copy menu, full-buffer clipboard copy, and timestamped log files on disk.
- **Guided presets tab** — 16 numbered cards covering initial checks, channel region selection, Wi-Fi scans, signal tracking, probe monitoring, and safe stops.
- **Bilingual layout & repo updates** — Russian/English UI toggle plus syntax-checked updates pulled from `k350m/ghostctl-desktop`.

## Quick Start

```bash
git clone https://github.com/k350m/ghostctl-desktop.git
cd ghostctl-desktop
chmod +x install.sh && ./install.sh
```

If Linux denies serial access, grant your account `dialout` membership and start a new login session:

```bash
sudo usermod -aG dialout "$USER"
```

Launch **GhostCTL** from your desktop menu or run `ghostctl` (optionally passing a device path such as `/dev/ttyACM1`).

## Controls

| Keys | Result |
| :--- | :--- |
| `Enter` | Send command or `&&` sequence |
| `Up` / `Down` | Walk through command history |
| `Ctrl+X` | Halt active tasks (`stop`) |
| `Ctrl+R` | Reopen serial link |
| `Ctrl+S` | Write session log to disk |
| `Ctrl+L` | Clear output buffer |
| `Ctrl+C` | Copy highlighted text |

## Repository Map

```text
ghostctl-desktop/
├── assets/
│   ├── banner.svg
│   └── ghostctl.svg
├── ghostctl/
│   └── gui.py
├── install.sh
├── requirements.txt
├── README.md
├── README.ru.md
└── LICENSE
```

> **Note:** Saved logs can record nearby network identifiers and hardware addresses, so keep them out of public commits. Operate only on devices and networks you own or have permission to inspect.
