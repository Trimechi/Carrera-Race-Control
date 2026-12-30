# Race Control auf dem iMac installieren

Für den 21,5"-iMac Late 2012 mit SSD. Danach gilt:

- Der iMac startet beim Einschalten direkt in Race Control, im Vollbild und ohne Passwort.
- Die Kinder kommen nur an Race Control. Einstellungen, Strecke und Garage schützt die Rennleiter-PIN.
- Auf den normalen Desktop kommst du mit **Strg+Alt+J** und deinem Passwort.
- Handys, Tablets und andere Rechner im Heimnetz öffnen Race Control im Browser.

Plane etwa eine Stunde ein. Du brauchst einen USB-Stick ab 8 GB, ein LAN-Kabel und am besten eine USB-Tastatur.

## 1. Daten sichern

Die Installation löscht den iMac vollständig, auch macOS. Sichere vorher alles, was du behalten willst.

Vom Tuxedo kannst du Strecke, Fahrer und Einstellungen mitnehmen: Öffne dort Race Control, gehe auf **Event** und exportiere die Daten als Datei. In Schritt 6 spielst du sie wieder ein. Der Rennverlauf ist darin nicht enthalten.

## 2. Linux Mint installieren

1. Lade auf dem Tuxedo **Linux Mint, Xfce Edition** von linuxmint.com und schreibe die Datei mit balenaEtcher auf den Stick. Der Stick wird dabei gelöscht.
2. Stecke Stick und LAN-Kabel in den iMac. Schalte ihn ein, halte sofort **Alt** gedrückt und wähle **EFI Boot**.
3. Prüfe im gestarteten Mint Bild und Ton. WLAN ist jetzt noch nicht wichtig.
4. Starte **Install Linux Mint** und wähle:
   - Sprache und Tastatur: Deutsch
   - Multimedia-Codecs installieren: ja
   - **Festplatte löschen und Linux Mint installieren**
   - Name des Rechners: `race-control`
   - dein eigener Benutzer mit einem Passwort, das die Kinder nicht kennen
   - **Passwort zum Anmelden abfragen**, nicht „Automatisch anmelden“
5. Starte neu und ziehe den Stick ab.

## 3. Updates und Treiber

1. Öffne die **Aktualisierungsverwaltung**, installiere alles und starte neu.
2. **WLAN:** Öffne die **Treiberverwaltung** und wähle den Broadcom-Treiber, falls sie einen anbietet. Bietet sie keinen an, zeigt dir dieser Befehl den Chip:

   ```bash
   lspci -nn | grep -i network
   ```

   Bei einem BCM4331 hilft meistens `sudo apt install firmware-b43-installer` und ein Neustart. Für die Bahn ist das LAN-Kabel ohnehin die zuverlässigere Wahl.
3. **Grafik:** Läuft das Bild sauber, ändere nichts. Nur bei Bildfehlern probierst du den NVIDIA-Treiber aus der Treiberverwaltung.

## 4. Feste Adresse vergeben

Gib dem iMac im Router eine feste IP-Adresse, damit die anderen Geräte ihn immer unter derselben Adresse finden. Mach das **vor** dem nächsten Schritt: Das Skript trägt die aktuelle Adresse als erlaubt ein.

## 5. Race Control einrichten

Öffne ein Terminal und führe nacheinander aus:

```bash
sudo apt install -y git
git clone https://github.com/Trimechi/Carrera-Race-Control.git
cd Carrera-Race-Control
sudo ./kiosk/install.sh
```

Das Skript fragt am Anfang nach:

- der **Rennleiter-PIN** (4 bis 12 Ziffern, zweimal). Beim Tippen erscheint nichts, das ist normal.
- dem **ElevenLabs-Schlüssel**. Lässt du ihn leer, spricht die kostenlose Piper-Stimme.
- dem **OpenRouter-Schlüssel**. Damit schreibt eine KI die Kommentare. Lässt du ihn leer, nimmt die App fertige Sätze.

Der Rest läuft allein und dauert einige Minuten. Am Ende stehen die Adressen für die anderen Geräte. Starte dann neu:

```bash
sudo reboot
```

## 6. Erster Start

