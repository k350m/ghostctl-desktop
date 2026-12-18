#!/usr/bin/env python3
import glob
import json
import os
import queue
import re
import sys
import threading
import time
import tkinter as tk
import urllib.request
from datetime import datetime
from pathlib import Path
from tkinter import Menu

import serial

APP_VERSION = "0.0.4"
REPO = "k350m/ghostctl-desktop"
RAW_HOST = "raw." + "githubusercontent.com"
RAW_BASE = f"https://{RAW_HOST}/{REPO}/main"
ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
DATA_DIR = Path.home() / ".local" / "share" / "ghostctl"
LOG_DIR = DATA_DIR / "logs"
CONFIG_PATH = DATA_DIR / "config.json"

I18N = {
    "ru": {
        "tab_console": "[ КОНСОЛЬ ]",
        "tab_templates": "[ ШАБЛОНЫ ]",
        "copy_all": "COPY ALL",
        "dump": "DUMP",
        "reconnect": "RECONNECT",
        "clear": "CLEAR",
        "update": "ОБНОВИТЬ",
        "lang_btn": "EN",
        "run": "ЗАПУСТИТЬ",
        "to_input": "В ПОЛЕ",
        "ctx_copy": "Копировать",
        "ctx_copy_all": "Копировать всё",
        "ctx_clear": "Очистить",
        "stop_all": "СТОП ВСЁ",
        "reboot": "reboot",
        "groups": {"CORE": "БАЗА", "WIFI": "WIFI", "BLE": "BLE", "CATS": "СПРАВКА"},
        "copied": "весь лог сессии скопирован в буфер",
        "dumped": "лог сохранён ->",
        "no_port": "порт /dev/ttyACM* или /dev/ttyUSB* не найден (Ctrl+R)",
        "connected": "подключено ->",
        "offline_cmd": "нет связи — команда не отправлена:",
        "upd_checking": "проверка обновлений...",
        "upd_latest": "установлена последняя версия",
        "upd_found": "доступно обновление ->",
        "upd_ok": "обновлено, перезапуск...",
        "upd_err": "ошибка обновления:",
    },
    "en": {
        "tab_console": "[ CONSOLE ]",
        "tab_templates": "[ PRESETS ]",
        "copy_all": "COPY ALL",
        "dump": "DUMP",
        "reconnect": "RECONNECT",
        "clear": "CLEAR",
        "update": "UPDATE",
        "lang_btn": "RU",
        "run": "RUN",
        "to_input": "LOAD",
        "ctx_copy": "Copy",
        "ctx_copy_all": "Copy all",
        "ctx_clear": "Clear",
        "stop_all": "STOP ALL",
        "reboot": "reboot",
        "groups": {"CORE": "CORE", "WIFI": "WIFI", "BLE": "BLE", "CATS": "HELP"},
        "copied": "copied full session log to clipboard",
        "dumped": "session dumped ->",
        "no_port": "no /dev/ttyACM* or /dev/ttyUSB* detected (Ctrl+R)",
        "connected": "link established ->",
        "offline_cmd": "offline — cannot send:",
        "upd_checking": "checking for updates...",
        "upd_latest": "already on latest version",
        "upd_found": "update available ->",
        "upd_ok": "updated, restarting...",
        "upd_err": "update failed:",
    },
}

