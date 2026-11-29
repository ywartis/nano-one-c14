#!/usr/bin/env python3
"""Mostek Compit C14 -> MQTT (odczyt). Ramka 30 B, f[29]=0x23, suma mod 128 (K=0x23)."""
import json, os, sys, time

def temp(h, l): return round((h * 128 + (l % 128) - 2000) / 10, 1)
def chk_ok(f): return f[2] == (f[0] + f[1] + sum(f[3:29]) + 0x23) & 0x7F

DNI = ["Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela"]

def tryb(v):   # CMD f[27]: 0..3 = ręczny (bieg = 3-v), 4 harm. tyg., 5 święto, 6 poza domem
    return "Ręczny" if v <= 3 else {4: "Harmonogram", 5: "Święto", 6: "Poza domem"}.get(v, f"? {v}")

# Sterowanie trybem/biegiem: rejestr 0x006C Nano One (wartości jak f[27] panelu). Potwierdzone zapisem: 1, 2, 5.
# Wartości 0, 3, 4, 6 potwierdzone zapisem 2026-11-29 (0 = bieg 3, 3 = stop, 4 = harmonogram, 6 = poza domem).
MODE_REG = 0x006C
MODE_SET = {"Stop": 3, "Bieg 1": 2, "Bieg 2": 1, "Bieg 3": 0, "Harmonogram": 4, "Święto": 5, "Poza domem": 6}
MODE_STATE = {v: k for k, v in MODE_SET.items()}
# Wydajność stref (Menu -> Wydajność wentylacji): 0x6F komfort, 0x70 eko, 0x71 poza domem/urlop. 0 = STOP, 1-3 = bieg.
# Potwierdzone odczytem po zmianie na panelu (komfort 2->3->STOP) i zapisem 0x6F=2.
BYPASS_REG = 0x0072   # tryb bypassu: 0 zamknięty, 1 automatyczny, 2 otwarty (potwierdzone 2026-11-29)
BYPASS_SET = {"Zamknięty": 0, "Automatyczny": 1, "Otwarty": 2}
BYPASS_STATE = {v: k for k, v in BYPASS_SET.items()}
BYPASS_T_REG = 0x0156   # próg T zewn. pracy bypassu, °C (10→11 potwierdzone zapisem 2026-11-29); dozwolone 5-20
ALLOW_WRITE = os.environ.get("ALLOW_WRITE", "false").lower() == "true"   # bez tego add-on tylko czyta
SKIP_COMPAT = os.environ.get("SKIP_COMPAT_CHECK", "false").lower() == "true"   # tylko dla osób, które same zweryfikowały swój sprzęt
FILTER_REG = 0x0351   # dni od wymiany filtra (potwierdzone zapisem 2026-11-29); interwał trzyma panel, nie ma go w rejestrach
FILTER_INTERVAL = int(os.environ.get("FILTER_INTERVAL", "30") or 30)
ZONES = {"komfort": (0x006F, "Wydajność strefy komfort"), "eko": (0x0070, "Wydajność strefy eko"),
         "poza_domem": (0x0071, "Wydajność strefy poza domem / urlop")}
ZONE_SET = {"STOP": 0, "Bieg 1": 1, "Bieg 2": 2, "Bieg 3": 3}
ZONE_STATE = {v: k for k, v in ZONE_SET.items()}

def sprawnosc(f):
    """Chwilowa sprawność odzysku [%]: (Tnawiew-Tczerpni)/(Twywiew-Tczerpni).
    Tylko gdy pracują oba wentylatory, bypass zamknięty i różnica temp. > 8 K (T4 ma krok 1 °C)."""
    c, n, w = temp(f[10], f[11]), temp(f[12], f[13]), f[17] - 40
    if f[27] != 3 or f[28] & 0x20 or (w - c) <= 8: return None
    eta = (n - c) / (w - c) * 100
    return round(eta, 1) if 0 <= eta <= 100 else None

def decode(f):
    if f[0] == 0xE3 and f[1] == 0x44 and f[3] == 0x29 and f[4] == 0x39:
        # nastawy wydajności wentylatorów (potwierdzone z menu serwisowego)
        # rejestry 141..148; układ wg zapisów zweryfikowanych w esphome-awenta-auros:
        # wywiew = f[20..22] (+ f[14] wietrzenie), nawiew = f[23..25] (+ f[15] wietrzenie)
        return {"wywiew_b1": f[20], "wywiew_b2": f[21], "wywiew_b3": f[22],
                "nawiew_b1": f[23], "nawiew_b2": f[24], "nawiew_b3": f[25],
                "wywiew_wietrz": f[14], "nawiew_wietrz": f[15],
                # nastawy serwisowe: dopasowane jednoznacznie do menu serwisowego (+20, krok 0,5 dla histerezy)
                "set_t_nawiewu_max": f[8] - 20, "set_t_nawiewu_min": f[19] - 20,
                "set_hist_rozm": (f[13] - 20) * 0.5, "set_t_rozm": f[16] - 20,
                "set_wybieg": f[17]}   # wybieg wentylatorów [s], surowo (potwierdzone zmianą 20->21)
    if f[0] != 0xE4 or f[1] != 0x21: return None
    if f[3] == 0x63:
        return {"bieg": f[8] - 0x10, "t_czerpni": temp(f[10], f[11]),
                "t_nawiewu": temp(f[12], f[13]), "t_wyrzut": f[16] - 40, "t_wywiew": f[17] - 40,
                "t_zadana": temp(f[18], f[19]),
                "nawiew_pct": f[25], "wyciag_pct": f[26],
                "bypass": "ON" if f[28] & 0x20 else "OFF",
                "aero_f22": f[22], "aero_f27": f[27],
                # wg aero-c14 (Nano Color 2); u nas niepotwierdzone, bo nie testowano wietrzenia/GWC:
                "ao3_pct": f[22],                                   # f[22] jako procent wyjścia AO3 (0/30/60/90)
                "wietrzenie_aero": "ON" if f[27] & 8 else "OFF",    # AERO f[27] bit 3 = wietrzenie (boost) aktywne
                "gwc": "ON" if f[28] & 0x04 else "OFF",             # AERO f[28] bit 2 = GWC aktywne
                "stan_pracy": {0: "Stop", 1: "Rozbieg/wybieg", 3: "Praca"}.get(f[27], f"? {f[27]}"),
                **({"sprawnosc": e} if (e := sprawnosc(f)) is not None else {}),
                "raw_aero": " ".join("%02x" % x for x in f[4:29])}
    if f[3] == 0x29:
        return {"t_pomieszczenia": temp(f[12], f[13]), "t_zadana": temp(f[14], f[15]),
                "bieg_panel": (f[28] >> 1) & 3, "tryb": tryb(f[27] & 7),   # bit 3 (0x08) widziany przy edycji: osobno
                **({"tryb_wybor": MODE_STATE[f[27] & 7]} if (f[27] & 7) in MODE_STATE else {}),
                "panel_f27_b3": "ON" if f[27] & 8 else "OFF",
                "wietrzenie_panel": "ON" if f[27] & 0x20 else "OFF",         # wg aero-c14: Nano żąda wietrzenia
                **({"wilgotnosc_panel": f[23]} if f[23] <= 100 else {}),     # wg aero-c14: f[23] = wilgotność [%]; u nas stale 50
                "urlop": "OFF" if f[28] & 1 else "ON",   # urlop = bit 0 komendy panelu wyzerowany
                "czas_panelu": f"{f[8]:02d}:{f[9]:02d}",
                "dzien_tyg": DNI[f[7]] if f[7] < 7 else f"? {f[7]}",
                "raw_panel": " ".join("%02x" % x for x in f[4:29])}
    return None

