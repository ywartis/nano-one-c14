# Sprzęt

Rekuperator: **Compit AERO 4A2** z panelem **Nano One** (RS-485, magistrala C14, 9600 8N1). Panel i sterownik są połączone dwoma przewodami A/B. Dodatek podłącza się do tej magistrali przez adapter RS-485 w jednym z dwóch wariantów.

## Podłączenie elektryczne (oba warianty)

- Adapter podłącz **równolegle** do linii A/B (przy panelu lub przy AERO), z zachowaniem biegunowości. Wspólna masa jest zalecana przy USB–RS-485.
- Dodatek nadaje tylko w ciszy po ramce `F0 44` (patrz [protocol.md](protocol.md)). Do samego odczytu nie jest potrzebne sterowanie linią DE/RE poza tym, co robi adapter. **Do zapisu adapter musi sam przełączać kierunek** (typowe adaptery USB–RS-485 i konwertery sieciowe robią to automatycznie; w „surowym" module TTL ↔ RS-485 trzeba samemu sterować DE/RE).

## Wariant A: USB–RS-485

1. Wepnij adapter (np. CH340) do hosta HA.
2. Ustaw `device: /dev/ttyUSB0`, a lepiej stałą ścieżkę `/dev/serial/by-id/usb-...` (nazwa nie zmienia się po restarcie ani przy kilku adapterach). Listę portów zobaczysz w *Ustawienia → System → Sprzęt → Wszystkie urządzenia*.
3. `baudrate: 9600`.

## Wariant B: konwerter RS-485/Ethernet (IP)

Przykład: **Waveshare 2-CH RS485 TO ETH (B)**.

1. Nadaj konwerterowi adres IP w swojej sieci (każdy kanał ma własne ustawienia; przy dwóch kanałach nadaj im **różne** adresy/porty).
2. Dla kanału rekuperatora ustaw: tryb pracy **TCP Server**, 9600 8N1, transparentna transmisja. **Wyłącz** konwersję Modbus TCP ↔ RTU i „Multi-host".
3. Kanał obsługuje **jednego klienta TCP** naraz: zamknij inne programy podłączone do tego portu (np. narzędzie konfiguracyjne), zanim uruchomisz dodatek.
4. W dodatku: `device: socket://ADRES_IP:PORT`.
5. Zasilanie: 12 V z zasilacza (jeśli używasz PoE, sprawdź, czy przełącznik faktycznie je dostarcza; autor zasilał moduł z zasilacza 12 V).

## Co zostało sprawdzone

| Wariant | Odczyt | Zapisy |
|---|---|---|
| A: USB–RS-485 | tak (początek projektu) | nie testowano na tym adapterze |
| B: Waveshare 2-CH RS485 TO ETH (B), IP | tak | tak: tryb, strefy, harmonogram, bypass, próg bypassu, licznik filtra |

Zapisy powinny działać tak samo na USB (ten sam kod, ten sam protokół), ale nie były tam sprawdzane.

## Wietrzenie

Wietrzenie w tej instalacji jest przypisane do wejścia **DI2** AERO (zwarcie styków); do sterowania z HA potrzebny byłby przekaźnik równolegle do DI2.
