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

APP_VERSION = "1.1.0"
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
        "Урок 1. Профиль железа и памяти",
        "Lab 1. Hardware & memory profile",
        "Зачем: понять объём Flash/PSRAM и частоту CPU перед сниффингом. Что смотреть: свободный heap и наличие PSRAM — при нехватке памяти длинный захват режет буфер.",
        "Why: inspect Flash/PSRAM and CPU clock before sniffing. Watch: free heap and PSRAM — low memory truncates long capture buffers.",
        ["chipinfo"],
    ),
    (
        "Урок 2. Регуляторная сетка каналов 2.4 ГГц",
        "Lab 2. 2.4 GHz regulatory channel plan",
        "Зачем: код страны задаёт разрешённые каналы (1–11 в US, 1–13 в RU, 1–14 в JP). Сравни поведение сканера в 01 и RU; настройка сбрасывается после reboot.",
        "Why: country code sets legal channels (1-11 US, 1-13 RU, 1-14 JP). Compare scan behavior between 01 and RU; resets on reboot.",
        ["setcountry RU"],
    ),
    (
        "Урок 3. Пассивный обзор точек доступа (Beacon)",
        "Lab 3. Passive AP discovery (Beacons)",
        "Зачем: роутеры регулярно шлют beacon-кадры со своим SSID, BSSID, каналом и типом защиты. Дай scanap поработать 10–15 сек, останови (Ctrl+X) и открой list -a.",
        "Why: APs broadcast beacon frames carrying SSID, BSSID, channel and security. Let scanap run 10-15s, stop (Ctrl+X), then inspect list -a.",
        ["scanap"],
    ),
    (
        "Урок 4. Разбор таблицы AP и индексов",
        "Lab 4. Reading the AP table & indices",
        "Зачем: GhostESP хранит найденные точки в памяти под номерами. Сопоставь BSSID (первые 3 байта — OUI производителя), канал (1/6/11 не перекрываются) и RSSI (чем ближе к 0, тем сильнее сигнал).",
        "Why: GhostESP indexes discovered APs in RAM. Check BSSID (first 3 bytes = vendor OUI), channel (1/6/11 non-overlapping), and RSSI (closer to 0 = stronger).",
        ["list -a"],
    ),
    (
        "Урок 5. Радар затухания RSSI на своём роутере",
        "Lab 5. RSSI attenuation lab on your AP",
        "Зачем: увидеть вживую, как стены и расстояние гасят 2.4 ГГц (потеря ~6 дБ примерно вдвое снижает уровень по полю). Замени 0 на индекс своей точки из list -a.",
        "Why: observe how walls and distance attenuate 2.4 GHz. Replace 0 with your own AP index from list -a and walk between rooms.",
        ["select -a 0", "trackap"],
    ),
    (
        "Урок 6. Клиентские устройства (Stations)",
        "Lab 6. Client station mapping",
        "Зачем: отличить инфраструктуру (AP) от клиентских устройств (телефоны, ноутбуки, IoT). Запусти scansta на 15–20 сек, останови (Ctrl+X), затем посмотри list -s.",
        "Why: separate infrastructure (APs) from client radios (phones, laptops, IoT). Run scansta for 15-20s, stop (Ctrl+X), then check list -s.",
        ["scansta"],
    ),
    (
        "Урок 7. Сравнение MAC и рандомизации в list -s",
        "Lab 7. Real vs randomized MACs in list -s",
        "Зачем: у локально администрируемых (рандомизированных) MAC второй hex-символ первого байта — 2, 6, A или E (например x2:xx:...). Сверь свои устройства в таблице.",
        "Why: locally administered (randomized) MACs have 2, 6, A, or E as the second hex nibble (x2:xx:...). Compare your own devices in the table.",
        ["list -s"],
    ),
    (
        "Урок 8. Как устройства ищут сети (Probe Request)",
        "Lab 8. Active scanning (Probe Requests)",
        "Зачем: без привязки к каналу плата прыгает по сетке (channel hopping) и ловит запросы клиентов. Выключи/включи Wi-Fi на своём телефоне и смотри поток; стоп: listenprobes stop.",
        "Why: without a channel argument the radio hops across channels catching client probes. Toggle Wi-Fi on your phone and watch; stop with listenprobes stop.",
        ["listenprobes"],
    ),
    (
        "Урок 9. Фиксация на одном канале vs hopping",
        "Lab 9. Fixed channel vs channel hopping",
        "Зачем: при прыжках по каналам часть коротких кадров теряется. Зафиксируй канал своего роутера (например 6) и сравни плотность событий с уроком 8; стоп: listenprobes stop.",
        "Why: channel hopping misses short frames on other channels. Pin your router channel (e.g. 6) and compare packet density with Lab 8; stop with listenprobes stop.",
        ["listenprobes 6"],
    ),
    (
        "Урок 10. Чистое завершение и сброс состояния",
        "Lab 10. Clean stop & state reset",
        "Зачем: убедиться, что фоновые снифферы не держат радиомодуль занятым перед следующим экспериментом. Останавливает задачи и выключает listenprobes.",
        "Why: ensure background tasks release the radio before the next experiment. Halts active tasks and disables listenprobes.",
        ["stop", "listenprobes stop"],
    ),
    (
        "Урок 11. Перегруженность каналов 2.4 ГГц",
        "Lab 11. 2.4 GHz channel congestion",
        "Цель: оценить взаимные помехи вокруг. Посчитай в list -a точки на непересекающихся каналах 1, 6, 11 и на промежуточных (2–5, 7–10), которые перекрывают сразу два соседних канала.",
        "Goal: inspect local interference. Count APs in list -a on non-overlapping channels 1, 6, 11 versus overlapping ones (2-5, 7-10) that spill into neighbors.",
        ["list -a"],
    ),
    (
        "Урок 12. Скрытые сети (Hidden SSID)",
        "Lab 12. Hidden SSID discovery",
        "Цель: увидеть, почему скрытый SSID не прячет сеть. Найди точку с пустым именем в list -a, подставь её канал вместо 6 и подключи к ней свой телефон — имя проявится в probe-обмене. Стоп: listenprobes stop.",
        "Goal: see why hiding an SSID does not hide the network. Find a blank SSID in list -a, replace 6 with its channel, and reconnect your phone to watch the probe exchange. Stop: listenprobes stop.",
        ["listenprobes 6"],
    ),
    (
        "Урок 13. Карта затухания по комнатам",
        "Lab 13. Room-by-room attenuation map",
        "Цель: измерить реальные потери сигнала. Подставь индекс своего роутера вместо 0 и запиши RSSI в прямой видимости, через одну стену и через две (каждые ~6 дБ — двукратное падение уровня). Стоп: Ctrl+X.",
        "Goal: measure real path loss. Replace 0 with your router index and note RSSI in line of sight, behind one wall, and behind two walls (~6 dB halves field strength). Stop: Ctrl+X.",
        ["select -a 0", "trackap"],
    ),
    (
        "Урок 14. Поведение телефона при поиске сетей",
        "Lab 14. Phone active-scan behavior",
        "Цель: сравнить активность клиентского Wi-Fi. Наблюдай частоту кадров при погашенном экране, при открытом меню Wi-Fi и сразу после выхода из авиарежима. Стоп: listenprobes stop.",
        "Goal: compare client scan rate. Watch probe frequency with screen off, inside the Wi-Fi settings menu, and right after leaving airplane mode. Stop: listenprobes stop.",
        ["listenprobes"],
    ),
    (
        "Урок 15. Расход heap до и после скана",
        "Lab 15. Heap usage before & after scan",
        "Цель: проверить запас памяти и стабильность питания. Сними chipinfo, дай scanap поработать 30–60 секунд, останови (Ctrl+X) и снова выполни chipinfo для сравнения свободного heap.",
        "Goal: check memory headroom and power stability. Run chipinfo, let scanap run for 30-60s, stop (Ctrl+X), and run chipinfo again to compare free heap.",
        ["chipinfo", "scanap"],
    ),
    (
        "Урок 16. Смена параметров SoftAP и сброс",
        "Lab 16. SoftAP credentials & reset",
        "Цель: проверить смену имени и пароля тестовой точки GhostNet (пароль от 8 символов), убедиться, что новое имя появилось в эфире, и вернуть заводские значения командой apcred -r.",
        "Goal: test changing GhostNet SoftAP SSID and password (min 8 chars), verify the new name appears on air, then restore defaults with apcred -r.",
        ["apcred TestLab 12345678", "apcred -r"],
    ),
    (
        "Урок 17. Базовый безопасный план каналов 01",
        "Lab 17. World-safe channel plan (01)",
        "Цель: перевести плату в нейтральный план 01 (каналы 1–11 активны, 12–14 ограничены) и сравнить с RU из урока 2, какие соседние точки перестают быть видны.",
        "Goal: switch the board to the world-safe 01 plan (channels 1-11 active, 12-14 restricted) and compare visible APs against RU from Lab 2.",
        ["setcountry 01", "scanap"],
    ),
    (
        "Урок 18. План каналов US (1–11)",
        "Lab 18. US channel plan (1-11)",
        "Цель: проверить работу приёмника в американской сетке FCC (1–11) и убедиться, что роутеры на 12–13 каналах не попадают в активный обход.",
        "Goal: test receiver behavior under the FCC channel plan (1-11) and verify whether APs on channels 12-13 disappear from active scans.",
        ["setcountry US", "scanap"],
    ),
    (
        "Урок 19. Трекинг RSSI клиентского устройства",
        "Lab 19. Client station RSSI tracking",
        "Цель: увидеть колебания сигнала от телефона (он слабее роутера и сильнее зависит от хвата рукой). Замени 0 на индекс своего устройства из list -s; стоп: Ctrl+X.",
        "Goal: observe signal swings from a phone (lower TX power than a router and sensitive to hand grip). Replace 0 with your device index from list -s; stop: Ctrl+X.",
        ["select -s 0", "tracksta"],
    ),
    (
        "Урок 20. Автопереподключение станции (ON)",
        "Lab 20. Station auto-reconnect ON",
        "Цель: проверить восстановление связи после краткой перезагрузки роутера — при autoreconnect on клиентская часть платы сама возвращается в сеть.",
        "Goal: test link recovery after a brief router restart — with autoreconnect on the board station interface rejoins automatically.",
        ["autoreconnect on"],
    ),
    (
        "Урок 21. Автопереподключение станции (OFF)",
        "Lab 21. Station auto-reconnect OFF",
        "Цель: сравнить поведение с уроком 20 — при autoreconnect off после обрыва плата остаётся отключённой, чтобы не засорять эфир повторными попытками.",
        "Goal: compare against Lab 20 — with autoreconnect off the board stays disconnected after link loss instead of retrying on air.",
        ["autoreconnect off"],
    ),
    (
        "Урок 22. Диагностика моста BLE Bridge",
        "Lab 22. BLE Bridge status check",
        "Цель: проверить, активен ли встроенный Bluetooth LE мост на голой ESP32-S3 и свободна ли подсистема BLE перед тестами.",
        "Goal: check whether the built-in Bluetooth LE bridge is active on the bare ESP32-S3 and confirm the BLE subsystem is idle.",
        ["blebridge status"],
    ),
    (
        "Урок 23. Контроль Probe на канале 1 против 11",
        "Lab 23. Probe traffic on ch 1 vs ch 11",
        "Цель: сравнить плотность клиентских запросов на противоположных краях диапазона 2.4 ГГц (сначала канал 1, затем замени 1 на 11). Стоп: listenprobes stop.",
        "Goal: compare client probe density at opposite ends of 2.4 GHz (channel 1 first, then replace 1 with 11). Stop: listenprobes stop.",
        ["listenprobes 1"],
    ),
    (
        "Урок 24. Полная перезагрузка и проверка сброса",
        "Lab 24. Cold reboot & state verification",
        "Цель: убедиться, что временные настройки (например setcountry RU) сбросились после перезагрузки. После reboot нажми Ctrl+R для переподключения порта и сверь chipinfo.",
        "Goal: confirm temporary settings (such as setcountry RU) reset after reboot. Press Ctrl+R to reopen the serial port and verify with chipinfo.",
        ["reboot"],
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
                with urllib.request.urlopen(f"{RAW_BASE}/ghostctl/gui.py", timeout=10) as resp:
                    new_code = resp.read().decode("utf-8")
                compile(new_code, "gui.py", "exec")
                target = Path(__file__).resolve()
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


if __name__ == "__main__":
    GhostCtlGUI(port=sys.argv[1] if len(sys.argv) > 1 else None).mainloop()
