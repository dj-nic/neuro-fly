# Raspberry Pi und Leap Motion: Einrichtungs- und Prüfplan

Stand: 01.12.2026. Am Raspberry Pi 5 (Debian 13, ARM64) wurden Leap Motion
der ersten Generation, NeuroHex und Servo gemeinsam getestet. Den aktuellen
Servo-Teststand und die offenen Prüfungen beschreibt [STATUS.md](../STATUS.md).
Die früheren Diagnoseschritte unten sind für die Fehlersuche erhalten.

## Was für den Leap Motion bekannt ist

Der Leap Motion ist ein optischer Hand- und Fingertracker. Er liefert
Handpositionen und Tracking-Frames, aber keine allgemeine Abstandsmessung wie
ein ToF- oder Ultraschallsensor. Für einen ersten Versuch kann eine definierte
Handbewegung als Annäherungsreiz dienen. Das ist eine technische
Ersatzmessung, kein Nachweis für einen späteren Abstandssensor.

Der Betrieb ist nicht grundsätzlich auf Windows beschränkt. Ultraleap nennt
für Linux offiziell Ubuntu 22.04 auf x86_64. Die LeapC-Dokumentation führt
außerdem SDK-Pfade auf Raspberry Pi OS auf, und das offizielle Python-Binding
kennt Linux ARM. Die dort angegebene Liste vorgefertigter Python-Module für
Linux ARM umfasst in Version 5.17 Python 3.8 bis 3.11. Daraus folgt noch keine
bestätigte Kombination aus Raspberry Pi 5, dessen 64-Bit-OS, installiertem
Tracking-Service, konkretem Leap-Modell und unserem Testsystem mit Python 3.13.

Quellen:

