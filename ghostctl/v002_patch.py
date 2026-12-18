import re
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, ttk

PCAP_MAGICS = (b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d")

TREE_GROUPS = [
    ("CORE", [("chipinfo", "chipinfo"), ("devices", "devices"), ("version", "version"), ("status", "status"), ("ifconfig", "ifconfig"), ("settings list", "settings list"), ("STOP ALL", "stop"), ("reboot", "reboot")]),
    ("Wi-Fi", [("scanap", "scanap"), ("scanall", "scanall"), ("scansta", "scansta"), ("stopscan", "stopscan"), ("list -a", "list -a"), ("list -s", "list -s"), ("select -a ...", "select -a "), ("select -s ...", "select -s "), ("trackap", "trackap"), ("tracksta", "tracksta"), ("wpa3check", "wpa3check"), ("congestion", "congestion"), ("hop", "hop"), ("hop 1,6,11", "hop 1,6,11"), ("hop all", "hop all"), ("listenprobes", "listenprobes"), ("listenprobes stop", "listenprobes stop"), ("setcountry 01", "setcountry 01"), ("setcountry US", "setcountry US"), ("connect ...", "connect "), ("autoreconnect on", "autoreconnect on"), ("autoreconnect off", "autoreconnect off"), ("apcred -r", "apcred -r"), ("wdstream status", "wdstream status")]),
    ("BLE", [("blescan -adv", "blescan -adv"), ("listadv", "listadv"), ("blescan -g", "blescan -g"), ("blescan -a", "blescan -a"), ("list -airtags", "list -airtags"), ("select -airtag ...", "select -airtag "), ("blescan -ds", "blescan -ds"), ("blescan -f", "blescan -f"), ("blescan -r", "blescan -r"), ("blescan -oui ...", "blescan -oui "), ("blescan -vendor ...", "blescan -vendor "), ("blescan -s", "blescan -s"), ("bledetect", "bledetect"), ("bledetect -l", "bledetect -l"), ("bledetect -i", "bledetect -i"), ("bledetect -t ...", "bledetect -t "), ("bledetect -u", "bledetect -u"), ("bledetect -s", "bledetect -s"), ("bledetect -c", "bledetect -c"), ("dualwd start", "dualwd start"), ("dualwd -s", "dualwd -s"), ("blewardriving", "blewardriving"), ("blewardriving -s", "blewardriving -s")]),
    ("Capture", [("BLE PCAP -> PC", "PCAP_BLE"), ("WiFi PCAP -> PC", "PCAP_WIFI"), ("STOP PCAP -> PC", "PCAP_STOP"), ("capture -list", "capture -list"), ("capture -export ...", "capture -export "), ("capture -ble", "capture -ble"), ("capture -probe", "capture -probe"), ("capture -beacon", "capture -beacon"), ("capture -deauth", "capture -deauth"), ("capture -eapol", "capture -eapol"), ("capture -wps", "capture -wps"), ("capture -skimmer", "capture -skimmer"), ("capture -stop", "capture -stop")]),
    ("Chameleon", [("chameleon connect", "chameleon connect"), ("chameleon status", "chameleon status"), ("chameleon scanhf", "chameleon scanhf"), ("chameleon scanlf", "chameleon scanlf"), ("chameleon battery", "chameleon battery"), ("chameleon reader", "chameleon reader"), ("chameleon emulator", "chameleon emulator"), ("chameleon disconnect", "chameleon disconnect")]),
    ("Comm", [("commdiscovery", "commdiscovery"), ("commstatus", "commstatus"), ("commconnect ...", "commconnect "), ("commsend ...", "commsend "), ("commdisconnect", "commdisconnect"), ("commsetpins ...", "commsetpins "), ("glbench status", "glbench status"), ("blebridge status", "blebridge status"), ("blebridge start", "blebridge start"), ("blebridge stop", "blebridge stop")]),
    ("SD Card", [("sd status", "sd status"), ("sd list", "sd list"), ("sd tree", "sd tree"), ("sd info ...", "sd info "), ("sd size ...", "sd size "), ("sd_config", "sd_config"), ("sd_save_config", "sd_save_config")]),
    ("LED & RGB", [("rgbmode rainbow", "rgbmode rainbow"), ("rgbmode off", "rgbmode off"), ("getneopixelbrightness", "getneopixelbrightness"), ("setneopixelbrightness ...", "setneopixelbrightness "), ("setrgbcount ...", "setrgbcount "), ("setrgbpins ...", "setrgbpins ")]),
    ("GPS", [("gpsinfo", "gpsinfo"), ("gpsinfo -s", "gpsinfo -s"), ("gpspin ...", "gpspin "), ("gpsbaud auto", "gpsbaud auto"), ("startwd", "startwd"), ("startwd -s", "startwd -s")]),
    ("Shell", [("whoami", "whoami"), ("uuid", "uuid"), ("macaddr", "macaddr"), ("uptime", "uptime"), ("date", "date"), ("ps", "ps"), ("top", "top"), ("df", "df"), ("ping ...", "ping "), ("history", "history"), ("env", "env"), ("watch stop", "watch stop")]),
    ("Misc / LAN", [("pineap", "pineap"), ("pineap -s", "pineap -s"), ("flockscan", "flockscan"), ("flocklist", "flocklist"), ("flockstop", "flockstop"), ("scanarp", "scanarp"), ("scanports local", "scanports local"), ("scanssh ...", "scanssh "), ("netbiosscan ...", "netbiosscan "), ("httpbannerscan ...", "httpbannerscan "), ("snmpprobe ...", "snmpprobe "), ("mdnssniff all", "mdnssniff all"), ("mdnssniff stop", "mdnssniff stop"), ("privacy status", "privacy status"), ("webauth status", "webauth status"), ("coredump", "coredump"), ("loglevel info", "loglevel info")]),
    ("Portal", [("listportals", "listportals"), ("startportal default", "startportal default"), ("stopportal", "stopportal")]),
    ("Cast / Print", [("dialconnect", "dialconnect"), ("powerprinter ...", "powerprinter "), ("wol ...", "wol "), ("govee scan", "govee scan")]),
    ("Beacon", [("beaconshow", "beaconshow"), ("beaconadd ...", "beaconadd "), ("beaconremove ...", "beaconremove "), ("beaconclear", "beaconclear"), ("beaconspamlist", "beaconspamlist"), ("stopspam", "stopspam")]),
    ("Attack", [("attack -d", "attack -d"), ("stopdeauth", "stopdeauth"), ("dhcpstarve display", "dhcpstarve display"), ("dhcpstarve stop", "dhcpstarve stop"), ("saefloodhelp", "saefloodhelp"), ("stopsaeflood", "stopsaeflood")]),
]

def apply_patch(cls, ns):
    cap_dir = ns["DATA_DIR"] / "captures"
    clean_line = ns["clean_line"]
    orig_init = getattr(cls, "__init__")
    orig_send = cls.send_cmd
    orig_build = cls._build_ui

    def new_init(self, *args, **kwargs):
        self.pcap_file = None
        self.pcap_path = None
        self.pcap_bytes = 0
        self.pcap_started = False
        self.pcap_prebuf = bytearray()
        self.pcap_mode = False
        orig_init(self, *args, **kwargs)

    def start_pcap(self, kind):
        cap_dir.mkdir(parents=True, exist_ok=True)
        name = f"{kind}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pcap"
        chosen = filedialog.asksaveasfilename(parent=self, title=f"Save {kind.upper()} PCAP", initialdir=str(cap_dir), initialfile=name, defaultextension=".pcap")
        target = Path(chosen) if chosen else (cap_dir / name)
        stop_pcap(self, send_stop=False)
        self.pcap_path = target
        self.pcap_file = open(target, "wb")
        self.pcap_bytes = 0
        self.pcap_started = False
        self.pcap_prebuf = bytearray()
        self.pcap_mode = True
        self.emit(f"PCAP -> {target}", "info")
        self._send_serial_raw("capture -wiresharkble" if kind == "ble" else "capture -wireshark")

    def stop_pcap(self, send_stop=True):
        was_open = self.pcap_file is not None or self.pcap_mode
        if send_stop:
            self._send_serial_raw("capture -stop")
        if self.pcap_file is not None:
            self.pcap_file.close()
        saved, count = self.pcap_path, self.pcap_bytes
        self.pcap_file = None
        self.pcap_path = None
        self.pcap_started = False
        self.pcap_prebuf = bytearray()
        self.pcap_mode = False
        if was_open and saved is not None:
            self.emit(f"PCAP saved ({count} B) -> {saved}", "info")

    def consume_pcap(self, data):
        if self.pcap_file is None:
            cap_dir.mkdir(parents=True, exist_ok=True)
            auto_p = cap_dir / f"stream_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pcap"
            self.pcap_path = auto_p
            self.pcap_file = open(auto_p, "wb")
            self.pcap_bytes = 0
            self.pcap_started = False
            self.pcap_prebuf = bytearray()
            self.pcap_mode = True
            self.rx_queue.put((f"PCAP auto -> {auto_p}", "info"))
        if not self.pcap_started:
            self.pcap_prebuf.extend(data)
            hits = [self.pcap_prebuf.find(m) for m in PCAP_MAGICS if self.pcap_prebuf.find(m) != -1]
            if not hits:
                if len(self.pcap_prebuf) > 4096:
                    del self.pcap_prebuf[:-64]
                return
            payload = bytes(self.pcap_prebuf[min(hits):])
            self.pcap_prebuf.clear()
            self.pcap_started = True
        else:
            payload = data
        self.pcap_file.write(payload)
        self.pcap_bytes += len(payload)

    def new_reader(self):
        while not self.stop_evt.is_set():
            chunk = b""
            with self.lock:
                if self.ser and self.ser.is_open:
                    try:
                        n = self.ser.in_waiting
                        chunk = self.ser.read(n if n > 0 else 1) if self.pcap_mode else self.ser.readline()
                    except Exception as exc:
                        self.rx_queue.put((f"link dropped: {exc}", "err"))
                        self.ser = None
            if not chunk:
                time.sleep(0.02)
                continue
            self.rx_bytes += len(chunk)
            if self.pcap_mode or any(m in chunk for m in PCAP_MAGICS):
                consume_pcap(self, chunk)
                continue
            line = clean_line(chunk)
            if line:
                if getattr(self, "capture_buf", None) is not None:
                    self.capture_buf.append(line)
                self.rx_queue.put((line, "normal"))

    def new_send(self, cmd):
        low = cmd.strip().lower()
        if low == "capture -wiresharkble":
            start_pcap(self, "ble")
            return
        if low.startswith("capture -wireshark"):
            start_pcap(self, "wifi")
            return
        if low in ("capture -stop", "stop") and self.pcap_mode:
            stop_pcap(self, send_stop=False)
        orig_send(self, cmd)

    def new_build(self):
        orig_build(self)
        st = ttk.Style(self)
        st.theme_use("clam")
        st.layout("Treeview.Item", [
            ("Treeitem.padding", {"sticky": "nswe", "children": [
                ("Treeitem.focus", {"sticky": "nswe", "children": [
                    ("Treeitem.text", {"sticky": "nswe"}),
                ]}),
            ]}),
        ])
        st.configure("G.Treeview", background=ns["PANEL"], fieldbackground=ns["PANEL"], foreground=ns["FG"], borderwidth=0, rowheight=22, font=("Monospace", 9))
        st.map("G.Treeview", background=[("selected", ns["BTN_HOVER"])], foreground=[("selected", "#e6ffec")])
        sidebar = next((s for c in self.winfo_children() if isinstance(c, tk.Frame) for s in c.winfo_children() if isinstance(s, tk.Frame) and int(s.cget("width") or 0) >= 180), None)
        if not sidebar:
            return
        for w in sidebar.winfo_children():
            w.destroy()
        sidebar.configure(width=245)
        tree = ttk.Treeview(sidebar, style="G.Treeview", show="tree", selectmode="browse")
        sb = tk.Scrollbar(sidebar, orient=tk.VERTICAL, command=tree.yview, bg=ns["PANEL"], troughcolor=ns["BG"], relief=tk.FLAT)
        tree.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tmap = {}
        for i, (cat, items) in enumerate(TREE_GROUPS):
            is_open = i < 3
            cid = tree.insert("", tk.END, text=f"{'▾' if is_open else '▸'} {cat}", open=is_open)
            tmap[cid] = ("cat", cat)
            for lbl, cmd in items:
                tmap[tree.insert(cid, tk.END, text=f"  {lbl}")] = ("cmd", cmd)

        def on_click(ev):
            iid = tree.identify_row(ev.y)
            info = tmap.get(iid)
            if not info:
                return "break"
            kind, val = info
            if kind == "cat":
                op = not bool(tree.item(iid, "open"))
                tree.item(iid, open=op, text=f"{'▾' if op else '▸'} {val}")
            elif val == "PCAP_BLE":
                start_pcap(self, "ble")
            elif val == "PCAP_WIFI":
                start_pcap(self, "wifi")
            elif val == "PCAP_STOP":
                stop_pcap(self, send_stop=True)
            elif val.endswith(" "):
                self.entry.delete(0, tk.END)
                self.entry.insert(0, val)
                self.entry.icursor(tk.END)
                self.entry.focus_set()
            else:
                self.send_cmd(val)
            return "break"

        tree.bind("<Button-1>", on_click)

    setattr(cls, "__init__", new_init)
    cls.reader_loop = new_reader
    cls.send_cmd = new_send
    cls._build_ui = new_build
