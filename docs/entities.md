# Encje

Prefiks `rekuperator` pochodzi z opcji `device_name`.

## Sterowanie (wymaga `allow_write: true`)

| Encja | Typ | Opis |
|---|---|---|
| `select.rekuperator_sterowanie_trybem_wentylacji` | select | Stop, Bieg 1–3, Harmonogram, Święto, Poza domem |
| `select.rekuperator_wydajnosc_strefy_komfort` / `_eko` / `_poza_domem_urlop` | select | STOP, Bieg 1–3 |
| `select.rekuperator_bypass_tryb` | select | Zamknięty, Automatyczny, Otwarty |
| `number.rekuperator_bypass_prog_t_zewnetrznej` | number | 5–20 °C |
| `button.rekuperator_filtr_wymieniony_zeruj_licznik` | button | zapisuje 0 do licznika dni od wymiany filtra (sam zapis działa; wartość 0 nie była jeszcze wpisana na prawdziwym urządzeniu) |
| `sensor.rekuperator_harmonogram_nano` | sensor | stan „OK hh:mm"; atrybut `dni` z harmonogramem; zapis: temat MQTT `c14/rekuperator/harmonogram/set` |
| `sensor.rekuperator_wynik_ostatniego_sterowania_trybem` | sensor | wynik ostatniego polecenia (OK/BŁĄD) |
| `sensor.rekuperator_zgodnosc_z_nano_one_v15` | sensor (diagnostyczny) | `OK` albo `Niezgodne: zapis zablokowany`; atrybuty `problemy` (lista powodów), `liczba_problemow`, `sprawdzenie_pominiete` |

Zapis harmonogramu sprawdzono na jednym rejestrze (patrz `registers.md`). Polecenie harmonogramu (MQTT, JSON):

```json
{"dzien": "pon", "przedzial": 1, "start": "07:00", "koniec": "20:00"}
```

`dzien`: `pon wt sr czw pt sob niedz swieto`; `przedzial`: 1 (linia 1), 2 (linia 2), 3 (poza domem); godziny co 15 min, koniec dnia `24:00`, `00:00`–`00:00` wyłącza przedział.

## Odczyt

| Encja | Opis |
|---|---|
| `sensor.rekuperator_temperatura_{czerpni,nawiewu,wyrzutu,wywiewu,pomieszczenia,zadana}` | temperatury, °C |
| `sensor.rekuperator_bieg`, `_nawiew`, `_wyciag` | bieg oraz nawiew i wyciąg w % |
| `sensor.rekuperator_tryb_wentylacji`, `_stan_pracy` | tekstowy tryb i stan pracy |
| `binary_sensor.rekuperator_bypass`, `_urlop` | klapa bypassu otwarta (z opóźnieniem ok. 40 s), tryb urlopowy |
| `sensor.rekuperator_sprawnosc_odzysku_ciepla` | wyliczona sprawność odzysku, % |
| `sensor.rekuperator_filtr_dni_od_wymiany`, `_dni_do_wymiany` | licznik filtra (do wymiany = `filter_interval` − dni) |
| `sensor.rekuperator_zegar_panelu`, `_dzien_tygodnia_panel` | czas panelu |
| `sensor.rekuperator_nastawa_*` | nastawy wentylatorów i serwisowe odczytane z AERO |

## Diagnostyczne / debug

Surowe pola i ramki (`*_surowe`, `*_hex`, `ostatnia_zmiana_w_ramkach`, pola oznaczone „niepotwierdzone") są w kategorii diagnostycznej, część domyślnie wyłączona. Można je włączyć w *Ustawienia → Encje*.