TEMPLATES = [
    (
        "Урок 1. Профиль железа, прошивки и задач",
        "Lab 1. Chip, firmware & FreeRTOS tasks",
        "Зачем: проверить модель чипа, память/PSRAM, версию сборки и запущенные задачи FreeRTOS перед работой с радиомодулем.",
        "Why: inspect chip model, heap/PSRAM, firmware build and active FreeRTOS tasks before starting radio tasks.",
        ["chipinfo", "version", "ps"],
    ),
    (
        "Урок 2. Активные модули и NVS-настройки",
        "Lab 2. Active hardware & NVS settings",
        "Зачем: увидеть, какие устройства и пины включены на плате, и посмотреть список сохранённых ключей NVS.",
        "Why: check which devices and pins are enabled on the board and list stored NVS configuration keys.",
        ["devices", "settings list"],
    ),
    (
        "Урок 3. Код страны и план каналов",
        "Lab 3. Country code & channel hop plan",
        "Зачем: код страны задаёт разрешённые каналы (обрати внимание: RU нет в списке Supported твоей сборки, постоянные — US, GB, JP, AU, CN, 01). Проверь hop после смены.",
        "Why: country code controls legal channels (persisted UI values: US, GB, JP, AU, CN, 01). Inspect the active hop plan right after.",
        ["setcountry 01", "hop"],
    ),
    (
        "Урок 4. Скан точек доступа с таймером",
        "Lab 4. Timed AP scan (scanap 5)",
        "Зачем: scanap принимает длительность в секундах и сам выводит список [индекс], SSID, BSSID, RSSI и Channel (в твоём логе так нашлось 7 точек).",
        "Why: scanap accepts a duration in seconds and prints [index], SSID, BSSID, RSSI and Channel automatically.",
        ["scanap 5"],
    ),
    (
        "Урок 5. График загруженности каналов",
        "Lab 5. Channel congestion chart",
        "Зачем: встроенная команда congestion строит диаграмму загруженности каналов 2.4 ГГц — сравни непересекающиеся 1, 6, 11 с промежуточными.",
        "Why: the built-in congestion command plots 2.4 GHz channel load so you can compare 1, 6 and 11 against overlapping channels.",
        ["congestion"],
    ),
    (
        "Урок 6. Пассивная проверка WPA3 и PMF",
        "Lab 6. Passive WPA3 & PMF audit",
        "Зачем: без выбора индекса wpa3check строит сводную таблицу по всем найденным AP: WPA3, transition mode, PMF и шифр (запускай после scanap 5).",
        "Why: without a selected AP, wpa3check prints a summary table across all scanned APs covering WPA3, transition mode, PMF and cipher.",
        ["wpa3check"],
    ),
    (
        "Урок 7. Замер RSSI выбранной точки (trackap)",
        "Lab 7. Track AP signal strength (RSSI)",
        "Зачем: замени 0 на индекс своей точки из scanap/list -a и пройди по комнатам, наблюдая падение RSSI в дБм. Остановка: Ctrl+X.",
        "Why: replace 0 with your own AP index from scanap/list -a and walk between rooms to observe RSSI drop in dBm. Stop: Ctrl+X.",
        ["select -a 0", "trackap"],
    ),
    (
        "Урок 8. Поиск клиентских устройств (scansta)",
        "Lab 8. Client station discovery",
        "Зачем: scansta прыгает по каналам и показывает связку Station MAC -> Associated AP и производителя по OUI. Остановка: stopscan или Ctrl+X.",
        "Why: scansta hops channels and prints Station MAC -> Associated AP plus vendor OUI. Stop with stopscan or Ctrl+X.",
        ["scansta"],
    ),
    (
        "Урок 9. Проверка рандомизации MAC в list -s",
        "Lab 9. Randomized vs real MACs (list -s)",
        "Зачем: у рандомизированных MAC второй hex-символ первого байта — 2, 6, A или E (как DA:A9... в твоём логе), а у заводских часто определяется вендор (например Xiaomi).",
        "Why: randomized MACs have 2, 6, A or E as the second hex nibble (like DA:A9... in your log), while factory MACs often resolve a vendor.",
        ["list -s"],
    ),
    (
        "Урок 10. Радар сигнала клиента (tracksta)",
        "Lab 10. Track client RSSI (tracksta)",
        "Зачем: замени 0 на индекс своего устройства из list -s и сравни стабильность сигнала телефона с роутером. Остановка: Ctrl+X.",
        "Why: replace 0 with your own device index from list -s and compare client signal stability against your router. Stop: Ctrl+X.",
        ["select -s 0", "tracksta"],
    ),
    (
        "Урок 11. Комбинированный скан (scanall)",
        "Lab 11. Combined AP + station scan",
        "Зачем: scanall 8 за один проход собирает и точки доступа, и клиентов вокруг без ручного переключения режимов.",
        "Why: scanall 8 collects both access points and client stations in a single pass.",
        ["scanall 8"],
    ),
    (
        "Урок 12. План прыжков только по 1, 6, 11",
        "Lab 12. Pin hop plan to 1, 6, 11",
        "Зачем: ограничить обход тремя непересекающимися каналами 2.4 ГГц, чтобы не тратить время на промежуточные каналы.",
        "Why: restrict channel hopping to the three non-overlapping 2.4 GHz channels (1, 6, 11).",
        ["hop 1,6,11", "hop"],
    ),
    (
        "Урок 13. Прослушка Probe-запросов на канале 6",
        "Lab 13. Probe requests on channel 6",
        "Зачем: фиксирует радио на канале 6 без прыжков (замени 6 на канал своего роутера). Выключи и включи Wi-Fi на телефоне; стоп: listenprobes stop.",
        "Why: pins the radio to channel 6 without hopping (replace 6 with your router channel). Toggle Wi-Fi on your phone; stop: listenprobes stop.",
        ["listenprobes 6"],
    ),
    (
        "Урок 14. Детектор WiFi Pineapple в эфире",
        "Lab 14. PineAP anomaly monitor",
        "Зачем: pineap отслеживает характерные признаки подменных точек доступа в эфире. Остановка: pineap -s.",
        "Why: pineap monitors the air for rogue AP / WiFi Pineapple signatures. Stop with pineap -s.",
        ["pineap"],
    ),
    (
        "Урок 15. Разобранные BLE-рекламы (blescan -adv)",
        "Lab 15. Parsed BLE advertisers",
        "Зачем: собирает рекламные пакеты Bluetooth LE вокруг; останови через blescan -s и выведи сводную таблицу командой listadv.",
        "Why: captures Bluetooth LE advertising packets nearby; stop with blescan -s and print the parsed table with listadv.",
        ["blescan -adv"],
    ),
    (
        "Урок 16. Таблица BLE-реклам (listadv)",
        "Lab 16. Inspect parsed BLE table",
        "Зачем: показывает разобранные BLE-устройства, накопленные после запуска blescan -adv.",
        "Why: displays parsed BLE advertisers collected during blescan -adv.",
        ["blescan -s", "listadv"],
    ),
    (
        "Урок 17. Детектор трекеров и маяков (bledetect)",
        "Lab 17. Tracker & beacon detector",
        "Зачем: bledetect ищет трекеры, скиммеры и маяки по сигнатурам; список найденного смотри через bledetect -l, статус — bledetect -i, стоп — bledetect -s.",
        "Why: bledetect scans for trackers, skimmers and beacons by signature; inspect with bledetect -l or bledetect -i, stop with bledetect -s.",
        ["bledetect"],
    ),
    (
        "Урок 18. Список и статус bledetect",
        "Lab 18. Review bledetect results",
        "Зачем: останавливает скан с сохранением списка, выводит найденные устройства с RSSI и показывает сводку состояния.",
        "Why: stops scanning while keeping results, lists discovered devices with RSSI, and prints detector status.",
        ["bledetect -s", "bledetect -l", "bledetect -i"],
    ),
    (
        "Урок 19. Сканер AirTag и BLE-спама",
        "Lab 19. BLE spam detector",
        "Зачем: blescan -ds отслеживает всплески поддельных BLE-уведомлений (Apple/Google/MS/Samsung) рядом. Остановка: blescan -s.",
        "Why: blescan -ds monitors nearby air for BLE popup spam bursts. Stop with blescan -s.",
        ["blescan -ds"],
    ),
    (
        "Урок 20. Подключаемые GATT-устройства BLE",
        "Lab 20. Connectable BLE GATT scan",
        "Зачем: blescan -g отбирает только устройства, допускающие GATT-подключение (часы, датчики, колонки). Остановка: blescan -s.",
        "Why: blescan -g filters for connectable GATT peripherals nearby. Stop with blescan -s.",
        ["blescan -g"],
    ),
    (
        "Урок 21. Сетевой интерфейс и ARP-скан LAN",
        "Lab 21. Interface status & LAN ARP scan",
        "Зачем: после подключения платы к своей Wi-Fi сети ifconfig покажет выданный IP, а scanarp найдёт активные хосты в локальной подсети.",
        "Why: once the board joins your Wi-Fi network, ifconfig shows its IP and scanarp discovers active hosts on the subnet.",
        ["ifconfig", "scanarp"],
    ),
    (
        "Урок 22. Пассивные имена в LAN (mdnssniff)",
        "Lab 22. Passive LAN names (mDNS/SSDP)",
        "Зачем: собирает широковещательные имена mDNS, LLMNR, SSDP и NetBIOS в твоей локальной сети без активного сканирования. Стоп: mdnssniff stop.",
        "Why: passively collects mDNS, LLMNR, SSDP and NetBIOS host announcements on your LAN. Stop with mdnssniff stop.",
        ["mdnssniff all"],
    ),
    (
        "Урок 23. Сканер портов локальной подсети",
        "Lab 23. Local subnet port scan",
        "Зачем: проверяет типовые открытые порты на узлах твоей домашней сети (требует подключения ESP32-S3 к Wi-Fi).",
        "Why: checks common open ports across hosts on your local subnet (requires ESP32-S3 connected to Wi-Fi).",
        ["scanports local"],
    ),
    (
        "Урок 24. Чистая остановка всех подсистем",
        "Lab 24. Clean stop of all subsystems",
        "Зачем: гарантированно освобождает Wi-Fi и BLE после экспериментов (останавливает сканы, listenprobes, pineap, mdnssniff и bledetect).",
        "Why: cleanly stops active Wi-Fi and BLE jobs (scans, listenprobes, pineap, mdnssniff and bledetect).",
        ["stop", "listenprobes stop", "pineap -s", "mdnssniff stop", "bledetect -s"],
    ),
]