1. Race Control erscheint im Vollbild. Stelle oben rechts die Sprache auf **DE**. Dafür wird nach der PIN gefragt.
2. Tippe oben auf **Rennleiter**, um zu entsperren, und stelle in den Einstellungen die Kommentarsprache ein.
3. Willst du die Daten vom Tuxedo übernehmen, öffne Race Control **dort** im Browser unter der Adresse des iMac, zum Beispiel `http://race-control.local:8000`. Unter **Event** importierst du die Datei aus Schritt 1.
4. Mit OpenRouter-Schlüssel: Wähle in den Einstellungen unter **Kommentar** den KI-Anbieter **OpenRouter** und ein Modell, drücke **Testen** und speichere.
5. Tippe auf **Wieder sperren**.

**Control Unit anschließen:** Wähle auf der Übersicht Bluetooth oder Seriell, drücke **Suchen**, wähle das Gerät und **Verbinden**. Nach jedem Einschalten muss einmal **Verbinden** gedrückt werden, das geht ohne PIN.

## Was die PIN schützt

| Ohne PIN möglich | Nur mit PIN |
|---|---|
| Mit der Bahn verbinden | Einstellungen, auch Autonamen und Sprache |
| Rennen starten, stoppen, zurücksetzen | Strecke zeichnen, ändern, löschen |
| Pace Car, Abflug melden | Garage und Fahrwerte der Autos |
| „Wer fährt?“ zuordnen | Fahrer anlegen, ändern, löschen |
| Event starten, nächste Session | Event-Programme bearbeiten |
| Kommentar stumm schalten | Import, Export, Rekorde löschen |

Gestoppte und zurückgesetzte Rennen sind bewusst nicht geschützt. Nach 10 Minuten ohne Änderung sperrt sich die App selbst. Nach 5 falschen PINs muss das Gerät eine Minute warten.

## Bedienung

| Was | Wie |
|---|---|
| Auf deinen Desktop | **Strg+Alt+J**, dein Konto wählen, Passwort eingeben |
| Zurück zu Race Control | Abmelden, dann am Anmeldebildschirm **Carrerabahn** wählen, oder neu starten |
| Ausschalten | Einschaltknopf kurz drücken |
| Im Internet surfen | auf deinem Desktop mit **Chromium**. Firefox zeigt auf diesem Rechner nur Race Control. |
| App aktualisieren | `sudo race-control-update` |
| App neu starten | `sudo systemctl restart race-control` |

**PIN ändern oder vergessen:** Führe `sudo ./kiosk/install.sh` noch einmal aus und gib eine neue PIN ein. Das ist auch richtig, wenn sich die IP-Adresse geändert hat. Daten und Einstellungen bleiben erhalten.

**Kiosk wieder abschalten:** `sudo ./kiosk/install.sh --remove`

Die Befehle mit `./kiosk/install.sh` führst du im Ordner `Carrera-Race-Control` aus. Hole dort vorher mit `git pull` den neuesten Stand.

## Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| Bildschirm bleibt nach dem Start dunkel | Einige Sekunden warten, Race Control startet noch. Sonst **Strg+Alt+J**, anmelden und `journalctl -u race-control -n 50` ansehen. |
| Strg+Alt+J reagiert nicht | **Strg+Alt+F3** öffnet eine Textanmeldung. Melde dich an und schalte den Kiosk ab (siehe oben). |
| Andere Geräte zeigen „Invalid host header“ | Die Adresse hat sich geändert. Skript noch einmal ausführen. |
| Andere Geräte finden den iMac nicht | IP-Adresse statt `race-control.local` verwenden. Prüfen, ob das Gerät in einem anderen Netz oder VLAN ist und der Router Port 8000 dorthin durchlässt. |
| Serielles Kabel wird nicht gefunden | Kabel abziehen, neu einstecken und wieder auf **Suchen** drücken. |
| Kein Ton | Lautstärketasten der Tastatur drücken, auch die Stummtaste. Danach in Race Control Kommentar und Lautstärke prüfen. |
| Kamera oder Mikrofon geht am Handy nicht | Browser erlauben das ohne HTTPS nur am iMac selbst. |

## Grenzen

- Der Schutz ist für Kinder und Gäste gedacht. Wer den iMac von einem USB-Stick startet, kommt daran vorbei.
- Die Verbindung im Heimnetz ist nicht verschlüsselt. Gib Port 8000 nie im Router nach außen frei, von unterwegs geht es über dein VPN.
- Stellst du das GitHub-Repo später auf privat, braucht der iMac für Updates einen eigenen Zugang (Deploy-Key).
