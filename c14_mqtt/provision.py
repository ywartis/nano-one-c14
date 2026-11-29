#!/usr/bin/env python3
"""Automatyczna konfiguracja Lovelace po starcie dodatku (best effort, nie wpływa na odczyt magistrali).

1. kopiuje karty JS do <config>/www/   (wymaga map: homeassistant_config)
2. rejestruje je jako zasoby Lovelace (moduł JS)  - przez websocket API Core (homeassistant_api)
3. tworzy dashboard „Rekuperator" (url: nano-one-c14), tylko gdy go jeszcze nie ma
   (istniejący dashboard nadpisywany jest wyłącznie przy opcji reset_dashboard: true).
Błąd któregokolwiek kroku jest tylko logowany; ręczna instalacja z dashboard/README.md zawsze działa.
"""
import hashlib, json, os, re, sys, time

SRC = os.environ.get("C14_SRC", "/dashboard")
WWW = os.environ.get("C14_WWW", "/homeassistant/www")
WS_URL = os.environ.get("C14_WS_URL", "ws://supervisor/core/websocket")
TOKEN = os.environ.get("SUPERVISOR_TOKEN", "")
URL_PATH = "nano-one-c14"
CARDS = ("c14-rekuperator-card.js", "c14-schedule-card.js")
RESET = os.environ.get("RESET_DASHBOARD", "false").lower() == "true"
TRIES = int(os.environ.get("C14_TRIES", "30"))
PAUSE = float(os.environ.get("C14_PAUSE", "20"))

def log(msg): print("KONFIGURACJA " + msg, flush=True)

_PL = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
def slug(name):
    s = re.sub(r"[^a-z0-9]+", "_", name.translate(_PL).lower()).strip("_")
    return s or "rekuperator"

PREFIX = slug(os.environ.get("DEVICE_NAME", "Rekuperator"))

def adapt(text):
    """Domyślne identyfikatory to *.rekuperator_*; przy innym device_name podmieniamy prefiks."""
    return text if PREFIX == "rekuperator" else re.sub(r"(\b(?:sensor|select|number|button|binary_sensor)\.)rekuperator_", r"\g<1>" + PREFIX + "_", text)

def read(name):
    with open(os.path.join(SRC, name), encoding="utf-8") as fh: return adapt(fh.read())

def card_version(name):
    """Wersja zasobu = skrót treści karty (po adaptacji prefiksu): zmiana pliku zawsze unieważnia cache przeglądarki."""
    return hashlib.sha1(read(name).encode("utf-8")).hexdigest()[:8]

def copy_cards():
    if not os.path.isdir(WWW):
        os.makedirs(WWW, exist_ok=True)
        log(f"utworzono katalog {WWW}: jeśli Home Assistant nie obsługuje jeszcze adresów /local/, uruchom go ponownie (jednorazowo)")
    for n in CARDS:
        new, dst = read(n), os.path.join(WWW, n)
        old = open(dst, encoding="utf-8").read() if os.path.exists(dst) else None
        if old != new:
            with open(dst, "w", encoding="utf-8") as fh: fh.write(new)
            log(f"zapisano {n} w {WWW}")

class Ws:
    def __init__(self):
        import websocket
        self.ws = websocket.create_connection(WS_URL, timeout=20)
        self.n = 0
        first = json.loads(self.ws.recv())
        if first.get("type") != "auth_required": raise RuntimeError(f"nieoczekiwana odpowiedź: {first}")
        self.ws.send(json.dumps({"type": "auth", "access_token": TOKEN}))
        ok = json.loads(self.ws.recv())
        if ok.get("type") != "auth_ok": raise RuntimeError(f"autoryzacja odrzucona: {ok}")
    def call(self, msg):
        self.n += 1; msg = dict(msg, id=self.n); self.ws.send(json.dumps(msg))
        while True:
            r = json.loads(self.ws.recv())
            if r.get("id") == self.n and r.get("type") == "result":
                if not r.get("success"): raise RuntimeError(f"{msg['type']}: {r.get('error')}")
                return r.get("result")
    def close(self):
        try: self.ws.close()
        except Exception: pass

def setup_resources(ws):
    try: res = ws.call({"type": "lovelace/resources/list"}) or []
    except RuntimeError: res = ws.call({"type": "lovelace/resources"}) or []     # starsze HA: komenda wsteczna
    for n in CARDS:
        want = f"/local/{n}?v={card_version(n)}"
        mine = [r for r in res if r.get("url", "").split("?")[0].endswith("/" + n)]
        if not mine:
            ws.call({"type": "lovelace/resources/create", "res_type": "module", "url": want}); log(f"dodano zasób {want}")
        elif mine[0]["url"] != want:
            ws.call({"type": "lovelace/resources/update", "resource_id": mine[0]["id"], "res_type": "module", "url": want}); log(f"zaktualizowano zasób {want}")

def setup_dashboard(ws):
    import yaml
    cfg = yaml.safe_load(read("dashboard.yaml"))
    dashboards = ws.call({"type": "lovelace/dashboards/list"}) or []
    exists = any(d.get("url_path") == URL_PATH for d in dashboards)
    if exists and not RESET:
        log(f"dashboard „{URL_PATH}\" już istnieje: zostawiam bez zmian (reset_dashboard: true nadpisze)"); return
    if not exists:
        ws.call({"type": "lovelace/dashboards/create", "url_path": URL_PATH, "title": "Rekuperator", "icon": "mdi:air-filter",
                 "show_in_sidebar": True, "require_admin": False}); log(f"utworzono dashboard „{URL_PATH}\"")
    ws.call({"type": "lovelace/config/save", "url_path": URL_PATH, "config": {"views": cfg["views"]}})
    log("zapisano widoki: " + ", ".join(v["title"] for v in cfg["views"]))

def main():
    if os.environ.get("AUTO_SETUP", "true").lower() != "true":
        log("wyłączona (auto_setup: false)"); return 0
    try: copy_cards()
    except Exception as e: log(f"kopiowanie kart nieudane ({e}); skopiuj je ręcznie do /config/www"); 
    for i in range(1, TRIES + 1):
        ws = None
        try:
            ws = Ws(); setup_resources(ws); setup_dashboard(ws); log("gotowe"); return 0
        except Exception as e:
            log(f"próba {i}/{TRIES}: {e}")
            time.sleep(PAUSE)
        finally:
            if ws: ws.close()
    log("nie udało się skonfigurować Lovelace automatycznie; wykonaj kroki ręczne z dashboard/README.md")
    return 1

if __name__ == "__main__":
    sys.exit(main())
