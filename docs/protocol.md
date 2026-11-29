# Protokół C14 (Compit, RS-485)

Zbadany pasywnie i przez zapisy na Nano One v15 + AERO 4A2. Szybkość 9600 8N1, magistrala półdupleksowa.

## Ramka

30 bajtów: `f[0]` = `0x80 + adres`, `f[1]` komenda/podtyp, `f[2]` suma kontrolna, `f[3]` nadawca, `f[4..28]` dane, `f[29]` = `0x23`.
Suma kontrolna: `f[2] = (f[0] + f[1] + sum(f[3..28]) + 0x23) & 0x7F`. Wszystkie bajty danych mają bit 7 = 0 (wartości 0–127).

Liczby 16-bitowe: `wartość = wysoki * 128 + niski`. Temperatury w rejestrach: `(wartość − 2000) / 10`, inne wartości z tą samą bazą `2000` (patrz rekordy niżej).

## Okno magistrali

Panel (adres `0x70`) co kilka sekund wysyła `F0 44 29 …` i po nim zapada ok. 880 ms ciszy. Tylko w tej ciszy wolno nadawać. Każde zapytanie trzeba wysłać po 20–100 ms od końca ramki `F0 44`.

## Odczyt rejestrów (`R`, 0x52)

Zapytanie: ramka z komendą `R` i do 6 adresów (2 B każdy). Odpowiedź `F0 72 …` zawiera rekordy po 4 B: adres (2 B) i wartość (2 B, baza 128 + `2000`).
Wartość `−1` (po odjęciu bazy) oznacza „rejestr nie istnieje". Pole wypełniające to `00 00 0F 50`.

## Zapis (`W`, 0x57) – „otwarte okno"

Wzorzec z projektu [`piotremis/aero-c14`](https://github.com/piotremis/aero-c14) (Piotr Misztala):

1. Po `F0 44` odczekaj ok. 60 ms i wyślij ramkę otwarcia okna: `E4 45 34 70 78` + 24 × `00` + `23` (z sumą kontrolną).
2. Poczekaj do ok. 1 s na potwierdzenie `F0 65 21 29 00 …`.
3. Wyślij ramkę `W` z maksymalnie 6 rekordami (adres + wartość).
4. Poczekaj ok. 0,6 s na echo `F0 77 …`.
5. Zamknij okno: `E4 45 3C 70 00` + 24 × `00` + `23`. **Zawsze**, także po błędzie.
6. Odczytaj rejestr `R` w kolejnym oknie, aby potwierdzić wartość (odczyt zwrotny).

Dodatek wysyła maks. jedną komendę na 10 s i odrzuca komendy starsze niż 120 s.

## Ramka panelu i AERO (odczyt pasywny)

Wartości biegu, trybu, temperatur, bypassu itd. publikowane przez dodatek pochodzą z ramek `F0 …` panelu i AERO; mapa pól jest w kodzie (`decode` w `c14_mqtt/bridge.py`): m.in. panel `f[27] & 7` = tryb pracy, AERO `f[28] & 0x20` = bypass otwarty (z opóźnieniem klapy ok. 40 s), temperatury `(wartość − 2000)/10` lub `f[…] − 40`.

## Źródła

- [`piotremis/aero-c14`](https://github.com/piotremis/aero-c14), autor Piotr Misztala (okno zapisu, katalog rejestrów Nano Color 2),
- [`mnowak3/ha-compit-c14`](https://github.com/mnowak3/ha-compit-c14), autor Michał Nowak (integracja AERO 4A + Nano Color przez C14 i konwerter RS-485/Ethernet),
- `d-lebed/esphome-awenta-auros` (opis ramki i komend R/W/T),
- instrukcje producenta Nano One v15 i AERO 4A.
