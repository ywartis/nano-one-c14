# Rejestry Nano One v15 (adresy szesnastkowe)

Mapa różni się od katalogu Nano Color 2 (np. rejestry `0x50/0x52/0x53` przyjmują zapis, ale nic nie sterują na Nano One). Stan na jednej instalacji (Nano One v15 + AERO 4A2).

## Sterowanie (zapis z odczytem zwrotnym; wyjątki w uwagach niżej)

| Rejestr | Znaczenie | Wartości |
|---|---|---|
| `0x006C` | tryb pracy | 0 = bieg 3, 1 = bieg 2, 2 = bieg 1, 3 = stop, 4 = harmonogram, 5 = święto, 6 = poza domem |
| `0x006F` | wydajność strefy **komfort** | 0 = STOP, 1–3 = bieg |
| `0x0070` | wydajność strefy **eko** | jak wyżej |
| `0x0071` | wydajność strefy **poza domem / urlop** | jak wyżej |
| `0x0072` | tryb bypassu | 0 = zamknięty, 1 = automatyczny, 2 = otwarty |
| `0x0156` | próg T zewnętrznej pracy bypassu, °C | 5–20 (dodatek nie zapisze nic spoza tego zakresu) |
| `0x0351` | dni od wymiany filtra | zapis 0 = reset po wymianie (zapis sprawdzono wartościami 16 i 17; **zera nie wpisywano**) |

## Harmonogram `0x0017–0x004E`

8 bloków po 7 rejestrów: pon `0x17`, wt `0x1E`, śr `0x25`, czw `0x2C`, pt `0x33`, sob `0x3A`, niedz `0x41`, święto `0x48`.
W bloku: `[linia 1 start, linia 1 koniec, linia 2 start, linia 2 koniec, poza domem start, poza domem koniec, (rezerwa)]`.
Wartości w kwadransach od północy: 0–96 (96 = 24:00); `0 – 0` = przedział wyłączony. Rejestr rezerwowy (siódmy) nie jest zapisywany. Odczyt całego tygodnia zgadza się z panelem; zapis sprawdzono na jednym rejestrze (`0x0049`, święto, zmiana i przywrócenie). Zapis dwóch rejestrów przedziału naraz z karty nie był jeszcze próbowany na żywo.

## Tylko odczyt (wybrane)

| Rejestry | Znaczenie |
|---|---|
| `0x0074`, `0x0078–0x007F` | nastawy serwisowe i wentylatorów (m.in. bieg 1–3 w %, wietrzenie, T nawiewu min/max, wybieg) |
| `0x0100–0x017F` | konfiguracja i etykieta „COMPIT1_" |
| `0x022C–0x0278` | etykiety „MIESZACZ 1–4" |

Przestrzeń `0x0000–0x07FF` została przeskanowana w całości (większość adresów zwraca `−1`, czyli „brak rejestru"). W zakresie `0x0800–0x0BFB` urządzenie nie odpowiadało na zapytania (`brak odpowiedzi`), a dalszej części (`0x0BFC–0x0FFF`) nie skanowano. **Nie znaleziono**: interwału wymiany filtra, wietrzenia, GWC.

## Jak szukać kolejnych rejestrów

Różnicowo: zmień **jedną** nastawę na panelu, przeskanuj `R` (dodatek: opcje `scan` i `scan_list`, np. `"3,4,6f,70"` albo `wide`), porównaj z poprzednim skanem. Zmiana pojedynczego rejestru wskazuje adres. Potwierdź zapisem wartości z odczytem zwrotnym i przywróć stan.