BG = "#060a07"
PANEL = "#09120b"
CARD = "#0b170e"
BTN = "#0c1910"
BTN_HOVER = "#14381e"
BORDER = "#1d5c2e"
FG = "#7dff9b"
FG_BRIGHT = "#00ff66"
FG_DIM = "#2c7a40"
DANGER = "#ff6b6b"
DANGER_BG = "#1c0c0d"
INFO = "#38f2ff"


def load_lang() -> str:
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if data.get("lang") in ("ru", "en"):
            return data["lang"]
    except Exception:
        pass
    return "ru"


def save_lang(lang: str) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps({"lang": lang}), encoding="utf-8")


def parse_ver(v: str) -> tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", v)]
    return tuple(nums) if nums else (0,)


def detect_port(explicit: str | None = None) -> str | None:
    if explicit and os.path.exists(explicit):
        return explicit
    for pattern in ("/dev/ttyACM*", "/dev/ttyUSB*"):
        matches = sorted(glob.glob(pattern))
        if matches:
            return matches[0]
    return None


def clean_line(raw: bytes) -> str:
    text = raw.decode("utf-8", errors="replace")
    text = ANSI_RE.sub("", text)
    return text.replace("\r", "").strip("\n")


class GhostCtlGUI(tk.Tk):
    def __init__(self, port: str | None = None, baud: int = 115200):
        super().__init__(className="ghostctl")
        self.lang = load_lang()
        self.title(f"GhostCTL v{APP_VERSION} // ESP32-S3")
        self.geometry("1160x710")
        self.minsize(840, 520)
        self.configure(bg=BG)

        self.requested_port = port
        self.active_port: str | None = None
        self.baud = baud
        self.ser: serial.Serial | None = None
        self.lock = threading.Lock()
        self.stop_evt = threading.Event()
        self.rx_queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self.rx_bytes = 0
        self.tx_cmds = 0
        self.history: list[str] = []
        self.hist_idx = 0
        self.session_lines: list[str] = []
        self.active_tab = "console"

        self._build_ui()
        self._bind_keys()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.emit(f"GHOSTCTL v{APP_VERSION} // {REPO}", "bright")
        self.connect_serial()
        threading.Thread(target=self.reader_loop, daemon=True).start()
        self.after(40, self.drain_queue)
        self.after(400, self.update_status)
        self.after(2500, lambda: self.check_update(silent=True))

    def tr(self, key: str):
        return I18N[self.lang][key]

    def _build_ui(self) -> None:
        for child in self.winfo_children():
            child.destroy()

        topbar = tk.Frame(self, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, height=38)
        topbar.pack(fill=tk.X, padx=8, pady=(8, 4))
        topbar.pack_propagate(False)

        self.status_var = tk.StringVar(value=f"GHOSTCTL v{APP_VERSION}  |  OFFLINE")
        tk.Label(
            topbar,
            textvariable=self.status_var,
            bg=PANEL,
            fg=FG_BRIGHT,
            font=("Monospace", 10, "bold"),
            anchor="w",
            padx=12,
        ).pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        for label, cmd in (
            (self.tr("lang_btn"), self.toggle_lang),
            (self.tr("update"), lambda: self.check_update(silent=False)),
            (self.tr("copy_all"), self.copy_all),
            (self.tr("dump"), self.save_log),
            (self.tr("reconnect"), self.connect_serial),
            (self.tr("clear"), self.clear_log),
        ):
            tk.Button(
                topbar,
                text=label,
                command=cmd,
                bg=BTN,
                fg=FG,
                activebackground=BTN_HOVER,
                activeforeground="#d9ffe2",
                relief=tk.FLAT,
                bd=0,
                padx=9,
                font=("Monospace", 9, "bold"),
                cursor="hand2",
            ).pack(side=tk.RIGHT, padx=3, pady=5)

        body = tk.Frame(self, bg=BG)
        body.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        sidebar = tk.Frame(body, bg=PANEL, width=210, highlightbackground=BORDER, highlightthickness=1)
        sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 6))
        sidebar.pack_propagate(False)

        groups = [
            ("CORE", [("chipinfo", "chipinfo"), ("help all", "help all"), (self.tr("stop_all"), "stop"), (self.tr("reboot"), "reboot")]),
            ("WIFI", [("help wifi", "help wifi"), ("scanap", "scanap"), ("list -a", "list -a"), ("scansta", "scansta"), ("list -s", "list -s")]),
            ("BLE", [("help ble", "help ble"), ("blebridge status", "blebridge status")]),
            ("CATS", [("capture", "help capture"), ("beacon", "help beacon"), ("portal", "help portal"), ("shell", "help shell"), ("misc", "help misc")]),
        ]
        for gkey, items in groups:
            tk.Label(
                sidebar,
                text=f"// {self.tr('groups')[gkey]}",
                bg=PANEL,
                fg="#2ce66b",
                font=("Monospace", 9, "bold"),
                anchor="w",
                padx=10,
                pady=4,
            ).pack(fill=tk.X, pady=(6, 1))
            for label, cmd in items:
                is_danger = cmd in ("stop", "reboot")
                tk.Button(
                    sidebar,
                    text=f"> {label}",
                    command=lambda c=cmd: self.send_cmd(c),
                    bg=DANGER_BG if is_danger else BTN,
                    fg=DANGER if is_danger else FG,
                    activebackground="#3d1417" if is_danger else BTN_HOVER,
                    activeforeground="#ffd6d6" if is_danger else "#d9ffe2",
                    relief=tk.FLAT,
                    bd=0,
                    anchor="w",
                    padx=12,
                    pady=3,
                    font=("Monospace", 9),
                    cursor="hand2",
                ).pack(fill=tk.X, padx=6, pady=1)

        right = tk.Frame(body, bg=BG)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tab_bar = tk.Frame(right, bg=BG, height=30)
        tab_bar.pack(fill=tk.X, pady=(0, 4))
        tab_bar.pack_propagate(False)

        self.tab_console_btn = tk.Button(
            tab_bar,
            text=self.tr("tab_console"),
            command=lambda: self.switch_tab("console"),
            bg=BTN_HOVER,
            fg=FG_BRIGHT,
            relief=tk.FLAT,
            bd=0,
            padx=14,
            font=("Monospace", 9, "bold"),
            cursor="hand2",
        )
        self.tab_console_btn.pack(side=tk.LEFT, padx=(0, 4), fill=tk.Y)

        self.tab_tpl_btn = tk.Button(
            tab_bar,
            text=self.tr("tab_templates"),
            command=lambda: self.switch_tab("templates"),
            bg=PANEL,
            fg=FG,
            relief=tk.FLAT,
            bd=0,
            padx=14,
            font=("Monospace", 9, "bold"),
            cursor="hand2",
        )
        self.tab_tpl_btn.pack(side=tk.LEFT, fill=tk.Y)

        self.views_host = tk.Frame(right, bg=BG)
        self.views_host.pack(fill=tk.BOTH, expand=True)

        self.console_view = tk.Frame(self.views_host, bg=BG, highlightbackground=BORDER, highlightthickness=1)
        self.log = tk.Text(
            self.console_view,
            bg="#050806",
            fg=FG,
            insertbackground=FG_BRIGHT,
            selectbackground="#1f6b33",
            selectforeground="#e6ffec",
            font=("Monospace", 10),
            wrap=tk.WORD,
            relief=tk.FLAT,
            bd=8,
            state=tk.DISABLED,
            cursor="xterm",
        )
        scroll = tk.Scrollbar(self.console_view, command=self.log.yview, bg=PANEL, troughcolor=BG, relief=tk.FLAT)
        self.log.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.log.tag_config("ts", foreground=FG_DIM)
        self.log.tag_config("normal", foreground="#8dffad")
        self.log.tag_config("bright", foreground=FG_BRIGHT, font=("Monospace", 10, "bold"))
        self.log.tag_config("warn", foreground="#ffaa33")
        self.log.tag_config("err", foreground=DANGER)
        self.log.tag_config("info", foreground=INFO)

        if self.session_lines:
            self.log.configure(state=tk.NORMAL)
            for line in self.session_lines[-500:]:
                self.log.insert(tk.END, line + "\n", "normal")
            self.log.see(tk.END)
            self.log.configure(state=tk.DISABLED)

        self.menu = Menu(self, tearoff=0, bg=PANEL, fg=FG, activebackground=BTN_HOVER, activeforeground="#e6ffec")
        self.menu.add_command(label=self.tr("ctx_copy"), command=self.copy_selection)
        self.menu.add_command(label=self.tr("ctx_copy_all"), command=self.copy_all)
        self.menu.add_separator()
        self.menu.add_command(label=self.tr("ctx_clear"), command=self.clear_log)
        self.log.bind("<Button-3>", lambda e: self.menu.tk_popup(e.x_root, e.y_root))
        self.log.bind("<Control-c>", lambda e: self.copy_selection())

        self.templates_view = tk.Frame(self.views_host, bg=BG, highlightbackground=BORDER, highlightthickness=1)
        self._build_templates_view()

        cmd_row = tk.Frame(right, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, height=38)
        cmd_row.pack(fill=tk.X, pady=(6, 0))
        cmd_row.pack_propagate(False)
        tk.Label(cmd_row, text="ghost>", bg=PANEL, fg=FG_BRIGHT, font=("Monospace", 10, "bold"), padx=10).pack(side=tk.LEFT)
        self.entry = tk.Entry(
            cmd_row,
            bg=PANEL,
            fg="#c8ffd4",
            insertbackground=FG_BRIGHT,
            selectbackground="#1f6b33",
            relief=tk.FLAT,
            bd=0,
            font=("Monospace", 10),
        )
        self.entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))
        self.entry.bind("<Return>", self._on_submit)
        self.entry.bind("<Up>", self._hist_up)
        self.entry.bind("<Down>", self._hist_down)
        self.switch_tab(self.active_tab)

    def _build_templates_view(self) -> None:
        canvas = tk.Canvas(self.templates_view, bg="#050806", highlightthickness=0)
        vscroll = tk.Scrollbar(self.templates_view, orient=tk.VERTICAL, command=canvas.yview, bg=PANEL, troughcolor=BG, relief=tk.FLAT)
        inner = tk.Frame(canvas, bg="#050806")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win_id, width=e.width))
        canvas.configure(yscrollcommand=vscroll.set)
        vscroll.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units") if self.active_tab == "templates" else None)
        canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units") if self.active_tab == "templates" else None)

        for t_ru, t_en, d_ru, d_en, cmds in TEMPLATES:
            title = t_ru if self.lang == "ru" else t_en
            desc = d_ru if self.lang == "ru" else d_en
            card = tk.Frame(inner, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=8)
            card.pack(fill=tk.X, padx=10, pady=5)
            top = tk.Frame(card, bg=CARD)
            top.pack(fill=tk.X)
            tk.Label(top, text=f"// {title}", bg=CARD, fg=FG_BRIGHT, font=("Monospace", 10, "bold"), anchor="w").pack(side=tk.LEFT, fill=tk.X, expand=True)
            tk.Button(top, text=self.tr("to_input"), command=lambda c=cmds: self.load_template(c), bg=BTN, fg=INFO, relief=tk.FLAT, bd=0, padx=10, pady=2, font=("Monospace", 9, "bold"), cursor="hand2").pack(side=tk.RIGHT, padx=(6, 0))
            tk.Button(top, text=self.tr("run"), command=lambda c=cmds: self.run_template(c), bg=BTN_HOVER, fg="#d9ffe2", relief=tk.FLAT, bd=0, padx=10, pady=2, font=("Monospace", 9, "bold"), cursor="hand2").pack(side=tk.RIGHT)
            tk.Label(card, text=desc, bg=CARD, fg=FG, font=("Monospace", 9), anchor="w", justify=tk.LEFT, wraplength=760).pack(fill=tk.X, pady=(4, 2))
            tk.Label(card, text=" -> ".join(cmds), bg="#071009", fg="#9effb8", font=("Monospace", 9), anchor="w", padx=8, pady=4).pack(fill=tk.X)

    def toggle_lang(self) -> None:
        self.lang = "en" if self.lang == "ru" else "ru"
        save_lang(self.lang)
        self._build_ui()

    def switch_tab(self, tab: str) -> None:
        self.active_tab = tab
        if tab == "console":
            self.templates_view.pack_forget()
            self.console_view.pack(fill=tk.BOTH, expand=True)
            self.tab_console_btn.configure(bg=BTN_HOVER, fg=FG_BRIGHT)
            self.tab_tpl_btn.configure(bg=PANEL, fg=FG)
        else:
            self.console_view.pack_forget()
            self.templates_view.pack(fill=tk.BOTH, expand=True)
            self.tab_tpl_btn.configure(bg=BTN_HOVER, fg=FG_BRIGHT)
            self.tab_console_btn.configure(bg=PANEL, fg=FG)
        self.entry.focus_set()

    def load_template(self, cmds: list[str]) -> None:
        self.entry.delete(0, tk.END)
        self.entry.insert(0, " && ".join(cmds))
        self.switch_tab("console")

    def run_template(self, cmds: list[str]) -> None:
        self.switch_tab("console")
        for idx, cmd in enumerate(cmds):
            self.after(idx * 350, lambda c=cmd: self.send_cmd(c))

    def _bind_keys(self) -> None:
        self.bind("<Control-x>", lambda e: self.send_cmd("stop"))
        self.bind("<Control-l>", lambda e: self.clear_log())
        self.bind("<Control-r>", lambda e: self.connect_serial())
        self.bind("<Control-s>", lambda e: self.save_log())

    def check_update(self, silent: bool = False) -> None:
        def worker() -> None:
            if not silent:
                self.rx_queue.put((self.tr("upd_checking"), "info"))
            try:
                with urllib.request.urlopen(f"{RAW_BASE}/VERSION", timeout=6) as resp:
                    remote = resp.read().decode("utf-8").strip()
                if parse_ver(remote) <= parse_ver(APP_VERSION):
                    if not silent:
                        self.rx_queue.put((f"{self.tr('upd_latest')} ({APP_VERSION})", "info"))
                    return
                self.rx_queue.put((f"{self.tr('upd_found')} {remote}", "warn"))
                target = Path(__file__).resolve()
                with urllib.request.urlopen(f"{RAW_BASE}/ghostctl/v002_patch.py", timeout=10) as resp:
                    patch_code = resp.read().decode("utf-8")
                compile(patch_code, "v002_patch.py", "exec")
                patch_target = target.with_name("v002_patch.py")
                patch_tmp = patch_target.with_suffix(".py.tmp")
                patch_tmp.write_text(patch_code, encoding="utf-8")
                patch_tmp.replace(patch_target)
                with urllib.request.urlopen(f"{RAW_BASE}/ghostctl/gui.py", timeout=10) as resp:
                    new_code = resp.read().decode("utf-8")
                compile(new_code, "gui.py", "exec")
                tmp = target.with_suffix(".py.tmp")
                tmp.write_text(new_code, encoding="utf-8")
                tmp.replace(target)
                self.rx_queue.put((self.tr("upd_ok"), "bright"))
                self.after(500, lambda: os.execv(sys.executable, [sys.executable, str(target), *sys.argv[1:]]))
            except Exception as exc:
                if not silent:
                    self.rx_queue.put((f"{self.tr('upd_err')} {exc}", "err"))

        threading.Thread(target=worker, daemon=True).start()

    def copy_selection(self) -> str:
        try:
            text = self.log.get(tk.SEL_FIRST, tk.SEL_LAST)
        except tk.TclError:
            return "break"
        self.clipboard_clear()
        self.clipboard_append(text)
        return "break"

    def copy_all(self) -> None:
        self.clipboard_clear()
        self.clipboard_append("\n".join(self.session_lines))
        self.emit(self.tr("copied"), "info")

    def emit(self, text: str, tag: str = "normal") -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self.session_lines.append(f"[{ts}] {text}")
        self.log.configure(state=tk.NORMAL)
        self.log.insert(tk.END, f"{ts} ", "ts")
        self.log.insert(tk.END, text + "\n", tag)
        self.log.see(tk.END)
        self.log.configure(state=tk.DISABLED)

    def update_status(self) -> None:
        state = "ONLINE" if (self.ser and self.ser.is_open) else "OFFLINE"
        port_txt = self.active_port or "NO PORT"
        self.status_var.set(f"GHOSTCTL v{APP_VERSION}  |  ● {state}  |  {port_txt}  |  TX: {self.tx_cmds}  |  RX: {self.rx_bytes} B")
        self.after(400, self.update_status)

    def connect_serial(self) -> None:
        port = detect_port(self.requested_port)
        with self.lock:
            if self.ser and self.ser.is_open:
                try:
                    self.ser.close()
                except Exception:
                    pass
            self.ser = None
            self.active_port = port
            if not port:
                self.emit(self.tr("no_port"), "warn")
                return
            try:
                self.ser = serial.Serial(port, self.baud, timeout=0.15, write_timeout=1.0)
                self.ser.reset_input_buffer()
                self.emit(f"{self.tr('connected')} {port} @ {self.baud}", "bright")
            except Exception as exc:
                self.ser = None
                self.emit(f"{port}: {exc}", "err")

    def reader_loop(self) -> None:
        while not self.stop_evt.is_set():
            chunk = b""
            with self.lock:
                if self.ser and self.ser.is_open:
                    try:
                        chunk = self.ser.readline()
                    except Exception as exc:
                        self.rx_queue.put((f"link dropped: {exc}", "err"))
                        try:
                            self.ser.close()
                        except Exception:
                            pass
                        self.ser = None
            if chunk:
                self.rx_bytes += len(chunk)
                line = clean_line(chunk)
                if line:
                    self.rx_queue.put((line, "normal"))
            else:
                time.sleep(0.03)

    def drain_queue(self) -> None:
        while True:
            try:
                text, tag = self.rx_queue.get_nowait()
            except queue.Empty:
                break
            self.emit(text, tag)
        self.after(40, self.drain_queue)

    def send_cmd(self, cmd: str) -> None:
        parts = [p.strip() for p in cmd.split("&&") if p.strip()]
        if not parts:
            return
        if len(parts) > 1:
            for idx, part in enumerate(parts):
                self.after(idx * 350, lambda c=part: self.send_cmd(c))
            return
        cmd = parts[0]
        if not self.history or self.history[-1] != cmd:
            self.history.append(cmd)
        self.hist_idx = len(self.history)
        with self.lock:
            if not self.ser or not self.ser.is_open:
                self.emit(f"{self.tr('offline_cmd')} {cmd}", "err")
                return
            try:
                self.ser.write((cmd + "\r\n").encode("utf-8"))
                self.ser.flush()
                self.tx_cmds += 1
                self.emit(f"> {cmd}", "bright")
            except Exception as exc:
                self.emit(f"tx error: {exc}", "err")
        self.entry.focus_set()

    def _on_submit(self, event) -> None:
        val = self.entry.get()
        self.entry.delete(0, tk.END)
        self.send_cmd(val)

    def _hist_up(self, event) -> str:
        if self.history:
            self.hist_idx = max(0, self.hist_idx - 1)
            self.entry.delete(0, tk.END)
            self.entry.insert(0, self.history[self.hist_idx])
        return "break"

    def _hist_down(self, event) -> str:
        if self.history:
            self.hist_idx = min(len(self.history), self.hist_idx + 1)
            self.entry.delete(0, tk.END)
            if self.hist_idx < len(self.history):
                self.entry.insert(0, self.history[self.hist_idx])
        return "break"

    def clear_log(self) -> None:
        self.log.configure(state=tk.NORMAL)
        self.log.delete("1.0", tk.END)
        self.log.configure(state=tk.DISABLED)

    def save_log(self) -> None:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        out = LOG_DIR / f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        out.write_text("\n".join(self.session_lines) + "\n", encoding="utf-8")
        self.emit(f"{self.tr('dumped')} {out}", "info")

    def on_close(self) -> None:
        self.stop_evt.set()
        with self.lock:
            if self.ser and self.ser.is_open:
                self.ser.close()
        self.destroy()



import v002_patch
v002_patch.apply_patch(GhostCtlGUI, globals())

if __name__ == "__main__":
    GhostCtlGUI(port=sys.argv[1] if len(sys.argv) > 1 else None).mainloop()
