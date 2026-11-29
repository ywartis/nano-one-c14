# Bezpieczeństwo zapisów

- Dodatek jest domyślnie **tylko do odczytu** (`allow_write: false`). Komendy z HA są wtedy odrzucane z wpisem w logu.
- Po włączeniu zapisu działa **twarda lista dozwolonych adresów i wartości** w `bridge.py` (klasa `WriteTest.ALLOWED` oraz `sched_ok` dla harmonogramu): tryb i strefy, bypass i jego próg (5–20 °C), harmonogram użytkownika, licznik filtra. Nic z menu serwisowego ani instalacyjnego.
- Komendy starsze niż 120 s są pomijane, a odstęp między komendami to co najmniej 10 s. Zapisy są wyłączone podczas skanowania.
- Okno zapisu jest zawsze zamykane, także po błędzie; po zapisie następuje odczyt zwrotny.
- Opcje `scan`, `scan_list`, `write_test`, `window_test` służą do badania i **nie powinny być używane na co dzień**.
- Zanim dodasz kolejne rejestry do listy, potwierdź je na panelu i zapisz poprzednie wartości, by móc je przywrócić.
- Projekt nie jest wspierany przez producenta; sprawdzono go na jednej instalacji.