- [Ultraleap: Linux-Unterstützung und Pakete](https://docs.ultraleap.com/linux/index.html)
- [Ultraleap: LeapC-SDK-Pfade einschließlich Raspberry Pi OS](https://docs.ultraleap.com/api-reference/tracking-api/leapc-guide.html)
- [Ultraleap: offizielle LeapC-Python-Bindings, ARM- und Python-Versionen](https://github.com/ultraleap/leapc-python-bindings)
- [Ultraleap: Beispiel für Connection und Tracking-Frames](https://github.com/ultraleap/leapc-python-bindings/blob/main/examples/tracking_event_example.py)

## Reihenfolge für den nächsten Agenten

1. **Pi-Grunddaten sichern.** Raspberry Pi OS 64-Bit verwenden und Ausgabe
   dieser Befehle im Arbeitsbericht festhalten:

   ```bash
   cat /etc/os-release
   uname -a
   uname -m
   python3 --version
   free -h
   df -h /
   ```

   Falls Grundwerkzeuge fehlen, installiere sie über die Paketverwaltung:

   ```bash
   sudo apt update
   sudo apt install git python3 python3-venv python3-dev build-essential pkg-config
   ```

   Erwartete Architektur für 64-Bit-ARM ist meist `aarch64`. OS-Version,
   Python, freien RAM und freien Speicher dokumentieren, bevor Pakete
   installiert werden.

2. **Hardwaremodell identifizieren.** Modell/Generation des Leap-Controllers
   vom Gehäuse oder Beleg ablesen. Unterschiedliche Generationen können
   andere Runtime- und USB-Anforderungen haben. Leap zunächst direkt an einen
   Pi-USB-Port anschließen; bei Verbindungsproblemen einen geeigneten,
   ausreichend versorgten USB-Hub oder ein anderes Kabel gegenprüfen.

   Falls das Projekt noch nicht auf dem Pi liegt, den vorhandenen Checkout
   verwenden oder einmalig klonen:

   ```bash
   mkdir -p ~/projects
   cd ~/projects
   git clone https://github.com/dj-nic/neuro-fly.git
   cd neuro-fly
   ```

   Keine zweite Kopie anlegen, wenn bereits am Repository gearbeitet wird.

3. **USB-Erkennung ohne SDK prüfen.** Im Projektverzeichnis:

   ```bash
   python3 scripts/check_leap_motion.py --verbose-usb
   ```

   Das Skript nutzt nur die Python-Standardbibliothek. Es versucht, bekannte
   Leap/Ultraleap-USB-Einträge zu finden und zeigt System, Architektur,
   Python, SDK-Bibliotheken und `leap`-Binding getrennt an. Wird kein Name
   erkannt, `lsusb` vor und nach dem Anstecken vergleichen. USB-Erkennung
   allein beweist nicht, dass der Tracking-Service funktioniert.

4. **Runtime und SDK nur passend zum Modell installieren.** Vor einer
   Installation prüfen, ob der Hersteller für genau dieses Modell und
   Raspberry Pi OS/ARM-Paketquellen, Runtime und Lizenzbedingungen angibt.
   Keine amd64/Ubuntu-Pakete auf ARM installieren. Die allgemeine Ultraleap-
   Linux-Anleitung nennt Ubuntu x86_64; der Raspberry-Pi-SDK-Pfad allein
   garantiert nicht, dass der Tracking-Service auf dem Pi 5 unterstützt
   wird. EULA und kommerzielle/nichtkommerzielle Nutzungsbedingungen beachten.

5. **Live-SDK-Test durchführen.** Erst wenn Service und offizielle Python-
   Bindings installiert sind, Hand über dem Sensor bewegen und ausführen:

   ```bash
   python3 scripts/check_leap_motion.py --smoke-seconds 10
   ```

   Erfolg bedeutet, dass die LeapC-Verbindung echte Tracking-Frames erhalten
   hat. `0 Hand-Erkennungen` heißt: Frames kommen an, aber während des Tests
   wurde keine Hand getrackt. USB erkannt bei fehlender Runtime, SDK-Bibliothek,
   Binding, Serviceverbindung oder Frames jeweils als eigenen Fehler
   protokollieren. Exitcode `2` bedeutet, dass der angeforderte Live-Test nicht
   bestätigt werden konnte.

6. **Ergebnis pro Ebene festhalten:**

   | Ebene | Nachweis |
   |---|---|
   | USB | Gerät erscheint in sysfs/`lsusb` oder Windows-Geräteliste |
   | Runtime/SDK | LeapC-Bibliothek am installierten Ort gefunden |
   | Python | passendes `leap`-Binding importierbar |
   | Verbindung | Verbindung zum Ultraleap-Tracking-Service geöffnet |
   | Tracking | Tracking-Frames und bei Handbewegung mindestens eine Hand empfangen |
   | Projekt | Leap-Daten speisen den SNN-Pfad und `escape_magnitude` steuert den Mock-Ausgang |

   Nur die letzte Ebene ist ein Projekt-End-to-End-Test. Keine Ebene auf Basis
   eines Screenshots, eines USB-Eintrags oder eines übersprungenen Tests als
   bestanden ausgeben.

7. **Leap-Eingabe an den bestehenden Sensoradapter anbinden.** Zuerst bei
   fester Geräteausrichtung Rohposition, Zeitstempel, Frame-ID, Handanzahl und
   Trackingverlust protokollieren. Dann eine Achse/Kalibrierung für eine
   reproduzierbare Handannäherung auswählen. Koordinatenrichtung nicht
   ungeprüft annehmen. Keine Hand, ungültige oder veraltete Frames müssen einen
   sicheren Nullreiz erzeugen und den Ausgang sperren. Die Ausgabe muss weiter
   vom neuronalen `escape_magnitude` kommen, nicht direkt von einer
   Positionsschwelle.

8. **Falls Runtime nur auf einem Windows-PC funktioniert:** Leap auf dem PC
   betreiben und zunächst nur einen normierten Reiz samt Zeitstempel an den Pi
   übertragen. Auf dem Pi SNN und Ausgang ausführen. Netzwerkverzögerung,
   Verbindungsverlust und veraltete Werte messen und sicher behandeln. Das als
   PC-Sensor/Pi-Ausführung kennzeichnen; es belegt keine direkt am Pi
   angeschlossene Leap-Hardware. Mit der Schule klären, ob diese Aufteilung für
   den Hardwareanteil zählt.

## Pi und neuronaler Kern einrichten

Die getesteten Paketversionen und lokalen Voraussetzungen für den Pi 5
stehen in [STATUS.md](../STATUS.md). Der x86_64-Entwicklungsstand in
`requirements-dev.lock` benötigt auf ARM64 für `ncollpyde` einen Rust-Build,
wenn die Connectome-Daten direkt auf dem Pi abgerufen werden sollen.

1. Vor einer Installation die tatsächlichen Imports von `snn_brain.py` im
   festgehaltenen Referenz-Checkout prüfen. Prüfen, welche Wheels für
   Raspberry Pi OS, ARM64 und die Pi-Python-Version verfügbar sind.
2. Für Pi-Experimente eine eigene virtuelle Umgebung anlegen. Die
   System-Python-Installation nicht überschreiben und nicht `sudo pip`
   verwenden. Beispiel:

   ```bash
   mkdir -p ~/venvs
   python3 -m venv ~/venvs/neuro-fly-pi
   source ~/venvs/neuro-fly-pi/bin/activate
   python -m pip --version
   ```

   Erst nach Prüfung der ARM-Kompatibilität gezielt Pakete in diese Umgebung
   installieren.
3. Daten bevorzugt auf einem Entwicklungsrechner mit dem unveränderten
   Upstream-Skript abrufen und nach einer Integritäts-/Strukturprüfung zum Pi
   übertragen. Keine fremden Connectome-Dateien ins Git-Repository committen.
4. Nur die benötigten Laufzeitpakete installieren; `vfb-connect` und
   Download-/Analysepakete müssen nicht auf dem Pi laufen, wenn die Daten
   übertragen werden.
5. Referenzcommit `5d1052b995db12fa1baf8d42f6a94c3f0695817d` und echte Daten
   verwenden. `scripts/validate_brain.py` ausführen, danach den SNN ohne
   Sensor und Ausgang messen. Import- oder Installationsfehler nicht mit
   Dummy-Daten umgehen.
6. Für denselben Stimulus Initialisierungszeit, Brain-Step-Zeit, CPU, Peak-RAM,
   OS, Python, Architektur und Backend notieren. Simulationszeit von Wandzeit
   trennen. Erst danach Leap-Sensor und physischen Ausgang einzeln prüfen und
   koppeln.

Wenn der Pi-SNN-Test eine ARM-spezifische Abhängigkeitsdatei oder ein
Installationsskript erfordert, diese erst nach erfolgreichem Versuch erstellen
und die nachgewiesenen Paketversionen samt Befehlen in `STATUS.md` festhalten.
Die Sensorwahl bleibt vorläufig; Leap Motion ersetzt nicht automatisch den
noch zu entscheidenden Abstandssensor oder den schulisch geforderten Aktor.

## Live-Demo mit OpenLeap und dem NeuroHex-Kern

Der experimentelle Einstiegspunkt `python -m neuro_fly.leap_demo` verbindet
OpenLeap und Mercury mit dem vorhandenen Annäherungsencoder und NeuroHex.
Er erwartet eine einzelne Hand. Als Eingabe dient die mediane Tiefe
gültiger Gelenke aus den beiden kalibrierten IR-Bildern. Fehlende,
mehrdeutige oder veraltete Messwerte sperren die Ausgabe. Die Demo
protokolliert Refleximpulse über den Mock-Ausgang.

Für den eingerichteten Pi 5 zunächst den Leap mit dem lokalen Gemini-5.17.1-Dienst
kurz initialisieren und den Dienst vor dem OpenLeap-Start beenden. Der
USB-Geräteknoten muss für den aktuellen Benutzer schreibbar sein.
Die virtuelle Umgebung des OpenLeap-Checkouts enthält hier zusätzlich
Brian2 2.10.1, Cython 3.1.3 und NumPy 2.5.4.

```bash
cd ~/neuro-fly
source artifacts/pi5-env.sh
~/openleap-reference/.venv/bin/python -m neuro_fly.leap_demo \
  --openleap ~/openleap-reference \
  --calibration artifacts/openleap/calibration.bin \
  --seconds 25 --report artifacts/leap-project-mock.json
```

Für den Annäherungstest eine offene Hand mit der Handfläche zum Sensor
einige Sekunden im Erfassungsbereich halten, dann zum Sensor bewegen.
Im Bericht stehen sowohl die gültigen Tiefenwerte als auch der tatsächlich
berechnete SNN-Ausgang pro Zyklus. Der Versuch ist noch keine
Abstandskalibrierung oder Messung der Latenz am mechanischen Aktor.

## Start auf dem eingerichteten Pi 5

```bash
cd ~/neuro-fly
bash scripts/start_leap_servo.sh
```

Der Lauf endet mit Strg+C. Das Skript nutzt lokale, nicht versionierte
Abhängigkeiten unter `artifacts/` und den separaten Checkout
`~/openleap-reference`. Dazu gehören der Gemini-5.17.1-Dienst,
gerätebezogene Stereo-Kalibrierung, Mercury-Modelle und die lokal
kompilierten PIO-Bibliotheken und das Programm `servo-continuous`.
Ein frischer Git-Checkout enthält diese Dateien nicht und richtet sie
nicht automatisch ein. Die Kalibrierung gehört zum jeweiligen Leap-Gerät.
Rohbilder, Lizenzdateien, Bibliotheken und lokale Messberichte unter
`artifacts/` werden nicht eingecheckt.

Der dauerhafte PIO-Ausgang wurde nach der Reparatur einzeln über den
Bereich 650–1.090 µs geprüft. Ein längerer gekoppelter Live-Test mit
Leap und dieser Ausgabe steht noch aus. Der Servo hat keine
Positionsrückmeldung; beim Start wird die untere Sollposition angesteuert.

### Belichtung

Das Startskript aktiviert standardmäßig die automatische Belichtung
des OpenLeap-Treibers. Sie beginnt bei 500 µs und passt den Wert anhand
der mittleren IR-Bildhelligkeit an. Die Diagnosen des Treibers stehen in
`artifacts/openleap-driver.log`. Dort zeigen `ae=1` und `exp=...us`
den Automatikmodus und die jeweils ausgegebene Belichtungszeit.

Für einen Vergleich kann ein fester Wert gewählt werden:

```bash
bash scripts/start_leap_servo.sh --exposure-us 500
```

Der Treiber regelt die mittlere Helligkeit des gesamten Bildes, nicht
gezielt die Hand. Seine Automatik verwirft sehr dunkle Bilder als mögliche
LED-Aus-Frames. Bei abrupten Helligkeitsänderungen und heller Bildumgebung
kann die Handerkennung daher trotzdem schwanken.

### Livebild im Browser

Das Startskript zeigt beim Start für jede IPv4-Adresse einen Link wie
`http://192.168.178.91:8765/` an. Die Seite zeigt vergrößerte mittlere
Bildbereiche beider IR-Kameras nebeneinander und aktualisiert das Bild
automatisch. Die Erkennung nutzt entzerrte Bilder und prüft bei Bedarf
zusätzlich einen engeren mittigen Ausschnitt. Hände außerhalb des Ausschnitts
können unentdeckt bleiben. Die Seite ist während des Laufs über das lokale
Netzwerk erreichbar und hat keine Anmeldung.
Beim Beenden wird der Webserver geschlossen. Der Aufruf des regulären
Startskripts startet auch den Servo. Für einen kameraseitigen Test ohne
Servo kann `python -m neuro_fly.leap_demo` mit `--view-port 8765`
und ohne `--servo-executable` gestartet werden.
