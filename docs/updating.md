# Aktualizacja projektu

Projekt ma trzy części; aktualizuj je w tej kolejności: **dodatek → karty JS → YAML dashboardu**. Co zmieniło się w danej wersji, jest w [CHANGELOG.md](../CHANGELOG.md).

## 1. Dodatek `c14_mqtt`

### Instalacja z repozytorium GitHub
1. *Ustawienia → Dodatki → Sklep → ⋮ → Sprawdź aktualizacje* (czasem trzeba chwilę odczekać).
2. Wejdź w „C14 Rekuperator MQTT" i kliknij **Aktualizuj**.
3. Sprawdź *Dziennik*: powinna być linia `Nasłuch …` bez błędów.

Opcje zostają zachowane; nowe opcje dostają wartości domyślne (np. `allow_write: false`; po aktualizacji ze starszej wersji sprawdź, czy sterowanie nadal ma być włączone).

### Instalacja lokalna (katalog w `/addons/`)
1. Skopiuj nową zawartość `c14_mqtt/` do `/addons/c14_mqtt/` na hoście HA (Samba, SCP).
2. *Sklep → ⋮ → Sprawdź aktualizacje*, potem **Aktualizuj** dodatek (numer `version` w `config.yaml` musi być wyższy niż zainstalowany).
3. Z linii poleceń HA (SSH): `ha store reload` i `ha apps update local_c14_mqtt`.

### Po aktualizacji
- Nowe encje pojawiają się same (MQTT discovery).
- Jeśli kiedyś zmieniono nazwę encji w dodatku, stara może zostać w HA jako „niedostępna": usuń ją w *Ustawienia → Encje*, albo wyczyść retained config w MQTT (`homeassistant/<typ>/c14_rek/...`).
- Zmiana `device_name` zmienia identyfikatory encji; popraw dashboard.

## 2. Karty Lovelace (JS)

Przy `auto_setup: true` (domyślnie) aktualizacja dodatku **sama** kopiuje karty do `/config/www/` i podbija `?v=` w zasobach: wystarczy odświeżyć przeglądarkę (Ctrl+F5). Dashboard „Rekuperator” nie jest nadpisywany; aby wgrać nową wersję widoków, ustaw jednorazowo `reset_dashboard: true` (nadpisuje też Twoje zmiany w tym dashboardzie). Poniżej wersja ręczna.

Szczegóły i skrypt: [../dashboard/README.md](../dashboard/README.md). W skrócie: nadpisz pliki w `/config/www/`, zmień `?v=` w adresach zasobów, odśwież przeglądarkę.

```bash
HA_HOST=root@adres-ha ./scripts/deploy-cards.sh      # kopiuje karty do /config/www/ (SCP)
```

## 3. YAML dashboardu

Podmień `dashboard.yaml` (lub pojedynczy widok z `dashboard/views/`) według [../dashboard/README.md](../dashboard/README.md).

## Aktualizacja forka

```bash
git remote add upstream https://github.com/ywartis/nano-one-c14.git   # raz
git fetch upstream && git merge upstream/master
```

## Sprawdzenie plików przed wdrożeniem

```bash
./scripts/validate.sh     # składnia YAML, JS (node --check) i Pythona; zgodność widoków z `dashboard/views/` z pełnym `dashboard.yaml`
```
