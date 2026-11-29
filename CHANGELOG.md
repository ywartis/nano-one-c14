# Zmiany

## 0.8.0
- **Kontrola zgodności przed zapisem:** zapis tylko gdy wszystkie rejestry sterujące istnieją i mają wartości z oczekiwanych zakresów; encja diagnostyczna „Zgodność z Nano One v15”; opcja `skip_compat_check`. Cykliczny odczyt czyta teraz także `0x006C`.
- Ikona i logo dodatku, dokumentacja dodatku (`DOCS.md`), status beta w README, ostrzeżenie o `allow_write` w sekcji dashboardu.

## 0.7.2
- Konfiguracja Lovelace: wersja zasobu (`?v=`) to skrót treści karty, więc każda zmiana pliku odświeża cache; lista zasobów przez `lovelace/resources/list` (z awaryjnym wariantem starszych HA); komunikat o utworzeniu katalogu `www`. Usunięty niepotrzebny import i zależność od `bashio::addon.version`.
- Dokumentacja: doprecyzowano, co sprawdzono na żywo (reset filtra, zapis harmonogramu z karty, zakres skanu rejestrów).

## 0.7.1
- Obsługa łączności USB i IP opisana w README i `docs/hardware.md`.
- Watchdog łącza: brak bajtów z magistrali przez 120 s wymusza ponowne otwarcie portu (zawieszone TCP, odłączony USB bez błędu). Log startowy pokazuje rodzaj połączenia.

## 0.7.0
- Automatyczna konfiguracja Lovelace po instalacji dodatku: kopiowanie kart do `/config/www/`, rejestracja zasobów, utworzenie dashboardu „Rekuperator” (opcje `auto_setup`, `reset_dashboard`). Przy zmianie `device_name` prefiks encji jest podmieniany automatycznie.
- Dodatek wymaga teraz `homeassistant_api` i mapowania katalogu konfiguracji HA (zapis plików kart w `www/`).

## 0.6.0
- Publiczne wydanie: zapisy domyślnie wyłączone (`allow_write: false`).
- Domyślny port `/dev/ttyUSB0`.

## 0.5.x
- 0.5.8: próg bypassu `0x0156` (5–20 °C).
- 0.5.7: tryb bypassu `0x0072`.
- 0.5.4: licznik filtra `0x0351`, przycisk „Filtr wymieniony".
- 0.5.0: harmonogram tygodniowy (`0x0017–0x004E`), karta harmonogramu.

## 0.4 i starsze
- Tryb pracy `0x006C`, wydajność stref `0x006F–0x0071`, zapis w „otwartym oknie".
- Odczyt pasywny ramek, MQTT discovery.
