# Wkład

Najbardziej przydatne są:

- **potwierdzenia na innych wersjach** (Nano One inna wersja, Nano Color, AERO 4 inne rewizje): wersje paneli i sterowników, co działa, co nie;
- **nowe rejestry** znalezione skanem różnicowym (patrz `docs/registers.md`);
- poprawki dokumentacji i kart Lovelace.

Zasady dla zapisów:

1. Nowy adres trafia na listę dozwolonych (`WriteTest.ALLOWED` w `bridge.py`) dopiero po potwierdzeniu: zmiana na panelu → skan → zapis → odczyt zwrotny → przywrócenie.
2. Nigdy nie dodawaj zapisu parametrów serwisowych i instalacyjnych (np. typ czujników, parametry nagrzewnic, metody rozmrażania).
3. W zgłoszeniu podaj: model i wersję panelu oraz sterownika, adres rejestru, wartość przed i po, jak sprawdzono.
4. Nie wrzucaj surowych logów magistrali z danymi osobistymi (adresy IP, nazwy, hasła).

5. Po zmianie kart lub `dashboard/dashboard.yaml` uruchom `scripts/sync-addon-assets.sh` (kopia trafia do `c14_mqtt/dashboard/`, bo obraz dodatku buduje się tylko z tego katalogu), podbij `version` w `c14_mqtt/config.yaml` i `scripts/validate.sh`.
