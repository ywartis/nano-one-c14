# Rozwiązywanie problemów

## Dodatek nie startuje
- Dziennik dodatku pokazuje błąd portu: popraw `device`. Dla USB sprawdź w *Ustawienia → System → Sprzęt → Wszystkie urządzenia* nazwę portu. Dla konwertera: `socket://IP:PORT`, port w trybie **TCP Server** i adres osiągalny z HA.
- Błąd MQTT: zainstaluj broker (Mosquitto) i integrację MQTT.

## Brak wartości (dodatek działa, encje puste)
- Zamienione przewody A i B: spróbuj zamienić.
- Zła prędkość: musi być 9600 8N1.
- Konwerter Ethernet: wyłącz „Modbus TCP ↔ RTU" i „Multi-host", wyłącz inne połączenia na tym samym porcie TCP (np. aplikację konfiguracyjną).
- Adapter nie jest na linii C14 panel–AERO (np. podłączony do innej magistrali).

## Odczyty są, polecenia nie działają
- Opcja `allow_write: true`? Bez niej dziennik pokazuje „Komenda z HA odrzucona: zapisy są wyłączone".
- Polecenie jest wykonywane w oknie magistrali po ramce panelu: potrwa od kilku do kilkudziesięciu sekund. Wynik: `sensor.rekuperator_wynik_ostatniego_sterowania_trybem`.
- Odstęp między poleceniami to min. 10 s, komendy starsze niż 120 s są odrzucane.
- Kilka kliknięć pod rząd: kolejne mogą zostać pominięte (kolejka ma 5 miejsc).

## Wartość po zapisie nie zgadza się z panelem
- Dodatek publikuje stan z odczytu zwrotnego; panel odświeża ekran z opóźnieniem, a niektóre rejestry (strefy, harmonogram) czytane są co 10 minut.
- Sprawdź dziennik zapisów `/share/c14_zapis.log` oraz log dodatku (wpisy `OKNO …`).

## Karty Lovelace się nie ładują
- Zasoby dodane jako **Moduł JavaScript**, pliki w `/config/www/`, adresy zaczynają się od `/local/`.
- Wyczyść cache przeglądarki (Ctrl+F5).
- Nazwy encji muszą zgadzać się z `device_name`.

## Harmonogram nie zapisuje się
- Karta używa `mqtt.publish`: konto w HA musi być administratorem.
- Przedział zapisuje się w ok. 30 s; status „Zmiana potwierdzona" pojawia się po odczycie zwrotnym.

## Chcę znaleźć kolejne rejestry
Patrz [registers.md](registers.md), sekcja „Jak szukać kolejnych rejestrów". Zmieniaj nastawy na panelu pojedynczo, skanuj, porównuj i **przywracaj wartości**.

## Automatyczna konfiguracja Lovelace nie działa
W dzienniku dodatku szukaj linii `KONFIGURACJA …`.
- `autoryzacja odrzucona` albo `… error`: dodatek nie ma uprawnień do API Lovelace w tej instalacji; wykonaj kroki ręczne z [dashboard/README.md](../dashboard/README.md) i ustaw `auto_setup: false`.
- `próba n/30`: HA jeszcze startuje; dodatek ponawia co 20 s przez ok. 10 minut.
- `lovelace/resources: …`: dashboardy lub zasoby są w trybie YAML (`configuration.yaml`); dodaj zasoby i dashboard ręcznie.
- Karty nie widać po utworzeniu dashboardu: Ctrl+F5 (lub reset pamięci podręcznej frontendu w aplikacji).

## Połączenie: USB i IP
- **USB, `Nie mogę otworzyć /dev/…`:** port ma inną nazwę (sprawdź w *Sprzęt → Wszystkie urządzenia*) albo adapter nie jest widoczny dla dodatku; użyj ścieżki `/dev/serial/by-id/…`.
- **IP, `Connection refused` / `Nie mogę otworzyć socket://…`:** zły adres lub port, kanał konwertera nie jest w trybie TCP Server albo **zajmuje go inny klient TCP** (jeden kanał = jeden klient). Zamknij inne programy podłączone do tego portu.
- **Po czasie brak danych, a w logu `brak danych z magistrali przez 120 s`:** zawiesiło się połączenie albo adapter przestał odbierać; dodatek sam otworzy port ponownie. Jeśli powtarza się często, sprawdź zasilanie konwertera, kabel sieciowy i połączenie A/B.
- Sprawdź w logu start: `Nasłuch … [TCP …]` albo `[port szeregowy …]`, aby upewnić się, że dodatek używa tego adaptera, który zamierzałeś.
- Zasoby dodane, ale karty nie ładują się (404 dla `/local/…`) przy pierwszej instalacji: jeśli katalog `www` w konfiguracji HA dopiero powstał (w logu: `utworzono katalog …`), uruchom Home Assistanta ponownie raz, bo adresy `/local/` zaczynają działać po starcie z istniejącym `www`.

## „Niezgodne: zapis zablokowany”
Dodatek sprawdza przed zapisem, czy rejestry sterujące wyglądają jak w Nano One v15 (patrz [safety.md](safety.md)). Atrybut `problemy` encji „Zgodność z Nano One v15” i log (`ZGODNOŚĆ …`) wskazują, który rejestr się nie zgadza.
- `urządzenie nie ma tego rejestru` / `poza zakresem`: to najpewniej inny panel (np. Nano Color) lub inna wersja oprogramowania. **Nie omijaj kontroli.** Zgłoś w Issues model panelu i ten komunikat; chętnie dopiszę obsługę.
- `brak odczytu …` tuż po starcie: poczekaj na pierwszy pełny odczyt (do kilku minut przy słabym łączu).
- Kontrolę wyłącza tylko `skip_compat_check: true`, wyłącznie dla osób, które same zweryfikowały rejestry swojego sprzętu.
