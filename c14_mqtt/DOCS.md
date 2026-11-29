# C14 Rekuperator MQTT: dokumentacja

Dodatek czyta magistralę Compit C14 (panel **Nano One v15** + sterownik **AERO 4A2**), publikuje encje do MQTT (discovery) i opcjonalnie wysyła polecenia. Status: **beta** (sprawdzone na jednej instalacji).

## Szybki start
1. Zainstaluj **broker MQTT** (dodatek „Mosquitto broker") i integrację MQTT.
2. Podłącz adapter RS-485 równolegle do linii A/B magistrali C14 (USB–RS-485 albo konwerter RS-485/Ethernet).
3. W *Konfiguracji* ustaw `device`: `/dev/ttyUSB0` (lub `/dev/serial/by-id/…`) albo `socket://ADRES_IP:PORT`.
4. Uruchom. W logu: `Nasłuch … [TCP …]` lub `[port szeregowy …]`, a po chwili `ZGODNOŚĆ OK`.
5. W pasku bocznym pojawi się dashboard **Rekuperator** (opcja `auto_setup`).
6. **Sterowanie:** ustaw `allow_write: true` (domyślnie dodatek tylko czyta). Zapis zadziała tylko, jeśli kontrola zgodności z Nano One v15 przejdzie.

## Opcje
| Opcja | Znaczenie |
|---|---|
| `device` | port szeregowy lub `socket://IP:PORT` |
| `baudrate` | 9600 |
| `device_name` | nazwa urządzenia (prefiks encji) |
| `allow_write` | `true` włącza sterowanie z HA |
| `skip_compat_check` | pomija kontrolę zgodności przed zapisem (tylko dla zweryfikowanego sprzętu) |
| `filter_interval` | interwał wymiany filtra z panelu, dni |
| `auto_setup`, `reset_dashboard` | automatyczna konfiguracja i reset dashboardu Lovelace |
| `min_interval`, `log_changes` | odstęp publikacji, zapis zmian do `/share` |
| `scan`, `scan_list`, `write_test`, `window_test` | narzędzia badawcze, nie używać na co dzień |

Pełna dokumentacja, mapa rejestrów, bezpieczeństwo i rozwiązywanie problemów: https://github.com/ywartis/nano-one-c14