CMDS = {0x21, 0x44, 0x56, 0x52, 0x72, 0x57, 0x77, 0x54, 0x74}   # ! D V R r W w T t
ADDRS = {0x29, 0x63, 0x70, 0x71}                                  # NANO, AERO, iNext, PC

class RxWatch:
    """Wykrywa ciszę na łączu: magistrala C14 nadaje co kilka sekund, więc brak bajtów przez `limit` s
    oznacza odłączony adapter USB albo zawieszone połączenie TCP (bez błędu portu)."""
    def __init__(self, limit=120.0): self.limit = limit; self.last = time.monotonic()
    def stale(self, data, now=None):
        now = time.monotonic() if now is None else now
        if data: self.last = now; return False
        if now - self.last > self.limit: self.last = now; return True
        return False

class Parser:
    def __init__(self): self.buf = bytearray()
    def feed(self, data):
        self.buf += data
        while len(self.buf) >= 30:
            f = self.buf[:30]
            if f[0] & 0x80 and f[1] in CMDS and f[3] in ADDRS and f[29] == 0x23 and chk_ok(f):
                del self.buf[:30]; yield bytes(f)
            else:
                del self.buf[0]          # resynchronizacja bajt po bajcie

# --- Rejestrator zmian: zapisuje każdą zmianę bajtów w ramce danego typu (poza "szumem") ---
NOISE = {  # indeksy pomijane przy porównaniu (zawsze też f[2], suma)
    "AERO": {10, 11, 12, 13, 16, 17},          # temperatury czerpni, nawiewu, wyrzutu, wywiewu
    "PANEL": {8, 9, 12, 13, 25, 26},           # czas, temp. pomieszczenia, rotator daty
}

def frame_type(f):
    if f[0] == 0xE4 and f[3] == 0x63: return "AERO"
    if f[0] == 0xE4 and f[3] == 0x29: return "PANEL"
    if f[0] == 0xE3 and f[1] == 0x44: return f"E3-{f[4]:02x}"
    return f"{f[0]:02x}/{f[1]:02x}-{f[3]:02x}"

class Recorder:
    """feed(ramka) -> lista zdarzeń: pierwsze wystąpienie typu ('start') lub zmiana bajtów."""
    def __init__(self): self.last = {}
    def feed(self, f):
        if f[0] == 0xF0 and f[1] in (0x72, 0x74, 0x77): return []   # odpowiedzi na nasze zapytania/zapisy: nie są zmianami magistrali
        t = frame_type(f)
        mask = {2} | NOISE.get(t, set())
        if t.startswith("E3-"): mask.add(28)               # licznik 0..2
        prev = self.last.get(t); self.last[t] = bytes(f)
        hx = " ".join("%02x" % x for x in f)
        if prev is None: return [{"typ": t, "start": True, "hex": hx}]
        zm = [{"f": i, "z": "%02x" % prev[i], "na": "%02x" % f[i]}
              for i in range(1, 29) if i not in mask and prev[i] != f[i]]
        return [{"typ": t, "zmiany": zm, "hex": hx}] if zm else []

class ChangeLog:
    MAX = 5_000_000
    def __init__(self, path, enabled=True):
        self.path, self.enabled = path, enabled
    def write(self, ev):
        if not self.enabled: return
        try:
            if os.path.exists(self.path) and os.path.getsize(self.path) > self.MAX:
                os.replace(self.path, self.path + ".1")
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
        except OSError as e:
            print(f"Rejestrator zmian wyłączony ({e})", flush=True); self.enabled = False

SENSORS = {  # klucz: (nazwa, jednostka, device_class, ikona)
    "bieg": ("Bieg", None, None, "mdi:fan"),
    "t_czerpni": ("Temperatura czerpni", "°C", "temperature", None),
    "t_nawiewu": ("Temperatura nawiewu", "°C", "temperature", None),
    "t_wyrzut": ("Temperatura wyrzutu", "°C", "temperature", None),
    "t_wywiew": ("Temperatura wywiewu", "°C", "temperature", None),
    "t_zadana": ("Temperatura zadana", "°C", "temperature", None),
    "t_pomieszczenia": ("Temperatura pomieszczenia", "°C", "temperature", None),
    "tryb": ("Tryb wentylacji", None, None, "mdi:calendar-clock"),
    "bypass": ("Bypass", None, "opening", None),
    "urlop": ("Urlop", None, None, "mdi:beach"),
    "stan_pracy": ("Stan pracy", None, None, "mdi:fan-clock"),
    "sprawnosc": ("Sprawność odzysku ciepła", "%", None, "mdi:percent"),
    "nawiew_pct": ("Nawiew", "%", None, "mdi:fan"),
    "wyciag_pct": ("Wyciąg", "%", None, "mdi:fan"),
    "wietrzenie_aero": ("Wietrzenie aktywne (AERO)", None, None, "mdi:weather-windy"),
    "wietrzenie_panel": ("Wietrzenie żądane (panel)", None, None, "mdi:weather-windy"),
    "gwc": ("GWC aktywne", None, None, "mdi:pipe"),
}

DIAG = {  # encje diagnostyczne (nastawy), tylko odczyt
    **{f"{kier}_{b}": (f"{nm} {lbl}", "%", None, "mdi:fan-speed-1")
       for kier, nm in (("nawiew", "Nastawa nawiewu"), ("wywiew", "Nastawa wywiewu"))
       for b, lbl in (("b1", "bieg 1"), ("b2", "bieg 2"), ("b3", "bieg 3"), ("wietrz", "wietrzenie"))},
}
DIAG.update({
    "set_t_nawiewu_min": ("Nastawa temp. nawiewu min", "°C", "temperature", None),
    "set_t_nawiewu_max": ("Nastawa temp. nawiewu maks", "°C", "temperature", None),
    "set_hist_rozm": ("Nastawa histereza rozmrażania", "°C", "temperature", None),
    "set_t_rozm": ("Nastawa temp. rozmrażania", "°C", "temperature", None),
    "ostatnia_zmiana": ("Ostatnia zmiana w ramkach", None, None, "mdi:history"),
    "set_wybieg": ("Nastawa wybieg wentylatorów", "s", None, "mdi:timer-outline"),
    "czas_panelu": ("Zegar panelu", None, None, "mdi:clock-outline"),
    "dzien_tyg": ("Dzień tygodnia (panel)", None, None, "mdi:calendar-today"),
    "aero_f22": ("AERO pole f22 (surowe)", None, None, "mdi:chip"),
    "aero_f27": ("AERO pole f27 (surowe)", None, None, "mdi:chip"),
    "ao3_pct": ("Wyjście AO3 (f22, niepotwierdzone)", "%", None, "mdi:sine-wave"),
    "wilgotnosc_panel": ("Wilgotność panelu (f23, niepotwierdzone)", "%", "humidity", None),
    "panel_f27_b3": ("Panel f27 bit 3 (surowe)", None, None, "mdi:chip"),
    "raw_aero": ("Ramka AERO (hex)", None, None, "mdi:code-array"),
    "raw_panel": ("Ramka panelu (hex)", None, None, "mdi:code-array"),
    "tryb_wybor_wynik": ("Wynik ostatniego sterowania trybem", None, None, "mdi:check-circle-outline"),
})
RAW_OFF = {"aero_f22", "aero_f27", "raw_aero", "raw_panel", "ao3_pct", "wilgotnosc_panel", "panel_f27_b3"}   # domyślnie wyłączone w HA
ALL = {**SENSORS, **DIAG}
BINARY = {"bypass", "urlop", "wietrzenie_aero", "wietrzenie_panel", "gwc", "panel_f27_b3"}

