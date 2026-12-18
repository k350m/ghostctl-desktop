# ghostctl-desktop

[Русская версия (README.ru.md)](README.ru.md)

Standalone Linux desktop GUI console for managing **ESP32-S3** boards running **GhostESP** over USB Serial (`115200` baud). Built with Python and Tkinter so it opens as its own graphical window with native text selection, clipboard copy, quick sidebar controls, beginner-friendly command templates, RU/EN interface switching, and GitHub self-update.

## Features

- **Standalone GUI window:** Runs without keeping a terminal emulator open and integrates into the Linux application menu with a custom SVG icon (`assets/ghostctl.svg`).
- **Automatic serial discovery:** Detects `/dev/ttyACM*` and `/dev/ttyUSB*` ports automatically, or accepts an explicit port path as a CLI argument (`ghostctl /dev/ttyACM1`).
- **Non-blocking serial reader:** Reads incoming output in a background thread, strips ANSI escape codes, timestamps each line, and tracks live `TX` command and `RX` byte counters.
- **Native copy and session logging:** Supports standard mouse selection (`Ctrl+C` or right-click menu), one-click `COPY ALL`, and timestamped session log dumps (`Ctrl+S` or `DUMP`) saved to `~/.local/share/ghostctl/logs/`.
- **Quick sidebar buttons:** One-click commands grouped into `CORE`, `WIFI`, `BLE`, and `CATS`, plus an immediate `STOP ALL` button.
- **Step-by-step Templates tab:** 16 built-in presets for first-time board checks, country channel configuration, Wi-Fi AP/station scanning, RSSI tracking, probe-request monitoring, BLE/capture help, AP credential reset, stop, and reboot. Each card lets you either execute immediately or load the command chain (`&&`) into the input bar to edit parameters first.
- **Bilingual UI (RU / EN):** Switch between Russian and English directly inside the app.
- **Built-in GitHub updater:** Checks the configured repository for newer versions, validates Python syntax before replacing local files, and reloads cleanly.

## Requirements

- Linux desktop environment (tested on Debian 13 with KDE Plasma)
- Python 3.10+ with `python3-tk` and `python3-venv`
- `pyserial` (installed automatically into an isolated virtual environment)
- ESP32-S3 board flashed with GhostESP and connected over USB
- Read/write access to the serial device (usually via the `dialout` group)

## Installation

1. Clone the repository and enter the directory:

```bash
git clone https://github.com/<USERNAME>/ghostctl-desktop.git
cd ghostctl-desktop
```

2. Run the installer script:

```bash
chmod +x install.sh
./install.sh
```

The installer sets up an isolated virtual environment in `~/.local/share/ghostctl/venv`, installs `pyserial`, copies `ghostctl/gui.py` and `assets/ghostctl.svg`, creates the launcher at `~/.local/bin/ghostctl`, and registers the desktop entry at `~/.local/share/applications/ghostctl.desktop`.

3. If opening the port fails with `Permission denied`, add your user to the `dialout` group and log out and back in:

```bash
sudo usermod -aG dialout "$USER"
```

## Usage

- **From the application menu:** Launch **GhostCTL**.
- **From a terminal:**

```bash
ghostctl
```

- **With an explicit serial port:**

```bash
ghostctl /dev/ttyACM1
```

### Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `Enter` | Send command (supports `&&` chains) |
| `Up` / `Down` | Browse command history |
| `Ctrl+X` | Send `stop` to halt running tasks |
| `Ctrl+R` | Reconnect to the serial port |
| `Ctrl+S` | Save full session log to `~/.local/share/ghostctl/logs/` |
| `Ctrl+L` | Clear the console view |
| `Ctrl+C` | Copy selected text in the log pane |

## Project Layout

```text
ghostctl-desktop/
├── assets/
│   └── ghostctl.svg
├── ghostctl/
│   └── gui.py
├── install.sh
├── requirements.txt
├── README.md
├── README.ru.md
├── LICENSE
└── .gitignore
```

## Updating

Use the built-in `UPDATE` button inside the application header to pull the latest release from GitHub, or update manually via Git:

```bash
git pull
./install.sh
```

## Privacy & Safety Note

- Session logs saved under `~/.local/share/ghostctl/logs/` may contain nearby SSIDs, MAC addresses, and scan output. Do not commit log files to public repositories.
- Use this console only for diagnostics, education, and testing on hardware and networks you own or have explicit permission to test.

## License

MIT License. See `LICENSE` for details.
