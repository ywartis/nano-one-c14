# C14 Rekuperator MQTT

Dodatek czyta magistralę Compit C14 (Nano One + AERO 4A2), publikuje encje do MQTT (discovery) i opcjonalnie wysyła polecenia.

| Opcja | Znaczenie |
|---|---|
| `device` | USB: `/dev/ttyUSB0` lub `/dev/serial/by-id/...`; IP: `socket://IP:PORT` (patrz `docs/hardware.md`) |
| `baudrate` | 9600 |
| `device_name` | nazwa urządzenia w HA, wpływa na identyfikatory encji (`*.rekuperator_*`) |
| `auto_setup` | kopiuje karty do `/config/www/`, rejestruje zasoby i tworzy dashboard „Rekuperator” (domyślnie `true`) |
| `reset_dashboard` | jednorazowo nadpisuje ten dashboard wersją z dodatku |
| `skip_compat_check` | pomija kontrolę zgodności przed zapisem (tylko dla zweryfikowanego sprzętu) |
| `allow_write` | `false` = tylko odczyt (domyślnie); `true` = sterowanie z HA (patrz `docs/safety.md`) |
| `filter_interval` | interwał wymiany filtra z panelu (dni), do wyliczenia „dni do wymiany" |
| `min_interval` | minimalny odstęp publikacji pomiarów (s) |
| `log_changes` | zapis zmian pól do `/share/c14_zmiany.jsonl` |
| `scan`, `scan_list`, `write_test`, `window_test` | narzędzia do badania rejestrów; nie używać na co dzień |

Dokumentacja: `../docs/`.
