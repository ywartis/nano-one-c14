# Bezpieczeństwo zapisów

- Dodatek jest domyślnie **tylko do odczytu** (`allow_write: false`). Komendy z HA są wtedy odrzucane z wpisem w logu.
- **Kontrola zgodności:** zapis jest dozwolony dopiero po pozytywnym wyniku kontroli rejestrów (patrz niżej). Wyłącza ją tylko opcja `skip_compat_check: true`.
- Po włączeniu zapisu działa **twarda lista dozwolonych adresów i wartości** w `bridge.py` (klasa `WriteTest.ALLOWED` oraz `sched_ok` dla harmonogramu): tryb i strefy, bypass i jego próg (5–20 °C), harmonogram użytkownika, licznik filtra. Nic z menu serwisowego ani instalacyjnego.
- Komendy starsze niż 120 s są pomijane, a odstęp między komendami to co najmniej 10 s. Zapisy są wyłączone podczas skanowania.
- Okno zapisu jest zawsze zamykane, także po błędzie; po zapisie następuje odczyt zwrotny.
- Opcje `scan`, `scan_list`, `write_test`, `window_test` służą do badania i **nie powinny być używane na co dzień**.
- Zanim dodasz kolejne rejestry do listy, potwierdź je na panelu i zapisz poprzednie wartości, by móc je przywrócić.
- Projekt nie jest wspierany przez producenta; sprawdzono go na jednej instalacji.

## Kontrola zgodności z Nano One v15

Zapis jest wykonywany tylko, jeśli po ostatnim pełnym odczycie (co 10 minut i zaraz po starcie) **wszystkie** rejestry z listy poniżej odpowiadają i mają wartości z zakresu:

| Rejestry | Oczekiwany zakres |
|---|---|
| `0x006C` tryb pracy | 0–6 |
| `0x006F–0x0071` strefy | 0–3 |
| `0x0072` tryb bypassu | 0–2 |
| `0x0156` próg bypassu | 0–40 |
| `0x0351` licznik filtra | 0–3650 |
| `0x0017–0x004E` harmonogram (bez rezerwy) | 0–96 |

Wynik widać w encji `sensor.rekuperator_zgodnosc_z_nano_one_v15` (atrybut `problemy` wymienia, co się nie zgadza) i w logu dodatku (`ZGODNOŚĆ …`). Do pierwszej oceny po starcie (zwykle poniżej minuty) polecenia są odrzucane.

**Ograniczenia:** kontrola potwierdza, że rejestry istnieją i mają sensowne wartości, a nie że sprzęt jest identyczny. Inny panel może mieć rejestry w tych samych zakresach i wtedy kontrola go nie wykryje. Jeśli masz inny sprzęt, włączaj zapis dopiero po przeczytaniu [registers.md](registers.md) i porównaniu odczytów z panelem.
