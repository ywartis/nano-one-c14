# Dashboardy

| Plik | Co to jest |
|---|---|
| `dashboard.yaml` | **cały** dashboard „Rekuperator": dwa widoki, Sterowanie i Diagnostyka |
| `views/sterowanie.yaml` | tylko widok **Sterowanie** (wszystko, co można zmieniać) |
| `views/diagnostyka.yaml` | tylko widok **Diagnostyka** (dane tylko do odczytu, wykresy, debug) |
| `c14-rekuperator-card.js` | karta AERO 4: schemat, pomiary, wybór trybu, biegi, strefy |
| `c14-schedule-card.js` | karta edytora harmonogramu tygodniowego (8 dni × 3 przedziały) |

Widok **Sterowanie**: karta AERO 4, karta Harmonogramu, „Tryb pracy i wydajność stref", „Bypass", „Filtr".
Widok **Diagnostyka**: Pomiary, Panel NANO, wynik sterowania, nastawy wentylatorów i serwisowe (odczyt), wykresy temperatur oraz biegu/sprawności, Debug.

Wszystkie identyfikatory encji pochodzą z dodatku `c14_mqtt` (prefiks `rekuperator` = opcja `device_name`). Lista: [../docs/entities.md](../docs/entities.md).

## Automatycznie (domyślnie)

Dodatek `c14_mqtt` w wersji 0.7.0+ przy `auto_setup: true` sam kopiuje karty do `/config/www/`, rejestruje zasoby i tworzy dashboard „Rekuperator” (adres `/nano-one-c14`), jeśli go jeszcze nie ma. Po aktualizacji dodatku podbija wersję `?v=` zasobów (karty odświeżą się po Ctrl+F5). Istniejącego dashboardu nie nadpisuje. Aby przywrócić go do wersji z dodatku po własnych zmianach: ustaw `reset_dashboard: true`, zrestartuj dodatek, potem ustaw z powrotem `false`.

Poniżej instalacja **ręczna** (gdy automat się nie powiedzie albo `auto_setup: false`).

## Pierwsza instalacja (ręcznie)

1. **Karty:** skopiuj oba pliki `.js` do `/config/www/` (skrypt: `scripts/deploy-cards.sh`).
2. **Zasoby:** *Ustawienia → Dashboardy → ⋮ → Zasoby → Dodaj zasób*, typ **Moduł JavaScript**:
   - `/local/c14-rekuperator-card.js?v=0.6.0`
   - `/local/c14-schedule-card.js?v=0.6.0`
   (Włącz „Tryb zaawansowany" w profilu użytkownika, jeśli nie widzisz menu Zasoby.)
3. **Dashboard** (wybierz jedną drogę):
   - **Edytor w UI:** *Ustawienia → Dashboardy → Dodaj dashboard*, otwórz go, *⋮ → Edytuj → ⋮ → Edytor kodu źródłowego*, wklej `dashboard.yaml` i zapisz. To zastępuje cały dashboard.
   - **Plik YAML (polecane, aktualizacja = podmiana pliku):** skopiuj `dashboard.yaml` do `/config/dashboards/rekuperator.yaml` i dopisz w `configuration.yaml`:
     ```yaml
     lovelace:
       dashboards:
         rekuperator:
           mode: yaml
           title: Rekuperator
           icon: mdi:air-filter
           show_in_sidebar: true
           filename: dashboards/rekuperator.yaml
     ```
     Po restarcie HA dashboard jest tylko do odczytu w UI, a zmiany robisz w pliku.
4. Odśwież przeglądarkę (Ctrl+F5).

## Jak zaktualizować

Dashboard składa się z dwóch rzeczy: **kart JS** i **YAML-a z widokami**. Aktualizuj oba, jeśli zmieniły się oba (patrz [CHANGELOG](../CHANGELOG.md)).

### Karty JS

Przy `auto_setup: true` pomiń: aktualizacja dodatku kopiuje pliki i podbija `?v=` sama. Poniżej wersja ręczna.

1. Pobierz nową wersję repozytorium (`git pull` lub „Download ZIP").
2. Nadpisz pliki w `/config/www/` (`scripts/deploy-cards.sh` robi to przez SSH/SCP).
3. W zasobach zmień numer wersji w adresie (`?v=0.6.0` → `?v=0.6.1`). To wymusza pobranie nowego pliku przez przeglądarkę. Bez tego użyj Ctrl+F5.
4. W aplikacji mobilnej: *Ustawienia aplikacji → Rozwiązywanie problemów → Resetuj pamięć podręczną frontendu*.

### Widoki (YAML)

- **Dashboard w trybie YAML:** podmień plik `rekuperator.yaml` i odśwież stronę.
- **Dashboard edytowany w UI, cały:** wklej nowy `dashboard.yaml` w edytorze kodu źródłowego. **Uwaga:** zastępuje całość, więc własne zmiany wklej ponownie.
- **Dashboard edytowany w UI, jeden widok:** w edytorze kodu zaznacz blok widoku (od `  - title: Sterowanie` do następnego `  - title:`) i podmień go zawartością `views/sterowanie.yaml` (bez nagłówka `views:`). Analogicznie `views/diagnostyka.yaml`.

### Własne zmiany

Nie edytuj kart ani YAML-a w repozytorium na własne potrzeby. Zrób kopię `dashboard.yaml`, zmieniaj kopię i przy aktualizacji porównaj ją (`diff`) z nową wersją. Jeśli zmieniasz `device_name`, popraw prefiks encji w YAML-u oraz w obiekcie `DEFAULTS` na początku obu plików `.js`.

### Nowe encje po aktualizacji dodatku

Nowa wersja dodatku może dodać encje (MQTT discovery robi to samo, nic nie trzeba konfigurować). Jeśli nowy `dashboard.yaml` odwołuje się do encji, której jeszcze nie ma, zaktualizuj najpierw **dodatek** (patrz [../docs/updating.md](../docs/updating.md)), a potem dashboard.

## Wymagania i ograniczenia

- Karta harmonogramu używa `mqtt.publish`: użytkownik musi być **administratorem**.
- Karty działają tylko przy włączonym `allow_write: true` w dodatku (inaczej polecenia są odrzucane); odczyty działają zawsze.
