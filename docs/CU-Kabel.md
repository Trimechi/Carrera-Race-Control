# CU-Kabel: Control Unit per USB anschließen

Diese Anleitung beschreibt ein selbst gebautes Kabel zwischen der PC-Unit-Buchse der Carrera Control Unit (CU) und einem Rechner mit Giebelring. Es ersetzt die originale Carrera PC-Unit und den Bluetooth-Adapter AppConnect.

## Teile

- USB-TTL-Adapter mit echtem FTDI-Chip FT232RL, umschaltbar auf 5 V
- PS/2-Verlängerungskabel (6-polig Mini-DIN, Stecker auf Buchse); gebraucht wird das Stecker-Ende
- Widerstand 1 kΩ (bedrahtet) als Schutz in der TX-Leitung
- Multimeter, Lötkolben, Schrumpfschlauch

## Wichtig vorab

- Die PC-Unit-Buchse der CU ist eine 6-polige Mini-DIN-Buchse (wie PS/2). Sie überträgt seriell mit 5-V-Pegel, 19200 Baud, 8N1.
- Auf einem Pin der Buchse liegt die Fahrspannung (etwa 15 V oder mehr). Diese Ader darf nie an den Adapter.
- Die Pinbelegung ist nicht sicher dokumentiert. Eine Forenangabe nennt Pin 1 TXD, Pin 2 RXD, Pin 4 5 V und Pin 5 GND; eine andere Quelle nennt an Pin 5 die Trafospannung. Deshalb wird jede Ader vor dem Anschließen gemessen.
- Kabel und AppConnect stecken in derselben Buchse. Es geht immer nur eins von beiden.

## 1. Kabel vorbereiten

1. Die PS/2-Verlängerung so durchschneiden, dass am Stecker-Ende etwa 1 m Kabel bleibt.
2. Alle Adern abisolieren. Die blanken Enden dürfen sich nicht berühren.

## 2. Adern durchmessen

Die Pinnummern werden nicht gebraucht. Jede Ader wird über ihre Funktion bestimmt.

1. **GND finden:** CU aus, Stecker in die PC-Unit-Buchse. Mit der Durchgangsprüfung die Ader suchen, die mit der Bahnmasse (Minus an der Schiene) verbunden ist.
2. **Spannungen messen:** CU einschalten. Jede Ader gegen GND messen und Farbe und Spannung notieren:

   | Messwert | Bedeutung | Vorgehen |
   |---|---|---|
   | etwa 15 V oder mehr | Fahrspannung | sofort isolieren, nie anschließen |
   | etwa 5 V | TX, RX oder 5-V-Versorgung | Kandidat für den Adapter |
   | 0 V | unbenutzt | isolieren |

3. CU wieder ausschalten.

Messprotokoll (ausfüllen):

| Aderfarbe | Spannung gegen GND | Funktion |
|---|---|---|
| | | GND |
| | | |
| | | |
| | | |
| | | |
| | | |

## 3. Adapter einstellen und verdrahten

1. Jumper am FTDI-Adapter auf **5 V** stellen.
2. **GND** des Adapters an die GND-Ader.
3. **RX** des Adapters an einen 5-V-Kandidaten.
4. **TX** des Adapters über den **1-kΩ-Widerstand** an einen anderen 5-V-Kandidaten. Der Widerstand schützt den Adapter, falls die Ader die 5-V-Versorgung ist.
5. **VCC** des Adapters bleibt frei. Alle übrigen Adern isolieren.

Erst provisorisch verbinden (Klemme, Steckbrett), löten erst nach dem erfolgreichen Test.

## 4. Am Rechner testen

Adapter einstecken und prüfen, ob er erkannt wird:

```bash
ls /dev/ttyUSB*                # sollte /dev/ttyUSB0 zeigen
sudo usermod -aG dialout $USER # einmalig, danach ab- und wieder anmelden
```

Ports anzeigen und die CU mit dem Konsolenwerkzeug der App ansprechen (CU eingeschaltet):

```bash
cd backend
uv run python -m app.track.scan
uv run python -m app.track.console --address /dev/ttyUSB0 --mode serial
```

Die Konsole zeigt jede Timer- und Statusmeldung der CU und berechnete Rundenzeiten. Mit `--start` drückt sie nach dem Verbinden START.

- **Meldungen kommen:** Das Kabel funktioniert. Der 1-kΩ-Widerstand darf drin bleiben, er stört bei 19200 Baud nicht.
- **Nichts kommt oder Timeout:** RX und TX am Adapter tauschen oder den anderen 5-V-Kandidaten nehmen. Mit dem Widerstand in der TX-Leitung schadet das nicht.

Danach die Belegung ins Messprotokoll eintragen und das Kabel sauber löten und mit Schrumpfschlauch isolieren.

## 5. In Giebelring verbinden

In der Weboberfläche bei der Verbindung **Serial** wählen, **Scan** drücken, `/dev/ttyUSB0` auswählen und **Connect** drücken. Serielle Verbindungen werden nur auf Anforderung aufgebaut, nie automatisch beim Start.

Optional in der `.env`:

```
TRACK_MODE=serial
TRACK_ADDRESS=/dev/ttyUSB0
```

`TRACK_MODE` legt dann den Startmodus fest; verbunden wird trotzdem erst über **Connect**.