# --- Sonda (tylko odczyt, jednorazowa): zapytanie 'R' (0x52) o rejestr w oknie po ramce F0 44 ---
def build_read_query(addrs, cmd=0x52):
    """Ramka 30 B: A9 52 sum 70, do 6 adresów (2 B wg zapisu na magistrali), 23. Tylko odczyt."""
    raw = bytearray(30)
    raw[0], raw[1], raw[3], raw[29] = 0xA9, cmd, 0x70, 0x23
    for i, a in enumerate(addrs[:6]):
        raw[5 + 4 * i: 7 + 4 * i] = a.to_bytes(2, "big")
    raw[2] = (raw[0] + raw[1] + sum(raw[3:29]) + 0x23) & 0x7F
    return bytes(raw)

def parse_reply(f, with_raw=False):
    """F0 72 29 (odczyt) / F0 77 29 (echo zapisu): lista (adres, wartość = h*128+l%128-2000)."""
    out = []
    for o in range(5, 29, 4):
        a = f[o:o + 2].hex()
        if a == "0000": continue
        v = f[o + 2] * 128 + f[o + 3] % 128 - 2000
        out.append((a, (v, f[o + 2:o + 4].hex()) if with_raw else v))
    return out

def build_write_multi(pairs):
    """Ramka 'W' (0x57): do 6 rekordów adres(2 B) + wartość (value+2000, base 128)."""
    assert 1 <= len(pairs) <= 6
    raw = bytearray(30)
    raw[0], raw[1], raw[3], raw[29] = 0xA9, 0x57, 0x70, 0x23
    for k in range(6):
        if k < len(pairs):
            addr, value = pairs[k]
            raw[5 + 4 * k: 7 + 4 * k] = addr.to_bytes(2, "big")
            h, l = divmod(value + 2000, 128)
            raw[7 + 4 * k], raw[8 + 4 * k] = h, l
        else:                                  # nieużywane sloty jak w poprawnych ramkach: adres 0, wartość 0 (0F 50)
            raw[5 + 4 * k + 2], raw[5 + 4 * k + 3] = 0x0F, 0x50
    raw[2] = (raw[0] + raw[1] + sum(raw[3:29]) + 0x23) & 0x7F
    return bytes(raw)

def build_write(addr, value):
    return build_write_multi([(addr, value)])

class WriteTest:
    """JEDNORAZOWY test zapisu. Twarde ograniczenie do listy ALLOWED (inny adres lub wartość = odmowa). Maks. 2 próby, potem odczyt zwrotny."""
    ALLOWED = {(0x0004, 200), (0x006F, 0), (0x006F, 1), (0x006F, 2), (0x006F, 3), (0x0070, 0), (0x0070, 1), (0x0070, 2), (0x0070, 3), (0x0071, 0), (0x0071, 1), (0x0071, 2), (0x0071, 3), (0x006C, 3), (0x006C, 0), (0x006C, 1), (0x006C, 2), (0x006C, 4), (0x006C, 5), (0x006C, 6),(0x0053, 1), (0x0050, 1), (0x0050, 0), (0x0053, 2), (0x0053, 0), (0x0052, 1), (0x0052, 0), (0x0050, 2)} | {(0x0105, v) for v in (29, 30, 31)} | {(0x0351, v) for v in (0, 15, 16, 17)} | {(0x0072, 0), (0x0072, 1), (0x0072, 2)} | {(0x0156, v) for v in range(5, 21)}
    DELAYS = (0.02, 0.06)
    def __init__(self, spec, path="/share/c14_zapis.log"):
        self.path = path; self.state = "wait"; self.n = 0; self.t0 = self.last_end = 0.0; self.rx = bytearray()
        a, _, v = spec.partition("=")
        self.addr, self.val = int(a, 16), int(v)
        if (self.addr, self.val) not in WriteTest.ALLOWED:
            self.state = "done"; self.log(f"ODMOWA: dozwolone tylko 0004=200, 0050=0/1, 0053=0/2, 0052=0/1, 0050=0/1/2 (otrzymano {spec})")
        else:
            self.reader = Reader([(self.addr,)], path, "ZAPIS")
            self.log(f"test zapisu: 0x{self.addr:04x} := {self.val}")
    def log(self, txt):
        line = time.strftime("%Y-%m-%d %H:%M:%S ") + txt
        print("ZAPIS " + line, flush=True)
        try:
            with open(self.path, "a", encoding="utf-8") as fh: fh.write(line + "\n")
        except OSError: pass
    def on_window(self, ser, serial_mod):
        if self.state == "read": return self.reader.on_window(ser, serial_mod)
        if self.state == "cooldown" and time.monotonic() - self.last_end > 5: self.state = "wait"
        if self.state != "wait": return
        self.n += 1; time.sleep(WriteTest.DELAYS[self.n - 1])
        q = build_write(self.addr, self.val)
        try:
            ser.write(q); ser.flush()
        except (serial_mod.SerialException, OSError) as e:
            self.log(f"błąd zapisu: {e}"); self.state = "done"; return
        self.t0 = time.monotonic(); self.rx = bytearray(); self.state = "listen"
        self.log(f"próba {self.n}: wysłano ({int(WriteTest.DELAYS[self.n-1]*1000)} ms po F0 44): " + " ".join("%02x" % x for x in q))
    def on_data(self, data):
        if self.state == "read":
            self.reader.on_data(data)
            if self.reader.state == "done":
                v = self.reader.regs.get(self.addr)
                self.log(f"odczyt zwrotny 0x{self.addr:04x} = {v}; oczekiwano {self.val}: " + ("ZGODNY" if v and v[0] == self.val else "RÓŻNY!"))
                self.state = "done"
            return
        if self.state != "listen": return
        self.rx += data
        if time.monotonic() - self.t0 < 1.2: return
        echo = []
        for fx in Parser().feed(bytes(self.rx)):
            if fx[0] == 0xF0 and fx[1] == 0x77: echo.append(fx)
            self.log("  ramka " + " ".join("%02x" % x for x in fx))
        self.log("  surowo: " + " ".join("%02x" % x for x in self.rx[:120]))
        if echo:
            self.log("ECHO zapisu: " + str(parse_reply(echo[0], True))); self.state = "read"
        elif self.n >= 2:
            self.log("brak echa po 2 próbach; koniec"); self.state = "done"
        else:
            self.log("brak echa; ponowię w następnym oknie"); self.state = "cooldown"; self.last_end = time.monotonic()

