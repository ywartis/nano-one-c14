#!/usr/bin/env bash
# Sprawdza pliki projektu: składnia YAML/JS/Python oraz spójność widoków (views/*.yaml) z dashboard.yaml.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -I - <<'PY'
import yaml, re, glob, ast, sys
bad = 0
for f in ["dashboard/dashboard.yaml", "c14_mqtt/config.yaml", "repository.yaml"] + glob.glob("dashboard/views/*.yaml"):
    try: yaml.safe_load(open(f)); print("ok  ", f)
    except Exception as e: print("BŁĄD", f, e); bad = 1
for f in ("bridge.py", "provision.py"): ast.parse(open("c14_mqtt/" + f).read()); print("ok   c14_mqtt/" + f)
used = set()
for f in ["dashboard/dashboard.yaml"] + glob.glob("dashboard/*.js"):
    used |= set(re.findall(r"\b(?:sensor|select|number|button|binary_sensor)\.rekuperator_[a-z0-9_]+", open(f).read()))
# spójność: widoki z views/ muszą używać tych samych encji co dashboard.yaml
def ents(path): return set(re.findall(r"\b(?:sensor|select|number|button|binary_sensor)\.rekuperator_[a-z0-9_]+", open(path).read()))
full = ents("dashboard/dashboard.yaml")
parts = set().union(*(ents(f) for f in glob.glob("dashboard/views/*.yaml")))
if full != parts: print("BŁĄD: views/*.yaml i dashboard.yaml używają różnych encji:", sorted(full ^ parts)); bad = 1
else: print("ok   views/*.yaml zgodne z dashboard.yaml")
import filecmp
for f in ("c14-rekuperator-card.js", "c14-schedule-card.js", "dashboard.yaml"):
    if not filecmp.cmp("dashboard/" + f, "c14_mqtt/dashboard/" + f, shallow=False):
        print("BŁĄD: c14_mqtt/dashboard/" + f + " różni się od dashboard/" + f + " (uruchom scripts/sync-addon-assets.sh)"); bad = 1
if not bad: print("ok   zasoby w c14_mqtt/dashboard/ zgodne")
print("encji w dashboardzie i kartach:", len(used))
sys.exit(bad)
PY
if command -v node >/dev/null; then for f in dashboard/*.js; do node --check "$f" && echo "ok   $f"; done; else echo "(brak node, pomijam sprawdzenie JS)"; fi
