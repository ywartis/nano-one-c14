# nano-one-c14

Lokalna integracja **Home Assistanta** z rekuperatorem **Compit AERO 4A2** i panelem **Nano One (v15)** przez magistralę **C14 (RS-485)**. Bez chmury, bez modułu iNext/WiFi, bez abonamentu.

```
 Nano One ──A/B (RS-485, C14, 9600 8N1)── AERO 4A2
              │
              └── adapter RS-485 (USB lub Ethernet)
                       │
                  Home Assistant ── add-on c14_mqtt ──MQTT discovery──► encje HA
                                                     ◄── polecenia ────  dashboard / automatyzacje
```

> **English summary:** Home Assistant add-on + Lovelace cards for Compit AERO 4A2 / Nano One v15 over the C14 RS-485 bus (9600 8N1). Fully local, MQTT discovery, **read-only by default**; control (mode, gears, zones, weekly schedule, bypass, filter counter) is opt-in via `allow_write`. Tested on a single installation. Documentation is in Polish.

> ### Status: beta
> Projekt powstał na **jednej instalacji** (Compit AERO 4A2 + Nano One v15, konwerter Waveshare RS485 TO ETH) i na niej jest sprawdzony. **Szukam testerów** z innym sprzętem (inna wersja panelu, adapter USB, inne oprogramowanie sterownika): zgłoś wynik w [Issues](https://github.com/ywartis/nano-one-c14/issues), nawet jeśli „działa bez zmian”.
> - **Odczyt jest bezpieczny**: dodatek nic nie wysyła, dopóki nie włączysz `allow_write`.
> - **Zapis jest dodatkowo chroniony kontrolą zgodności**: dodatek zapisuje tylko wtedy, gdy wszystkie rejestry sterujące odpowiadają jak w Nano One v15 (patrz [Bezpieczeństwo](#bezpieczeństwo)). Przy innym panelu zapis zostanie zablokowany, a powód zobaczysz w encji „Zgodność z Nano One v15”.
> - Co **nie** zostało sprawdzone na żywo, jest wymienione w [Co potrafi](#co-potrafi) i w [docs/registers.md](docs/registers.md).

<!-- Zrzut ekranu dashboardu: dodaj plik docs/img/dashboard.png i odkomentuj linię poniżej.
![Dashboard Rekuperator](docs/img/dashboard.png)
-->

## Spis treści

1. [Co potrafi](#co-potrafi)
2. [Czego (jeszcze) nie ma](#czego-jeszcze-nie-ma)
3. [Wymagania](#wymagania)
4. [Instalacja krok po kroku](#instalacja-krok-po-kroku)
5. [Opcje dodatku](#opcje-dodatku)
6. [Dashboard](#dashboard)
7. [Encje](#encje)
8. [Bezpieczeństwo](#bezpieczeństwo)
9. [Rozwiązywanie problemów](#rozwiązywanie-problemów)
10. [Dokumentacja techniczna](#dokumentacja-techniczna)
11. [Podziękowania](#podziękowania)
12. [Wkład i licencja](#wkład-i-licencja)

## Co potrafi

**Sterowanie** (opcjonalne). Zapisy sprawdzono z odczytem zwrotnym na Nano One v15 + AERO 4A2; wyjątki opisane pod tabelą:

| Funkcja | Rejestr | Wartości |
|---|---|---|
| Tryb pracy | `0x006C` | Stop, Bieg 1–3, Harmonogram, Święto, Poza domem |
| Wydajność stref komfort / eko / poza domem-urlop | `0x006F–0x0071` | STOP, Bieg 1–3 |
| Harmonogram tygodniowy (pon–niedz + święto, 3 przedziały na dzień, co 15 min) | `0x0017–0x004E` | godziny początku i końca (**zapis sprawdzony na jednym rejestrze**, patrz niżej) |
| Bypass | `0x0072` | zamknięty / automatyczny / otwarty |
| Próg temperatury zewnętrznej pracy bypassu | `0x0156` | 5–20 °C |
| Licznik filtra (dni od wymiany) i jego reset | `0x0351` | przycisk „Filtr wymieniony" (**zapis 0 nie był jeszcze wykonany**, patrz niżej) |

Czego **nie** sprawdzono na żywo:
- **reset licznika filtra** (zapis `0x0351 := 0`): działanie zapisu potwierdzono wartościami 16 i 17 (panel pokazał zmianę dni do wymiany), ale zera nie wpisywano, żeby nie skasować prawdziwego licznika;
- **zapis harmonogramu z karty**: sprawdzono zapis jednego rejestru harmonogramu (`0x0049`, zmiana i przywrócenie) oraz odczyt całego tygodnia z panelu; zapis dwóch rejestrów przedziału jednym poleceniem z karty nie był jeszcze próbowany na żywo.

**Odczyt:** temperatury (czerpnia, nawiew, wyrzut, wywiew, pomieszczenie, zadana), bieg, nawiew i wyciąg w %, tryb, stan pracy, stan bypassu, sprawność odzysku ciepła, zegar panelu, harmonogram, nastawy wentylatorów i kilka nastaw serwisowych, licznik filtra.

**Dashboard** z dwoma widokami: **Sterowanie** (wszystko, co można zmieniać) i **Diagnostyka** (dane tylko do odczytu, wykresy, debug), z własnymi kartami: schemat AERO ze sterowaniem i edytor harmonogramu tygodniowego.

## Czego (jeszcze) nie ma

- **Wietrzenie**: w testowanej instalacji uruchamia je wejście **DI2** AERO (zwarcie styków), a nie magistrala. Do HA potrzebny byłby przekaźnik równolegle do DI2.
- **Interwał wymiany filtra** (np. 30 dni): trzyma go panel, nie ma go w żadnym przeskanowanym rejestrze. Dlatego jest opcja `filter_interval`, a „dni do wymiany" liczy HA.
- **GWC** i pozostałe nastawy serwisowe: nie znaleziono rejestrów lub celowo nie są zapisywane.
- Inne wersje paneli (np. **Nano Color**) mają inną mapę rejestrów; dodatek nie był na nich testowany.

## Wymagania

- Rekuperator **Compit AERO 4A2** z panelem **Nano One v15**.
- Adapter RS-485 podłączony **równolegle** do linii A/B magistrali C14:
  - USB–RS485 (np. CH340), albo
  - konwerter RS-485/Ethernet w trybie transparentnego TCP (np. Waveshare 2-CH RS485 TO ETH).
  Szczegóły: [docs/hardware.md](docs/hardware.md).
- **Home Assistant OS lub Supervised** (dodatki) z integracją **MQTT** (np. Mosquitto broker).

### Sposoby podłączenia (obsługiwane są oba)

Dodatek łączy się z magistralą przez opcję `device`; ten sam kod obsługuje oba rodzaje adaptera:

| Sposób | `device` | Sprzęt | Testy autora |
|---|---|---|---|
| **USB** | `/dev/ttyUSB0` lub `/dev/serial/by-id/usb-…` | adapter USB–RS-485 (np. CH340) wpięty do hosta HA | używany na początku projektu przez dodatek: **odczyt** |
| **IP (Ethernet/PoE)** | `socket://ADRES_IP:PORT` | konwerter RS-485/Ethernet w trybie transparentnego TCP Server, np. **Waveshare 2-CH RS485 TO ETH (B)** | **obecna konfiguracja**: odczyt i **wszystkie zapisy** (tryb, strefy, harmonogram, bypass, filtr) |

Który wybrać:
- **USB**: najprostszy; adapter musi być przy hoście HA, a kabel RS-485 prowadzony do niego.
- **IP**: konwerter stoi przy rekuperatorze, a do HA dochodzi zwykła sieć; HA można przenieść na inny sprzęt bez kabla RS-485. Jeden kanał obsługuje tylko jednego klienta TCP naraz.

Oba tryby mają wspólną obsługę błędów: po odłączeniu adaptera albo zerwaniu połączenia dodatek ponawia połączenie, a brak jakichkolwiek bajtów z magistrali przez 120 s (zawieszone TCP, wyjęty USB bez błędu) wymusza ponowne otwarcie. W dzienniku start wygląda tak: `Nasłuch <device> [TCP …]` albo `[port szeregowy …]`.

Zapisy wymagają, by adapter sam przełączał kierunek nadawania (Waveshare i typowe adaptery USB–RS-485 robią to automatycznie). W prostym module TTL ↔ RS-485 trzeba samemu sterować DE/RE. Szczegóły podłączenia: [docs/hardware.md](docs/hardware.md).

Rekuperator Compit AERO 4A2 z panelem Nano One v15 testowano na **jednej instalacji**.

## Instalacja krok po kroku

### 1. Dodatek

1. *Ustawienia → Dodatki → Sklep → ⋮ → Repozytoria* i dodaj adres tego repozytorium. Adres: `https://github.com/ywartis/nano-one-c14`.
   Alternatywa bez GitHuba: skopiuj katalog `c14_mqtt/` do `/addons/` na hoście HA, odśwież sklep i zainstaluj z sekcji „Lokalne dodatki".
2. Zainstaluj **C14 Rekuperator MQTT**.
3. W zakładce *Konfiguracja* ustaw `device`:
   - adapter USB: `/dev/ttyUSB0` albo, lepiej, `/dev/serial/by-id/...`
   - konwerter sieciowy: `socket://ADRES_IP:PORT` (port kanału w trybie TCP Server)
4. Uruchom dodatek i sprawdź *Dziennik*: powinna być linia `Nasłuch …` bez błędów portu, a w HA urządzenie **Rekuperator** z encjami.

Domyślnie dodatek **tylko czyta**. Dopóki odczyty nie wyglądają sensownie (temperatury, bieg), nie włączaj zapisu.

### 2. Dashboard (domyślnie automatycznie)

Po starcie dodatek sam:

1. kopiuje karty do `/config/www/`,
2. rejestruje je w *Ustawienia → Dashboardy → Zasoby*,
3. tworzy dashboard **Rekuperator** (pozycja w pasku bocznym, adres `/nano-one-c14`) z widokami **Sterowanie** i **Diagnostyka**.

W dzienniku dodatku zobaczysz linie `KONFIGURACJA …` i na końcu `gotowe`. Odśwież przeglądarkę (Ctrl+F5) i wejdź w „Rekuperator” w pasku bocznym. Istniejącego dashboardu dodatek nie nadpisuje (chyba że ustawisz `reset_dashboard: true`), a po aktualizacji sam podbija wersję zasobów kart.

Jeśli automat się nie powiedzie (komunikat `nie udało się skonfigurować Lovelace`) albo wolisz robić to ręcznie (`auto_setup: false`), instrukcja jest w [dashboard/README.md](dashboard/README.md).

### 3. Sterowanie (opcjonalnie)

Gdy odczyty są poprawne, przeczytaj [docs/safety.md](docs/safety.md) i ustaw w opcjach dodatku `allow_write: true`. Dodatek zrestartuje się i polecenia z HA zaczną działać. Ustaw też `filter_interval` na interwał wymiany filtra z panelu.

## Opcje dodatku

| Opcja | Domyślnie | Znaczenie |
|---|---|---|
| `device` | `/dev/ttyUSB0` | port szeregowy lub `socket://IP:PORT` |
| `baudrate` | `9600` | prędkość (8N1) |
| `device_name` | `Rekuperator` | nazwa urządzenia; wpływa na identyfikatory encji (`*.rekuperator_*`) |
| `auto_setup` | `true` | automatycznie kopiuje karty, rejestruje zasoby i tworzy dashboard „Rekuperator” |
| `reset_dashboard` | `false` | `true` jednorazowo nadpisuje ten dashboard wersją z dodatku (potem ustaw z powrotem `false`) |
| `skip_compat_check` | `false` | `true` pomija kontrolę zgodności z Nano One v15 przed zapisem (**tylko**, jeśli sam zweryfikowałeś rejestry swojego sprzętu; patrz [Bezpieczeństwo](#bezpieczeństwo)) |
| `allow_write` | `false` | `true` włącza polecenia z HA (tryb, strefy, harmonogram, bypass, filtr) |
| `filter_interval` | `30` | interwał wymiany filtra z panelu (dni), do wyliczenia „dni do wymiany" |
| `min_interval` | `10` | minimalny odstęp publikacji pomiarów, s |
| `log_changes` | `true` | zapis zmian pól do `/share/c14_zmiany.jsonl` |
| `scan`, `scan_list`, `write_test`, `window_test` | wyłączone | narzędzia do badania rejestrów; **nie używać na co dzień** |

Zmiana `device_name` zmienia prefiks encji. Przy `auto_setup: true` dodatek podmienia prefiks w kartach i dashboardzie sam; przy instalacji ręcznej popraw go w `dashboard.yaml` i w obiekcie `DEFAULTS` na początku plików kart.

## Dashboard

Pliki: pełny `dashboard/dashboard.yaml`, widoki osobno w `dashboard/views/`, karty `dashboard/*.js`. Instalacja i **aktualizacja**: [dashboard/README.md](dashboard/README.md).

> **Najpierw włącz `allow_write: true` w opcjach dodatku**, inaczej przyciski i listy w widoku Sterowanie nic nie zrobią (odczyty działają zawsze). Brak reakcji przy włączonym zapisie oznacza zwykle, że kontrola zgodności zablokowała zapis (encja „Zgodność z Nano One v15”).

Widok **Sterowanie**: karta AERO 4 (schemat z temperaturami i przepływami, wybór trybu, przyciski biegów, strefy), edytor harmonogramu tygodniowego, trzy karty z encjami: tryb i strefy, bypass, filtr.

Widok **Diagnostyka**: pomiary, panel Nano, wynik ostatniego polecenia, odczytane nastawy wentylatorów i serwisowe, wykresy temperatur oraz biegu i sprawności, surowe ramki do debugowania.

Karta harmonogramu zapisuje przez usługę `mqtt.publish`, więc użytkownik w HA musi mieć uprawnienia **administratora**. Każdy przedział zapisuje się osobno (dwa rejestry w jednym oknie magistrali, ok. 30 s).

## Encje

Pełna lista z opisem: [docs/entities.md](docs/entities.md). Skrót:

- `select.rekuperator_sterowanie_trybem_wentylacji`, `select.rekuperator_wydajnosc_strefy_{komfort,eko,poza_domem_urlop}`
- `select.rekuperator_bypass_tryb`, `number.rekuperator_bypass_prog_t_zewnetrznej`
- `sensor.rekuperator_filtr_dni_od_wymiany`, `sensor.rekuperator_filtr_dni_do_wymiany`, `button.rekuperator_filtr_wymieniony_zeruj_licznik`
- `sensor.rekuperator_harmonogram_nano` (atrybut `dni` z całym tygodniem)
- `sensor.rekuperator_zgodnosc_z_nano_one_v15` (`OK` albo `Niezgodne: zapis zablokowany`, powody w atrybucie `problemy`)
- pomiary: `sensor.rekuperator_temperatura_*`, `sensor.rekuperator_bieg`, `..._nawiew`, `..._wyciag`, `..._sprawnosc_odzysku_ciepla`, `binary_sensor.rekuperator_bypass`

## Bezpieczeństwo

Dodatek zapisuje rejestry urządzenia, więc działa ostrożnie:

- **domyślnie tylko odczyt** (`allow_write: false`),
- **kontrola zgodności przed zapisem:** po starcie i po każdym pełnym odczycie (co 10 min) dodatek sprawdza, czy wszystkie rejestry, które zapisuje (tryb, strefy, bypass, próg, licznik filtra i cały harmonogram), istnieją i mają wartości z oczekiwanych zakresów. Jeśli nie, zapis jest blokowany, a encja `sensor.rekuperator_zgodnosc_z_nano_one_v15` pokazuje powód. To zabezpiecza przed zapisem na innym panelu (np. Nano Color), ale **nie jest dowodem**, że sprzęt jest identyczny; opcja `skip_compat_check: true` wyłącza kontrolę,
- twarda lista dozwolonych adresów i wartości (nic z menu serwisowego i instalacyjnego),
- jedna komenda na 10 s, komendy starsze niż 120 s są pomijane,
- okno zapisu zawsze zamykane, po zapisie odczyt zwrotny,
- zapisy wstrzymane podczas skanowania.

Szczegóły: [docs/safety.md](docs/safety.md). Projekt **nie jest związany z firmą Compit** i powstał przez analizę ruchu na magistrali własnego rekuperatora. Sprawdzono go na **jednej instalacji**. Używasz go na własną odpowiedzialność.

## Rozwiązywanie problemów

Krótko (całość: [docs/troubleshooting.md](docs/troubleshooting.md)):

| Objaw | Co sprawdzić |
|---|---|
| Brak encji | integracja MQTT działa? dziennik dodatku? poprawne `device`? |
| Dziennik w porządku, ale encje bez wartości | zamienione A/B, zła prędkość, adapter nie na linii panel–AERO |
| Encje są, ale wartości puste | odczekaj kilka minut; harmonogram i strefy czytane są co 10 minut |
| Polecenia nic nie robią | `allow_write: true`? encja „Zgodność z Nano One v15” = `OK`? log: „Komenda z HA odrzucona: …” (podaje powód) |
| Harmonogram nie zapisuje się | użytkownik HA musi być administratorem (`mqtt.publish`) |
| Brak dashboardu „Rekuperator” | dziennik dodatku: linie `KONFIGURACJA …`; przy błędzie kroki ręczne z `dashboard/README.md` |
| Karty nie ładują się | zasoby JS dodane jako „Moduł JavaScript"? Ctrl+F5 |

## Dokumentacja techniczna

- [docs/protocol.md](docs/protocol.md): ramka C14, okno magistrali, odczyt `R`, zapis `W`
- [docs/registers.md](docs/registers.md): mapa rejestrów Nano One v15 i metoda szukania kolejnych
- [docs/hardware.md](docs/hardware.md): podłączenie adaptera
- [docs/updating.md](docs/updating.md): **jak aktualizować** dodatek, karty i dashboard
- [dashboard/README.md](dashboard/README.md): dashboardy (cały, widoki osobno, karty) i ich aktualizacja
- [docs/entities.md](docs/entities.md): lista encji
- [docs/safety.md](docs/safety.md): zasady zapisu
- [docs/troubleshooting.md](docs/troubleshooting.md): diagnostyka

## Podziękowania

Ten projekt nie powstałby bez pracy ludzi, którzy wcześniej odkryli i opisali protokół C14 oraz udostępnili swoje rozwiązania. W dużej mierze pomogli mi:

- **Piotr Misztala** ([`piotremis`](https://github.com/piotremis)), autor [`aero-c14`](https://github.com/piotremis/aero-c14): integracji HA dla AERO 4 z panelem Nano Color 2 (odczyt, sterowanie wentylacją i harmonogramem przez C14/RS-485). Stąd pochodzą m.in. sekwencja „otwartego okna" przed zapisem i katalog rejestrów, od których zacząłem badanie Nano One.
- **Michał Nowak** ([`mnowak3`](https://github.com/mnowak3)), autor [`ha-compit-c14`](https://github.com/mnowak3/ha-compit-c14): integracji HA dla AERO 4A + Nano Color przez magistralę C14 z użyciem konwertera RS-485/Ethernet (USR-DR164), która pokazała, że da się to zrobić lokalnie i przez sieć.

Dziękuję też autorowi [`d-lebed/esphome-awenta-auros`](https://github.com/d-lebed/esphome-awenta-auros) za opis ramki i komend odczytu, zapisu i telemetrii.

Oba pierwsze projekty są na licencji MIT. Ten projekt jest niezależną implementacją pod Nano One v15 (inna mapa rejestrów niż Nano Color 2), a mapa rejestrów i sterowanie opisane w `docs/` pochodzą z własnych testów na sprzęcie.

## Wkład i licencja

Zgłoszenia i poprawki mile widziane, zwłaszcza **potwierdzenia na innych wersjach paneli i sterowników**. Zasady: [CONTRIBUTING.md](CONTRIBUTING.md). Zmiany: [CHANGELOG.md](CHANGELOG.md).

Licencja: MIT, patrz [LICENSE](LICENSE).