class Reader:
    """Odczyt rejestrów (tylko 'R'). W oknie po ramce F0 44 wysyła kolejne paczki (do 6 adresów), każdą dopiero po
    odebraniu odpowiedzi na poprzednią (do BURST paczek, w ciągu WINDOW_MAX s od okna). Brak odpowiedzi w
    REPLY_TIMEOUT s = nieudana próba (ponowienie w następnym oknie z innym opóźnieniem)."""
    DELAYS = (0.05, 0.10, 0.20, 0.03)
    BURST, WINDOW_MAX, REPLY_TIMEOUT = 5, 0.65, 1.0
    def __init__(self, batches, path, name, loop_every=None, max_tries=4, cmd=0x52):
        self.batches, self.path, self.name, self.loop_every, self.max_tries = list(batches), path, name, loop_every, max_tries
        self.cmd = cmd
        self.idx = self.tries = self.burst = 0; self.state = "wait"; self.t0 = self.last_end = self.win_t = 0.0
        self.rx = bytearray(); self.regs = {}; self.changed = set(); self.pass_done = 0.0
        self._ser = self._sm = None; self.sent_delay = 0.0
    def log(self, txt):
        line = time.strftime("%Y-%m-%d %H:%M:%S ") + txt
        print(f"{self.name} {line}", flush=True)
        try:
            with open(self.path, "a", encoding="utf-8") as fh: fh.write(line + "\n")
        except OSError: pass
    def _send(self, delay):
        time.sleep(delay)
        q = build_read_query(self.batches[self.idx], self.cmd)
        try:
            self._ser.write(q); self._ser.flush()
        except (self._sm.SerialException, OSError) as e:
            self.log(f"błąd zapisu: {e}"); self.state = "done"; return
        self.t0 = time.monotonic(); self.rx = bytearray(); self.state = "listen"; self.sent_delay = delay
    def on_window(self, ser, serial_mod):
        """Wywołać po wykryciu ramki F0 44 29."""
        if self.state == "cooldown" and time.monotonic() - self.last_end > 5: self.state = "wait"
        if self.state == "idle" and self.loop_every and time.monotonic() - self.pass_done > self.loop_every:
            self.idx = 0; self.state = "wait"
        if self.state != "wait" or self.idx >= len(self.batches): return
        self._ser, self._sm = ser, serial_mod
        self.win_t = time.monotonic(); self.burst = 0
        self._send(Reader.DELAYS[self.tries % len(Reader.DELAYS)])
    def _finish_or_cooldown(self):
        self.state = "cooldown"; self.last_end = time.monotonic()
        if self.idx >= len(self.batches):
            self.pass_done = time.monotonic()
            if self.loop_every: self.state = "idle"
            else: self.state = "done"; self.log("odczyt zakończony")
    def on_data(self, data):
        """Wywołać dla każdego bloku bajtów (także pustego, dla czasu)."""
        if self.state != "listen": return
        self.rx += data
        want = self.batches[self.idx]; got = {}
        for fx in Parser().feed(bytes(self.rx)):
            if fx[0] == 0xF0 and fx[1] == self.cmd + 0x20:
                for a, v in parse_reply(fx, True): got[a] = v
        if all(("%04x" % a) in got for a in want):
            for a in want:
                v = got["%04x" % a]
                if self.regs.get(a) != v: self.changed.add(a)
                self.regs[a] = v
            self.log(f"paczka {self.idx + 1}/{len(self.batches)} ok (opóźnienie {int(self.sent_delay*1000)} ms po F0 44, odpowiedź po {int((time.monotonic()-self.t0)*1000)} ms, od okna {int((time.monotonic()-self.win_t)*1000)} ms, próba {self.tries + 1}): " +
                     " ".join("%04x=%s" % (a, got["%04x" % a][0]) for a in want))
            self.idx += 1; self.tries = 0
            if self.idx < len(self.batches) and self.burst < Reader.BURST - 1 and time.monotonic() - self.win_t < Reader.WINDOW_MAX:
                self.burst += 1; self._send(0.02); return
            self._finish_or_cooldown(); return
        if time.monotonic() - self.t0 > Reader.REPLY_TIMEOUT:
            self.tries += 1
            self.log(f"paczka {self.idx + 1}/{len(self.batches)}: brak odpowiedzi (opóźnienie {int(self.sent_delay*1000)} ms, próba {self.tries})")
            if self.tries >= self.max_tries:
                self.log(f"paczka {self.idx + 1}: pomijam po {self.max_tries} próbach"); self.idx += 1; self.tries = 0
            self._finish_or_cooldown()

# Harmonogram stref: 8 bloków po 7 rejestrów od 0x17 (pon..niedz, święto): [L1 start, L1 koniec, L2 start, L2 koniec,
# poza domem start, poza domem koniec, rezerwa]; wartość = kwadranse od północy (0-96). Rezerwa nie jest zapisywana.
SCHED_BASE, SCHED_DAYS = 0x0017, ("pon", "wt", "śr", "czw", "pt", "sob", "niedz", "święto")
def sched_ok(addr, val):
    off = addr - SCHED_BASE
    return 0 <= off < 7 * len(SCHED_DAYS) and off % 7 != 6 and 0 <= val <= 96

