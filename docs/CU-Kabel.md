# CU-Kabel: Control Unit per USB anschließen

Diese Anleitung beschreibt den geplanten Eigenbau eines USB-TTL-Kabels zwischen der PC-Unit-Buchse der Carrera Control Unit (CU, 30352 / 20030352) und einem Rechner mit Race Control. Es ist eine Alternative zur originalen Carrera PC-Unit beziehungsweise zum Bluetooth-Adapter AppConnect.

**Stand: Belegung anhand zweier unabhängiger Eigenbau-Dokumentationen abgeglichen. Der Kabelaufbau wurde für dieses Projekt noch nicht am konkreten CU-Exemplar verifiziert.** Carrera selbst sieht für die PC-Schnittstelle die [originale PC-Unit](https://carrera-toys.com/de-eu/products/20030349-pc-unit) vor.

## Teile

- USB-TTL-Adapter mit echtem FTDI-Chip FT232RL und **5-V-UART-Logikpegel** (kein RS-232-Adapter)
- PS/2-Verlängerungskabel (6-polig Mini-DIN, Stecker auf Buchse); gebraucht wird das Stecker-Ende
- Widerstand 1 kΩ (bedrahtet) in der TX-Leitung des Adapters zur Strombegrenzung
- Multimeter, möglichst Oszilloskop mit hochohmigem 10:1-Tastkopf, Lötkolben, Schrumpfschlauch

## Wichtig vorab

- Die PC-Unit-Buchse ist eine 6-polige Mini-DIN-Buchse. Laut Eigenbau-Dokumentation arbeitet die serielle Verbindung mit 5-V-TTL, 19200 Baud, 8N1.
- An einem Kontakt liegt die Versorgungsspannung der CU (ca. 14,8 V bei DIGITAL 132 beziehungsweise ca. 18 V bei DIGITAL 124). Diesen Kontakt niemals mit dem USB-TTL-Adapter verbinden.
- USB-Kabel und AppConnect benutzen dieselbe Buchse. Im Betrieb nur eines der beiden Geräte anschließen; keinen ungeprüften Y-Verteiler verwenden.
- Ein Multimeterwert von 5 V allein identifiziert weder TX noch RX. Ein UART-Ausgang kann im Ruhezustand ebenfalls auf High liegen, ein Eingang kann einen Pull-up haben. Auch eine Messung von 0 V beweist nicht, dass eine Ader unbenutzt ist.
- Der 1-kΩ-Widerstand begrenzt den Strom in der TX-Leitung, ist aber kein vollständiger Überspannungs- oder Verpolschutz. TX/RX deshalb nicht durch Probieren bestimmen.

## 1. Pinbelegung der PC-Unit-Buchse

![Pinbelegung der Carrera CU 30352: Buchse und Stecker, jeweils frontal auf die Kontakte geschaut](CU-Pinbelegung.svg)

**Referenzbelegung** (TX und RX sind aus Sicht der CU benannt):

| Pin | Funktion an der CU | Anschluss am USB-TTL-Adapter |
|---|---|---|
| 1 | TXD (Datenausgang) | RXD |
| 2 | RXD (Dateneingang) | TXD über 1 kΩ |
| 3 | n. c. (laut Referenz unbelegt) | Nicht anschließen |
| 4 | +5 V | Nicht anschließen |
| 5 | GND | GND |
| 6 | CU-Versorgung, ca. 14,8 V / 18 V | Nicht anschließen |

Die Belegung ist nicht vom Hersteller bestätigt. Daher vor dem Verdrahten unbedingt mit der konkreten CU abgleichen. Stecker und Buchse sind bei Frontalansicht spiegelbildlich; die Lötseite des Steckers ist wiederum spiegelverkehrt zur Kontaktseite.

### Referenzfoto

![Beschriftetes Foto der PC-Unit-Buchse von Redlich Electronics](https://redlichelectronics.de/images/PC_Unit.png)

*Extern eingebundenes Referenzfoto: [Redlich Electronics – PC Unit](https://redlichelectronics.de/pc-unit.html). Die obige Zeichnung ist eine eigene schematische Darstellung; die zweite Referenz ist der [Schaltplan Carrera Dynamic Ghostcar von Frank Sautter-Steißlinger (28.06.2022)](https://www.freeslotter.de/gallery/index.php?image/70623-carrera-dynamic-ghostcar-frank-sautter-stei%C3%9Flinger-28-06-2022/=). Beide Darstellungen stimmen bei den sechs Kontakten überein.*

## 2. Kabel vorbereiten und Adern eindeutig zuordnen

1. Die PS/2-Verlängerung so durchschneiden, dass am Stecker-Ende etwa 1 m Kabel bleibt.
2. Alle Adern abisolieren und getrennt halten. Die blanken Enden dürfen sich nicht berühren.
3. **Kabel noch nicht mit CU oder USB verbinden.** Mit der Durchgangsprüfung am abgezogenen Mini-DIN-Stecker jede Ader ihrer tatsächlichen Pinnummer zuordnen. Nicht von den Aderfarben ausgehen.
4. Die Referenzbelegung und Masse an der ausgeschalteten, vom Netzteil getrennten CU prüfen. Erst danach die CU mit ihrem Netzteil einschalten und die Spannungen gegen die verifizierte Masse messen. Erwartet werden an Pin 4 etwa +5 V und an Pin 6 die CU-Versorgung. Den USB-TTL-Adapter dabei nicht anschließen.
5. Die beiden Datenleitungen zusätzlich anhand der konkreten CU-Revision verifizieren, zum Beispiel mit einer hochohmigen Messung der UART-Signale während des Datenaustauschs mit einem funktionsfähigen Originaladapter (AppConnect oder PC-Unit). Nur eine zuvor auf korrekte 1:1-Belegung geprüfte Messabzweigung verwenden; keine zusätzliche sendende Schaltung anschließen. Bei einem netzgeerdeten Oszilloskop zuerst den Massebezug klären, gegebenenfalls differenziell oder mit geeignetem isoliertem Messgerät messen. Eine in Ruhe konstante Spannung reicht nicht als Funktionsnachweis.
6. Bei abweichender Belegung, unklarer Masse oder unbestätigten Datenleitungen abbrechen und die konkrete Hardwareversion klären. CU wieder ausschalten und Netzteil trennen.

Messprotokoll (ausfüllen):

| Pin | Aderfarbe | Spannung gegen verifizierte Masse | Funktion laut Referenz | Verifiziert |
|---|---|---|---|---|
| 1 | | | TXD | |
| 2 | | | RXD | |
| 3 | | | n. c. | |
| 4 | | | +5 V | |
| 5 | | | GND | |
| 6 | | | CU-Versorgung | |

## 3. Adapter einstellen und verdrahten

Erst wenn die Pinbelegung am eigenen Gerät verifiziert ist:

1. Am FTDI-Adapter den UART-Logikpegel auf 5 V einstellen. Anhand der Dokumentation des konkreten Moduls prüfen, ob der Jumper tatsächlich VCCIO (Logikpegel) umschaltet und nicht nur die herausgeführte Versorgung. Siehe [FT232R-Datenblatt](https://www.ftdichip.com/Support/Documents/DataSheets/ICs/DS_FT232R_V212.pdf).
2. Bei ausgeschalteter CU und abgezogenem USB-Stecker die drei Leitungen verdrahten:

   ```text
   Carrera CU                     FTDI USB-TTL (5-V-Logik)
   Pin 1 TXD  ------------------> RXD
   Pin 2 RXD  <----[ 1 kΩ ]------- TXD
   Pin 5 GND  ------------------- GND

   Pin 3, 4 und 6: einzeln isolieren
   FTDI VCC: nicht anschließen
   ```

3. Alle Adern getrennt isolieren und die fertige Verdrahtung nochmals auf Durchgang, Zuordnung und unbeabsichtigte Kurzschlüsse prüfen.

## 4. Am Rechner testen

Erst nach Prüfung der Verdrahtung verbinden. Adapter einstecken und prüfen, ob er erkannt wird:

```bash
ls /dev/ttyUSB*                # z. B. /dev/ttyUSB0
sudo usermod -aG dialout $USER # einmalig, danach ab- und wieder anmelden
```

Ports anzeigen und die CU mit dem Konsolenwerkzeug der App ansprechen (CU eingeschaltet):

```bash
cd backend
uv run python -m app.track.scan
uv run python -m app.track.console --address /dev/ttyUSB0 --mode serial
```

Die Konsole zeigt Timer- und Statusmeldungen der CU und berechnete Rundenzeiten. Mit `--start` drückt sie nach dem Verbinden START.

- **Gültige Meldungen kommen:** Die serielle Verbindung funktioniert.
- **Nichts kommt oder Timeout:** Adapter und CU trennen. Pinzuordnung, Durchgang, Masse, UART-Logikpegel, Port und Zugriffsrechte kontrollieren. Keine unbekannten Adern verbinden und die Kontakte nicht durch Umstecken erraten.

Bei weiterhin unklarer Belegung mit dem Simulator oder einem passenden Originaladapter weiterarbeiten.

## 5. In Race Control verbinden

In der Weboberfläche bei der Verbindung **Serial** wählen, **Scan** drücken, den ermittelten Port (z. B. `/dev/ttyUSB0`) auswählen und **Connect** drücken. Serielle Verbindungen werden nur auf Anforderung aufgebaut, nie automatisch beim Start.

Optional in der `.env`:

```
TRACK_MODE=serial
TRACK_ADDRESS=/dev/ttyUSB0
```

`TRACK_MODE` legt dann den Startmodus fest; verbunden wird trotzdem erst über **Connect**.