DAY_KEYS = ("pon", "wt", "sr", "czw", "pt", "sob", "niedz", "swieto")
def q2t(q): return "%02d:%02d" % (q // 4, (q % 4) * 15)
def t2q(t):
    h, _, m = t.partition(":")
    q = int(h) * 4 + int(m) // 15
    if int(m) % 15 or not 0 <= q <= 96: raise ValueError(t)
    return q
def sched_regs():
    """Rejestry godzin (bez rezerwy), po 6 na dzień: batch na dzień."""
    return [tuple(SCHED_BASE + 7 * d + i for i in range(6)) for d in range(len(DAY_KEYS))]
# Kontrola zgodności przed zapisem: zapis jest dozwolony tylko, gdy KAŻDY rejestr, który dodatek zapisuje, istnieje
# w urządzeniu i ma wartość z oczekiwanego zakresu (tak wygląda Nano One v15 + AERO 4A2; inne panele, np. Nano Color,
# mają inną mapę rejestrów i zwykle nie odpowiadają na część z nich albo zwracają inne wartości).
COMPAT_REGS = {MODE_REG: (0, 6), 0x006F: (0, 3), 0x0070: (0, 3), 0x0071: (0, 3), BYPASS_REG: (0, 2),
               BYPASS_T_REG: (0, 40), FILTER_REG: (0, 3650)}
def compat_check(regs):
    """regs: {adres: (wartość, raw)}. Zwraca (ok, [powody])."""
    problems = []
    need = dict(COMPAT_REGS)
    for d in range(len(DAY_KEYS)):
        for i in range(6): need[SCHED_BASE + 7 * d + i] = (0, 96)
    for a, (lo, hi) in sorted(need.items()):
        v = regs.get(a)
        if v is None: problems.append(f"brak odczytu 0x{a:04x}")
        elif v[0] == -1: problems.append(f"0x{a:04x}: urządzenie nie ma tego rejestru")
        elif not lo <= v[0] <= hi: problems.append(f"0x{a:04x}={v[0]} poza zakresem {lo}-{hi}")
    return (not problems, problems)

def sched_json(regs):
    """regs: {adres: (wartość, raw)} -> dict dni lub None, gdy brak któregoś rejestru."""
    out = {}
    for d, key in enumerate(DAY_KEYS):
        vals = [regs.get(SCHED_BASE + 7 * d + i) for i in range(6)]
        if any(v is None or not 0 <= v[0] <= 96 for v in vals): return None
        out[key] = [[q2t(vals[2 * k][0]), q2t(vals[2 * k + 1][0])] for k in range(3)]
    return out
def parse_sched_cmd(payload):
    """JSON {"dzien","przedzial","start","koniec"} -> ([(rejestr, wartość)×2], etykieta) albo ValueError."""
    c = json.loads(payload)
    d = DAY_KEYS.index(c["dzien"]); p = int(c["przedzial"])
    if p not in (1, 2, 3): raise ValueError("przedzial")
    a = SCHED_BASE + 7 * d + 2 * (p - 1)
    pairs = [(a, t2q(c["start"])), (a + 1, t2q(c["koniec"]))]
    if not all(sched_ok(*x) for x in pairs): raise ValueError("zakres")
    return pairs, f"{c['dzien']} przedział {p}: {c['start']}-{c['koniec']}"

def build_window(open_=True):
    """Ramka okna dostępu (jak w piotremis/aero-c14): E4 45 sum 70 <78|00> + 24 x 0x30 + 23."""
    raw = bytearray(30)
    raw[0], raw[1], raw[3], raw[4], raw[29] = 0xE4, 0x45, 0x70, (0x78 if open_ else 0x00), 0x23
    for i in range(5, 29): raw[i] = 0x30
    raw[2] = (raw[0] + raw[1] + sum(raw[3:29]) + 0x23) & 0x7F
    return bytes(raw)

class WindowTest:
    """JEDNORAZOWY test: otwarcie okna E4 45 -> oczekiwanie na F0 65 -> (opcjonalnie jeden zapis z listy ALLOWED) -> zamknięcie okna.
    Okno jest zawsze zamykane na końcu próby. Spec: 'open' albo 'write:AAAA=W' (np. write:0004=200). Maks. 2 próby."""
    DELAYS = (0.06, 0.12, 0.06)
    def __init__(self, spec, path="/share/c14_zapis.log", writes=None):
        self.path = path; self.state = "wait"; self.n = 0; self.last_end = 0.0; self.reader = None
        self.write = None; self.writes = []; self.confirmed = False; self.ok = None; self.cmd = None
        if writes:                                   # lista (rejestr, wartość), maks. 6
            self.writes = list(writes); spec = "write:" + ",".join("%04x=%d" % w for w in self.writes)
        elif spec.startswith("write:"):
            for part in spec[6:].split(","):
                a, _, v = part.partition("=")
                self.writes.append((int(a, 16), int(v)))
        elif spec != "open":
            self.state = "done"; self.ok = False; self.log(f"ODMOWA: nieznana specyfikacja {spec}"); return
        if self.writes:
            self.write = self.writes[0]
            if len(self.writes) > 6 or any(w not in WriteTest.ALLOWED and not sched_ok(*w) for w in self.writes):
                self.state = "done"; self.ok = False; self.log(f"ODMOWA: zapis {spec} poza listą dozwolonych"); return
        self.log(f"test okna: {spec}")
    def log(self, txt):
        line = time.strftime("%Y-%m-%d %H:%M:%S ") + txt
        print("OKNO " + line, flush=True)
        try:
            with open(self.path, "a", encoding="utf-8") as fh: fh.write(line + "\n")
        except OSError: pass
    def _collect(self, ser, secs, stop=None):
        buf = bytearray(); t0 = time.monotonic()
        while time.monotonic() - t0 < secs:
            d = ser.read(256)
            if d:
                buf += d
                if stop and stop(bytes(buf)): break
        return bytes(buf)
    @staticmethod
    def _hx(b): return " ".join("%02x" % x for x in b)
    def on_window(self, ser, serial_mod):
        if self.state == "read": return self.reader.on_window(ser, serial_mod)
        if self.state == "cooldown" and time.monotonic() - self.last_end > 5: self.state = "wait"
        if self.state != "wait": return
        self.n += 1; d = WindowTest.DELAYS[self.n - 1]
        try:
            time.sleep(d)
            op = build_window(True); ser.write(op); ser.flush()
            self.log(f"próba {self.n}: wysłano otwarcie okna ({int(d*1000)} ms po F0 44): " + self._hx(op))
            r = self._collect(ser, 1.0, lambda b: b"\xf0\x65" in b)
            self.confirmed = b"\xf0\x65" in r
            self.log("  odpowiedź: " + (self._hx(r[:60]) or "(cisza)") + ("  => POTWIERDZENIE F0 65" if self.confirmed else "  => brak F0 65"))
            if self.confirmed and self.writes:
                time.sleep(0.02)
                w = build_write_multi(self.writes); ser.write(w); ser.flush()
                self.log("  zapis " + ", ".join("0x%04x := %d" % x for x in self.writes) + ": " + self._hx(w))
                r2 = self._collect(ser, 0.6, lambda b: b"\xf0\x77" in b)
                echo = [fx for fx in Parser().feed(r2) if fx[0] == 0xF0 and fx[1] == 0x77]
                self.log("  po zapisie: " + (self._hx(r2[:70]) or "(cisza)"))
                self.log("  ECHO zapisu: " + (str(parse_reply(echo[0], True)) if echo else "brak"))
            cl_ = build_window(False); ser.write(cl_); ser.flush()
            self.log("  zamknięcie okna: " + self._hx(cl_))
            r3 = self._collect(ser, 0.25)
            self.log("  po zamknięciu: " + (self._hx(r3[:40]) or "(cisza)"))
        except (serial_mod.SerialException, OSError) as e:
            self.log(f"błąd portu: {e}"); self.state = "done"; return
        if self.confirmed and self.writes:
            self.reader = Reader([tuple(a for a, _v in self.writes)], self.path, "OKNO"); self.state = "read"
        elif self.confirmed or self.n >= len(WindowTest.DELAYS):
            self.log("koniec testu okna" + ("" if self.confirmed else " (okno nie otwarte, zapisu nie wysłano)"))
            self.ok = bool(self.confirmed)
            self.state = "done"
        else:
            self.state = "cooldown"; self.last_end = time.monotonic()
    def on_data(self, data):
        if self.state == "read":
            self.reader.on_data(data)
            if self.reader.state == "done":
                got = {a: self.reader.regs.get(a) for a, _v in self.writes}
                self.ok = all(got[a] and got[a][0] == v for a, v in self.writes)
                self.log("odczyt zwrotny " + ", ".join("0x%04x = %s" % (a, got[a]) for a, _v in self.writes) + "; oczekiwano " +
                         ", ".join(str(v) for _a, v in self.writes) + ": " + ("ZGODNY" if self.ok else "RÓŻNY!"))
                self.state = "done"

SCAN_BATCHES = (
    (0x0003, 0x0004, 0x0007, 0x0101, 0x007F, 0x0100,),
    (0x0102, 0x0052, 0x0053, 0x0054, 0x010D, 0x010E,),
    (0x010F, 0x0110, 0x0111, 0x0112, 0x0113, 0x0114,),
    (0x0115, 0x0116, 0x0118, 0x010C, 0x011A, 0x0156,),
    (0x0157, 0x0158, 0x0159, 0x011B, 0x004C, 0x0119,),
    (0x0062, 0x0059, 0x004D, 0x0050, 0x0058, 0x0006,),
    (0x0040, 0x0117, 0x011C, 0x004E, 0x0005, 0x012D,),
    (0x012E, 0x004F, 0x0051, 0x0126, 0x0055, 0x0125,),
    (0x0127, 0x0128, 0x012F, 0x011E, 0x011F, 0x000D,),
    (0x000E, 0x003F, 0x000C, 0x0042, 0x0043, 0x0044,),
    (0x015F, 0x0160, 0x0161, 0x0162, 0x0163, 0x0164,),
    (0x0166, 0x0167, 0x0168, 0x0169, 0x016A, 0x016B,),
    (0x016C, 0x016E, 0x016F, 0x0170, 0x0171, 0x0172,),
    (0x0173, 0x0174, 0x0176, 0x0177, 0x0178, 0x0179,),
    (0x017A, 0x017B, 0x017C, 0x017E, 0x017F, 0x0200,),
    (0x0201, 0x0202, 0x0203, 0x0204, 0x0206, 0x0041,),
    (0x015A, 0x015B, 0x015C, 0x015D, 0x015E, 0x0008,),
    (0x0009, 0x000F, 0x000B, 0x000A, 0x0010, 0x0152,),
    (0x0153, 0x0154, 0x0155, 0x0165, 0x016D, 0x0175,),
    (0x017D, 0x0205, 0x0122, 0x0123, 0x0124, 0x011D,),
    (0x0129, 0x0120, 0x0121, 0x0131, 0x012A, 0x012B,),
    (0x012C, 0x0130, 0x0132, 0x007B, 0x007C, 0x007D,),
    (0x007E, 0x007A, 0x014E, 0x014F, 0x005D, 0x005E,),
    (0x0133, 0x0134, 0x0135, 0x0136, 0x0137, 0x0138,),
    (0x0139, 0x013A, 0x013B, 0x013C, 0x013D, 0x013E,),
    (0x013F, 0x0140, 0x0141, 0x0142, 0x0143, 0x0144,),
    (0x0145, 0x0146, 0x0147, 0x0148, 0x0149, 0x0061,),
    (0x022D, 0x022E, 0x022F, 0x0230, 0x0231, 0x0232,),
    (0x0233, 0x0234, 0x0235, 0x0236, 0x0237, 0x0238,),
    (0x0239, 0x023A, 0x023B, 0x023C, 0x023D, 0x023E,),
    (0x023F, 0x0240, 0x0241, 0x0242, 0x0243, 0x0244,),
    (0x0245, 0x0246, 0x0247, 0x0248, 0x0249, 0x024A,),
    (0x024B, 0x024C, 0x024D, 0x024E, 0x024F, 0x0250,),
    (0x0251, 0x0252, 0x0253, 0x0254, 0x0255, 0x0256,),
    (0x0257, 0x0258, 0x0259, 0x025A, 0x025B, 0x025C,),
    (0x025D, 0x025E, 0x025F, 0x0260, 0x0261, 0x0262,),
    (0x0263, 0x0264,),
)

def main():
    dev = os.environ.get("SERIAL_DEVICE", "/dev/ttyUSB0")
    if len(sys.argv) > 1:                       # tryb testowy: python3 bridge.py plik.md
        import re
        b = bytearray()
        for l in open(sys.argv[1]):
            if re.fullmatch(r'\s*([0-9a-f]{2}\s*)+', l): b += bytes.fromhex(l.replace(' ', '').strip())
        rec = Recorder()
        for f in Parser().feed(bytes(b)):
            d = decode(f)
            if d: print(d)
            for e in rec.feed(f):
                if not e.get("start"): print("ZDARZENIE", json.dumps(e, ensure_ascii=False))
        return
    import serial
    import paho.mqtt.client as mqtt
    name = os.environ.get("DEVICE_NAME", "Rekuperator")
    base = "c14/rekuperator"
    min_int = float(os.environ.get("MIN_INTERVAL", 10))
    try:
        cl = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:
        cl = mqtt.Client()
    cl.username_pw_set(os.environ.get("MQTT_USER"), os.environ.get("MQTT_PASS"))
    cl.will_set(f"{base}/status", "offline", retain=True)
    import queue
    cmd_q = queue.Queue(maxsize=5)
    cmd_topic = f"{base}/tryb_wybor/set"
    routes = {cmd_topic: (MODE_REG, MODE_SET, "tryb_wybor")}
    routes[f"{base}/bypass/set"] = (BYPASS_REG, BYPASS_SET, "bypass")
    for zk, (zreg, _zn) in ZONES.items(): routes[f"{base}/zona_{zk}/set"] = (zreg, ZONE_SET, f"zona_{zk}")
    def on_msg(c, u, m):                      # tylko opcje z list MODE_SET / ZONE_SET; reszta ignorowana
        r = routes.get(m.topic)
        if not r: return
        try: opt = m.payload.decode().strip()
        except Exception: return
        if opt in r[1]:
            try: cmd_q.put_nowait((time.time(), [(r[0], r[1][opt])], opt, r[2]))
            except queue.Full: pass
    sched_topic = f"{base}/harmonogram/set"
    filt_topic = f"{base}/filtr_reset/set"
    bt_topic = f"{base}/bypass_prog/set"
    def on_msg2(c, u, m):
        if m.topic == sched_topic:
            try:
                pairs, label = parse_sched_cmd(m.payload.decode())
                cmd_q.put_nowait((time.time(), pairs, label, "harmonogram"))
            except Exception as e:
                print(f"Harmonogram: odrzucono komendę ({e})", flush=True)
        elif m.topic == bt_topic:
            try:
                v = int(float(m.payload.decode().strip()))
                if 5 <= v <= 20: cmd_q.put_nowait((time.time(), [(BYPASS_T_REG, v)], f"{v} °C", "bypass_prog"))
            except (ValueError, queue.Full): pass
        elif m.topic == filt_topic:
            if m.payload.decode().strip() == "PRESS":
                try: cmd_q.put_nowait((time.time(), [(FILTER_REG, 0)], "filtr wymieniony", "filtr"))
                except queue.Full: pass
        else:
            on_msg(c, u, m)
    cl.on_message = on_msg2
    cl.on_connect = lambda c, u, *a: [c.subscribe(t) for t in list(routes) + [sched_topic, filt_topic, bt_topic]]
    cl.connect(os.environ["MQTT_HOST"], int(os.environ["MQTT_PORT"]), 60)
    cl.loop_start()
    cl.publish(f"{base}/status", "online", retain=True)
    for k, (n, unit, dc, icon) in ALL.items():
        cfg = {"name": n, "unique_id": f"c14_rek_{k}", "state_topic": f"{base}/{k}",
               "availability_topic": f"{base}/status",
               "device": {"identifiers": ["c14_rek"], "name": name,
                          "manufacturer": "Compit / O3ozone", "model": "AERO 4A2 + Nano One"}}
        if unit: cfg["unit_of_measurement"] = unit; cfg["state_class"] = "measurement"
        if dc: cfg["device_class"] = dc
        if icon: cfg["icon"] = icon
        if k in DIAG: cfg["entity_category"] = "diagnostic"
        if k in RAW_OFF: cfg["enabled_by_default"] = False
        comp = "binary_sensor" if k in BINARY else "sensor"
        if comp == "binary_sensor": cfg.update(payload_on="ON", payload_off="OFF")
        cl.publish(f"homeassistant/{comp}/c14_rek/{k}/config", json.dumps(cfg), retain=True)
    sel = {"name": "Sterowanie trybem wentylacji", "unique_id": "c14_rek_tryb_wybor",
           "state_topic": f"{base}/tryb_wybor", "command_topic": cmd_topic,
           "options": list(MODE_SET), "availability_topic": f"{base}/status", "icon": "mdi:fan",
           "device": {"identifiers": ["c14_rek"], "name": name,
                      "manufacturer": "Compit / O3ozone", "model": "AERO 4A2 + Nano One"}}
    cl.publish("homeassistant/select/c14_rek/tryb_wybor/config", json.dumps(sel), retain=True)
    for zk, (zreg, zname) in ZONES.items():
        zs = {"name": zname, "unique_id": f"c14_rek_zona_{zk}", "state_topic": f"{base}/zona_{zk}",
              "command_topic": f"{base}/zona_{zk}/set", "options": list(ZONE_SET),
              "availability_topic": f"{base}/status", "icon": "mdi:fan-clock",
              "device": {"identifiers": ["c14_rek"], "name": name,
                         "manufacturer": "Compit / O3ozone", "model": "AERO 4A2 + Nano One"}}
        cl.publish(f"homeassistant/select/c14_rek/zona_{zk}/config", json.dumps(zs), retain=True)
    devinfo = {"identifiers": ["c14_rek"], "name": name, "manufacturer": "Compit / O3ozone", "model": "AERO 4A2 + Nano One"}
    for k, n, unit, ic in (("filtr_dni", "Filtr: dni od wymiany", "d", "mdi:air-filter"), ("filtr_zostalo", "Filtr: dni do wymiany", "d", "mdi:air-filter")):
        cl.publish(f"homeassistant/sensor/c14_rek/{k}/config", json.dumps({"name": n, "unique_id": f"c14_rek_{k}", "state_topic": f"{base}/{k}",
            "unit_of_measurement": unit, "icon": ic, "availability_topic": f"{base}/status", "device": devinfo}), retain=True)
    cl.publish("homeassistant/button/c14_rek/filtr_reset/config", json.dumps({"name": "Filtr wymieniony (zeruj licznik)", "unique_id": "c14_rek_filtr_reset",
        "command_topic": filt_topic, "payload_press": "PRESS", "icon": "mdi:air-filter", "availability_topic": f"{base}/status", "device": devinfo}), retain=True)
    cl.publish("homeassistant/select/c14_rek/bypass/config", json.dumps({"name": "Bypass (tryb)", "unique_id": "c14_rek_bypass_tryb",
        "state_topic": f"{base}/bypass", "command_topic": f"{base}/bypass/set", "options": list(BYPASS_SET), "icon": "mdi:valve",
        "availability_topic": f"{base}/status", "device": devinfo}), retain=True)
    cl.publish("homeassistant/number/c14_rek/bypass_prog/config", json.dumps({"name": "Bypass: próg T zewnętrznej", "unique_id": "c14_rek_bypass_prog",
        "state_topic": f"{base}/bypass_prog", "command_topic": bt_topic, "min": 5, "max": 20, "step": 1, "unit_of_measurement": "°C",
        "mode": "box", "icon": "mdi:thermometer-chevron-up", "availability_topic": f"{base}/status", "device": devinfo}), retain=True)
    cl.publish("homeassistant/sensor/c14_rek/zgodnosc/config", json.dumps({"name": "Zgodność z Nano One v15", "unique_id": "c14_rek_zgodnosc",
        "state_topic": f"{base}/zgodnosc", "json_attributes_topic": f"{base}/zgodnosc_szczegoly", "icon": "mdi:shield-check-outline",
        "entity_category": "diagnostic", "availability_topic": f"{base}/status", "device": devinfo}), retain=True)
    sch = {"name": "Harmonogram Nano", "unique_id": "c14_rek_harmonogram", "state_topic": f"{base}/harmonogram_stan",
           "json_attributes_topic": f"{base}/harmonogram", "availability_topic": f"{base}/status", "icon": "mdi:calendar-clock",
           "device": {"identifiers": ["c14_rek"], "name": name,
                      "manufacturer": "Compit / O3ozone", "model": "AERO 4A2 + Nano One"}}
    cl.publish("homeassistant/sensor/c14_rek/harmonogram/config", json.dumps(sch), retain=True)
    last_sched = [None]
    last_cmd = 0.0
    zone_pub = {}                                     # ostatnio opublikowane wartości stref
    baud = int(os.environ.get("BAUDRATE", 9600))

    def open_port():
        # serial_for_url obsługuje port szeregowy (/dev/ttyUSB0, /dev/serial/by-id/...) oraz socket://IP:PORT (konwerter RS-485/Ethernet)
        while True:
            try:
                return serial.serial_for_url(dev, baudrate=baud, timeout=0.03)
            except (serial.SerialException, OSError) as e:
                print(f"Nie mogę otworzyć {dev}: {e}; ponawiam za 5 s", flush=True)
                time.sleep(5)

    ser = open_port()
    reader = None
    if os.environ.get("SCAN", "false").lower() == "true":
        lst = os.environ.get("SCAN_LIST", "").strip()
        tcmd = 0x52
        if lst == "t":      # telemetria 'T' (0x54): indeksy 0-0x7F (wg Awenta m.in. statusy, filtr)
            tcmd = 0x54
            ad = list(range(0, 0x80))
            batches = [tuple(ad[i:i + 6]) for i in range(0, len(ad), 6)]
        elif lst == "wide":   # cała przestrzeń 0x0000-0x07FF poza już odczytanymi
            known = {a for bt in SCAN_BATCHES for a in bt}
            ad = [(h << 8) | l for h in range(8) for l in range(128) if ((h << 8) | l) not in known]
            batches = [tuple(ad[i:i + 6]) for i in range(0, len(ad), 6)]
        elif lst == "wide2":  # przestrzeń 0x0800-0x0FFF
            ad = list(range(0x0800, 0x1000))
            batches = [tuple(ad[i:i + 6]) for i in range(0, len(ad), 6)]
        elif lst:   # krótki skan wybranych rejestrów, np. "4c,4d,4e,4f,50,51,52,53,54,55,58,59,62"
            ad = [int(x, 16) for x in lst.replace(" ", "").split(",") if x]
            batches = [tuple(ad[i:i + 6]) for i in range(0, len(ad), 6)]
        else:
            batches = SCAN_BATCHES
        reader = Reader(batches, "/share/c14_skan.log", "SKAN", max_tries=2 if lst in ("wide", "wide2", "t") else 4, cmd=tcmd)
        reader.log(f"skan włączony: {len(batches)} paczek, tylko odczyt")
    wtest = WriteTest(os.environ["WRITE_TEST"]) if (ALLOW_WRITE and os.environ.get("WRITE_TEST")) else None
    wintest = WindowTest(os.environ["WINDOW_TEST"]) if (ALLOW_WRITE and os.environ.get("WINDOW_TEST")) else None
    # okresowy odczyt stref (0x6F-0x71): co 10 min i po każdym zapisie; nie koliduje z zapisem ani skanem (patrz pętla)
    zr = Reader([tuple(r for r, _n in ZONES.values()) + (FILTER_REG, BYPASS_REG, BYPASS_T_REG), (MODE_REG,)] + sched_regs(), "/share/c14_odczyt.log", "ODCZYT", loop_every=600, max_tries=2) if reader is None else None
    filt_pub = [None]; bypass_pub = [None, None]; warn_ts = [0.0]
    compat = {"ok": None, "txt": None, "pass": 0.0}   # ok: None = jeszcze nie sprawdzono
    p = Parser(); last = {}; ema = None
    rec = Recorder()
    clog = ChangeLog(os.environ.get("LOG_PATH", "/share/c14_zmiany.jsonl"),
                     os.environ.get("LOG_CHANGES", "true").lower() != "false")
    kind = "TCP (konwerter RS-485/Ethernet)" if dev.startswith(("socket://", "rfc2217://")) else "port szeregowy (USB/RS-485)"
    print(f"Nasłuch {dev} [{kind}]", flush=True)
    watch = RxWatch(float(os.environ.get("RX_TIMEOUT", "120")))
    while True:
        try:
            data = ser.read(256)
            if watch.stale(data):
                raise OSError(f"brak danych z magistrali przez {watch.limit:.0f} s")
        except (serial.SerialException, OSError) as e:
            print(f"Błąd portu ({e}); ponawiam połączenie", flush=True)
            try: ser.close()
            except Exception: pass
            time.sleep(5)
            ser = open_port(); p = Parser(); watch = RxWatch(watch.limit)
            continue
        if reader: reader.on_data(data)
        if wtest: wtest.on_data(data)
        if wintest: wintest.on_data(data)
        if zr: zr.on_data(data)
        if zr:                                                   # publikacja odczytanych stref
            for zk, (zreg, _zn) in ZONES.items():
                v = zr.regs.get(zreg)
                if v is not None and v[0] in ZONE_STATE and zone_pub.get(zk) != v[0]:
                    zone_pub[zk] = v[0]; cl.publish(f"{base}/zona_{zk}", ZONE_STATE[v[0]], retain=True)
        if zr and zr.pass_done and zr.pass_done != compat["pass"]:      # pełny przebieg odczytu: oceń zgodność sprzętu
            compat["pass"] = zr.pass_done
            ok, problems = compat_check(zr.regs)
            txt = "OK" if ok else "Niezgodne: zapis zablokowany"
            if compat["txt"] != txt or compat["ok"] != ok:
                print("ZGODNOŚĆ " + ("OK: rejestry Nano One v15 odpowiadają, zapis możliwy po włączeniu allow_write" if ok
                      else "NIEZGODNE (zapis zablokowany): " + "; ".join(problems[:6]) + (" …" if len(problems) > 6 else "")), flush=True)
            compat["ok"], compat["txt"] = ok, txt
            cl.publish(f"{base}/zgodnosc", txt, retain=True)
            cl.publish(f"{base}/zgodnosc_szczegoly", json.dumps({"problemy": problems[:20], "liczba_problemow": len(problems),
                       "sprawdzenie_pominiete": SKIP_COMPAT}, ensure_ascii=False), retain=True)
        if zr:
            bv = zr.regs.get(BYPASS_REG)
            if bv is not None and bv[0] in BYPASS_STATE and bypass_pub[0] != bv[0]:
                bypass_pub[0] = bv[0]; cl.publish(f"{base}/bypass", BYPASS_STATE[bv[0]], retain=True)
            tv = zr.regs.get(BYPASS_T_REG)
            if tv is not None and 5 <= tv[0] <= 20 and bypass_pub[1] != tv[0]:
                bypass_pub[1] = tv[0]; cl.publish(f"{base}/bypass_prog", str(tv[0]), retain=True)
            fv = zr.regs.get(FILTER_REG)
            if fv is not None and 0 <= fv[0] <= 3650 and filt_pub[0] != fv[0]:
                filt_pub[0] = fv[0]
                cl.publish(f"{base}/filtr_dni", str(fv[0]), retain=True)
                cl.publish(f"{base}/filtr_zostalo", str(max(0, FILTER_INTERVAL - fv[0])), retain=True)
        if zr:
            sj = sched_json(zr.regs)
            if sj is not None and json.dumps(sj, sort_keys=True) != last_sched[0]:
                last_sched[0] = json.dumps(sj, sort_keys=True)
                cl.publish(f"{base}/harmonogram", json.dumps({"dni": sj, "odczyt": time.strftime("%Y-%m-%d %H:%M:%S")}, ensure_ascii=False), retain=True)
                cl.publish(f"{base}/harmonogram_stan", "OK " + time.strftime("%H:%M:%S"), retain=True)
        if wintest is not None and wintest.state == "done":      # zakończona komenda z HA: wynik do MQTT
            if wintest.cmd:
                cl.publish(f"{base}/tryb_wybor_wynik", f"{time.strftime('%H:%M:%S')} {wintest.cmd}: " + ("OK" if wintest.ok else "BŁĄD"), retain=True)
                if wintest.ok and wintest.writes:                # zapisane rejestry: stan od razu, bez czekania na odczyt
                    for wa, wv in wintest.writes:
                        if zr: zr.regs[wa] = (wv, None)
                        for zk, (zreg, _zn) in ZONES.items():
                            if zreg == wa and wv in ZONE_STATE:
                                zone_pub[zk] = wv; cl.publish(f"{base}/zona_{zk}", ZONE_STATE[wv], retain=True)
            wintest = None
        write_ok = ALLOW_WRITE and (SKIP_COMPAT or compat["ok"] is True)
        if not write_ok and not cmd_q.empty():                   # zapis zablokowany: komendy z HA są odrzucane
            while not cmd_q.empty():
                try: cmd_q.get_nowait()
                except Exception: break
            if time.time() - warn_ts[0] > 60:
                warn_ts[0] = time.time()
                why = ("zapisy są wyłączone (opcja allow_write: false)" if not ALLOW_WRITE else
                       "trwa sprawdzanie zgodności sprzętu (do ok. 1 minuty po starcie)" if compat["ok"] is None else
                       "sprzęt nie przeszedł kontroli zgodności z Nano One v15 (encja „Zgodność z Nano One v15”)")
                print("Komenda z HA odrzucona: " + why, flush=True)
        if wintest is None and reader is None and wtest is None and not cmd_q.empty() and time.time() - last_cmd > 10 \
                and (zr is None or zr.state != "listen"):
            ts, wr, opt, key = cmd_q.get()
            if time.time() - ts < 120:                           # starsze niż 2 min = nieaktualne
                last_cmd = time.time()
                wintest = WindowTest("", writes=wr); wintest.cmd = f"{key}: {opt}"
        for f in p.feed(data):
            if reader and f[0] == 0xF0 and f[1] == 0x44 and f[3] == 0x29: reader.on_window(ser, serial)
            if wtest and f[0] == 0xF0 and f[1] == 0x44 and f[3] == 0x29: wtest.on_window(ser, serial)
            if wintest and f[0] == 0xF0 and f[1] == 0x44 and f[3] == 0x29: wintest.on_window(ser, serial)
            elif zr and f[0] == 0xF0 and f[1] == 0x44 and f[3] == 0x29: zr.on_window(ser, serial)   # tylko gdy zapis nie zajmuje okna
            d = decode(f)
            for ev in rec.feed(f):
                ev["t"] = time.strftime("%Y-%m-%d %H:%M:%S")
                clog.write(ev)
                if not ev.get("start"):
                    txt = ev["t"][11:] + " " + ev["typ"] + ": " + ", ".join(
                        f"f{z['f']} {z['z']}→{z['na']}" for z in ev["zmiany"])
                    cl.publish(f"{base}/ostatnia_zmiana", txt[:250], retain=True)
            for k, v in (d or {}).items():
                if k == "sprawnosc":     # wygładzanie: T4 ma rozdzielczość 1 °C
                    ema = v if ema is None else 0.8 * ema + 0.2 * v
                    v = round(ema, 1)
                prev = last.get(k)
                if prev is None or prev[0] != v or time.time() - prev[1] > min_int * 6:
                    if prev is None or time.time() - prev[1] >= min_int or k.startswith("bieg") or k in ("bypass", "tryb", "tryb_wybor", "urlop", "stan_pracy", "wietrzenie_aero", "wietrzenie_panel", "gwc"):
                        cl.publish(f"{base}/{k}", v, retain=True)
                        last[k] = (v, time.time())

if __name__ == "__main__":
    main()
