# Projektstand und offene Aufgaben

**Projektvorstellung:** Eine PowerPoint für eine FAE-Klasse fasst den dokumentierten
Aufbau, den Datenfluss, die Tests und die offenen Prüfungen zusammen. Die erweiterte
Fassung erläutert zusätzlich die Entstehung des MaleCNS-Konnektoms und den Weg vom
Sensor zum Aktor. Die nach Bewertungsbogen überarbeitete Fassung enthält eine
Einstiegsfrage, eine Ablaufgrafik, eine Platzhalterfolie für ein noch
bereitzustellendes Demo-Video und Sprecher-Notizen mit einer Aufteilung auf drei
vortragende Personen. Eine weitere Fassung ergänzt die Kursvorgaben zu Zeitplan,
Anschlussübersicht, Eigen- und Fremdanteilen sowie Tests und ist auf einen Vortrag
von 10–15 Minuten ausgelegt. Das Demo-Video liegt noch nicht im Repository.

**Mechanikentwurf vom 19.11.2026:** Die [3D-Druckdateien und CAD-Quellen](hardware/NeuroFly/README.md) enthalten einen MG996R-Schwenkarm und einen modularen Sensorträger. Der Aufbau mit MG996R und Pi 5 wurde inzwischen praktisch getestet. Details und verbleibende Prüfungen stehen unten.

## Leap-Zoom · 08.12.2026

Die Browseransicht zeigt einen vergrößerten mittleren Ausschnitt. Die
Stereoerkennung verwendet weiterhin den bisherigen mittleren Ausschnitt
und versucht bei fehlender Hand einen engeren mittigen Ausschnitt. Die
Gelenkpunkte werden für die Triangulation in das volle entzerrte Bild
zurückgerechnet. Die gespeicherte Stereoaufnahme lieferte weiterhin
eine Tiefenschätzung von etwa 319 mm. Ein HTTP-Test bestätigte den
Live-Bildausschnitt mit angeschlossenem Leap, ohne Servo. Eine bessere
Erkennung bei größerem Handabstand wurde noch nicht live belegt.

## Leap-Liveansicht · 08.12.2026

Das Startskript zeigt die lokale IP-Adresse und den Link zu Port 8765.
Der integrierte HTTP-Server zeigt die aktuellen IR-Bilder beider Augen
und stoppt mit dem Programm. Er speichert keine Bilder und ist im lokalen
Netz ohne Anmeldung erreichbar. Ein Test mit dem echten Leap und
Mock-Ausgang lieferte ein JPEG über localhost und HTTP 200 über die
WLAN-IP. Die Handtiefe wurde bei diesem Lauf nicht erkannt. Der Servo
wurde nicht angesteuert. 37 Unit-Tests bestanden.

## Automatische Leap-Belichtung · 08.12.2026

Der Live-Einstiegspunkt aktiviert standardmäßig die vorhandene
Auto-Exposure-Regelung von OpenLeap mit einem Startwert von 500 µs.
Ein explizites `--exposure-us` wählt weiterhin feste Belichtung.
Im 15-Sekunden-Test mit echtem Leap und Mock-Ausgang kamen 115 Frames
und drei Tiefenwerte an. Im separaten Treiber-Lauf meldete die Diagnose
`ae=1` und 8.000 µs, das Regelungsmaximum. Ein Vergleich bei
wechselnder Raumhelligkeit und ein gekoppelter Servo-Lauf stehen aus.
Die Regelung nutzt die mittlere IR-Bildhelligkeit und verwirft stark
abgedunkelte Frames. Das kann bei schnellen Lichtänderungen und hellen
Bildbereichen die Erkennung beeinflussen.

## Servo-Diagnose · 01.12.2026

Nach Schäden durch unerwartetes Absinken wurde festgestellt, dass die
bisherige Servoausgabe nach jedem 100-ms-Schritt GPIO18 freigab und
in der unteren Position kein Haltesignal sendete. Die tatsächliche
Ursache der Bewegung ist dadurch nicht bewiesen. Die Software hat keine
Positionsrückmeldung und kennt beim Start die mechanische Lage nicht.
Die Versorgungsspannung des externen Servo-Netzteils wurde nicht gemessen.

Die Servoausgabe wurde auf einen dauerhaft laufenden PIO-Prozess
umgestellt. Während des Betriebs sendet er bei 50 Hz fortlaufend einen
Sollwert zwischen 650 und 1.090 µs, auch in der unteren Position.
Steuerwerte außerhalb der Grenzen führen zum Abbruch. Fehlende
Bestätigungen und ein beendeter PWM-Prozess werden als Fehler gemeldet.
Beim normalen Beenden wird das Signal abgeschaltet. Start- und
Fehlerverhalten sind mit einem simulierten PWM-Prozess geprüft.
Am 01.12.2026 wurde der reparierte Aufbau mit dem neuen PIO-Prozess
getestet. Die Steuerung gab 650 → 1.090 → 650 µs aus. Der Nutzer
bestätigte, dass der Arm beide Positionen erreichte und beim Halten
sowie nach dem Abschalten frei von der Schraube blieb. Die tatsächliche
Ursache der vorherigen Aussetzer bleibt offen. Ein längerer Live-Test
mit Leap und dem neuen PWM-Prozess steht noch aus.

## Servo-Kalibrierung am Pi 5 · 28.11.2026

Der MG996R ist als Positionsservo an BCM-GPIO18 angeschlossen. Das
Servo-Netzteil hat eine gemeinsame Masse mit dem Pi. Getestet wurde
mit 50 Hz. Größere Impulsbreiten bewegen den Arm nach oben.

| Position | Impulsbreite |
| :--- | ---: |
| Untere Arbeitsposition | 650 µs |
| Oberer maximaler Sollwert | 1.090 µs |

Die Werte gelten für das neu aufgesetzte Servohorn. Schrauben begrenzen
den Bewegungsweg nach unten und oben. Mit Software-PWM zitterte der
Servo auch in der Mitte. Beim Vergleich mit hardwaregetakteten
50-Hz-Impulsen (RP1 PIO) war der Lauf laut Beobachtung bei 1.120, 860
und 600 µs ruhig. Danach wurde die Untergrenze auf 620 µs angehoben.
Der Pi hat den neuen Wert mit RP1 PIO für fünf Sekunden ausgegeben.
Dabei fuhr der Arm laut Beobachtung sauber zur unteren Position und
hielt sie ohne sichtbares Zittern.

## Erster Pi-5-Testaufbau · 24.11.2026

- Raspberry Pi 5 Model B Rev 1.1, Debian 13 (Trixie), ARM64, Kernel
  `6.18.50+rpt-rpi-2712`, Python 3.13.5 und 8 GB RAM.
- Der Leap Motion der ersten Generation ist per USB angeschlossen
  (`f182:0003`, Produktname `Leap Dev Kit`). Laser/ToF und Servo sind
  derzeit nicht angeschlossen. Die Software verwendet den Mock-Ausgang.
- `scripts/check_leap_motion.py --verbose-usb` hat das Gerät erkannt.
  Der Livecheck mit `--smoke-seconds 10` endete mit Exitcode 2. Die
  LeapC-Bibliothek und das Python-Binding `leap` fehlen. Bei zwei
  direkten V4L2-Streaming-Versuchen kamen innerhalb von jeweils acht
  Sekunden keine Rohbilder an. Live-Handtracking und die Kopplung an den
  neuronalen Kern sind offen.
- Alle 33 Unit-Tests mit NumPy bestanden. Ein Brian2-Minimalmodell hat
  den Cython-Compilerpfad auf ARM64 bestätigt. Lokal verwendet werden
  Brian2 2.10.1, Cython 3.1.3 und NumPy 2.5.4. Alle Paketversionen aus
  `requirements-dev.lock` ließen sich in dieser ARM64-Umgebung installieren,
  mit einem lokalen Rust-Build für `ncollpyde` (indirekt über `vfb_connect`).
  `pip check` meldete keine Konflikte.
- Git und die Python-Header wurden wegen fehlender Administratorfreigabe
  im Benutzerverzeichnis eingerichtet. Im Checkout `~/neuro-fly` lädt
  `source artifacts/pi5-env.sh` die lokale Umgebung. Die Python-Pakete
  liegen in `~/neuro-fly/.venv`, die gepinnte Referenz in
  `~/neurohex-reference`.

### OpenLeap-Diagnose für den Leap Motion

Der offene Treiber [OpenLeap](https://github.com/julianjc84/OpenLeap)
wurde separat in `~/openleap-reference` ausgecheckt (Commit
`dd7ccdc4a88df313645f69a230aad094d33566ee`) und mit
`cargo build --release --locked` auf ARM64 gebaut. `openleap info`
liest die USB-Deskriptoren. Nach vorübergehender Freigabe des USB-Geräts
akzeptierte der Controller 358 von 358 Initialisierungstransfers. OpenLeap
empfing beim Stream-Versuch und nach einem USB-Reset keine Nutzdaten am
Bildendpunkt `0x83`. Eine zusätzliche UVC-Probe mit vier Bildmodus- und
Bildratenkombinationen konnte die Einstellungen schreiben und zurücklesen.
Alle Bulk-Leseversuche endeten im Timeout.

Die 156 Bytes der gerätespezifischen Stereo-Kalibrierung ließen sich
auslesen und dekodieren (Kameraabstand 40,058 mm, Brennweiten 132,10 und
132,43 Pixel). Das bestätigt den Steuerkanal. IR-Beleuchtung, Bildstrom
und Live-Handtracking bleiben offen. Das Pi-Flag `get_throttled` meldete
`0x0`. Die Diagnoseprotokolle liegen in `artifacts/openleap/`.

Am 28.11.2026 wurde der Leap vom USB-3.0- an einen USB-2.0-Port
umgesteckt. Der Controller meldete an beiden Anschlüssen 480 Mbit/s.
Auch am USB-2.0-Port akzeptierte er alle 358 Initialisierungstransfers.
Weder der sechssekündige OpenLeap-Test noch der zehnsekündige Stream
lieferte Bilddaten. Die Logs liegen in `artifacts/openleap/`.
Eine Kopplung mit dem Servo steht daher noch aus.

Die beiden Mercury-ONNX-Modelle aus
[monado/utilities/hand-tracking-models](https://gitlab.freedesktop.org/monado/utilities/hand-tracking-models)
(Commit `37a8a81bc8f433ac6cbdf2471909d2bac74beca1`) sind vorhanden.
ONNX Runtime konnte sie in der separaten OpenLeap-Umgebung laden und
auf einem leeren Testbild ausführen.

### Ultraleap-Herstellerpakete für Raspberry Pi ARM64 · 28.11.2026

- Gemini 5.17.1 startet lokal unter Debian 13 auf dem Pi 5 und erkennt
  den Leap Motion der ersten Generation mit Firmware 1.7.0. Der
  Trackingdienst meldete bei diesem Versuch `No compatible models`.
- Direkt nach dem Gemini-Start lieferte OpenLeap am gleichen USB-Port
  457 IR-Bilder in fünf Sekunden. Das war der erste bestätigte Bildstrom
  auf diesem Pi. Das Protokoll liegt in
  `artifacts/openleap/bringup-after-gemini.log`.
- Hyperion 6.2.0 für ARM64 erkennt den Controller und erstellt den
  Handtracker. Der lokale LeapC-Test konnte sich 15 Sekunden mit dem
  Dienst verbinden, erhielt aber keine Geräte- oder Tracking-Events.
  Das Serverlog nennt als Grund die noch ausstehende Annahme der
  Ultraleap-Lizenzbedingungen. Der Testdienst wurde danach beendet.
  Die Protokolle und der Lizenztext liegen in `artifacts/ultraleap/`.

Nach Zustimmung zu den Lizenzbedingungen lieferte Hyperion ein
Geräteereignis über LeapC, aber null Tracking-Frames in 20 Sekunden.
Das Serverlog meldete bei der Modellauswahl im Desktop-Modus
`No compatible models`. Der offene Pfad Gemini-Kamerastart →
OpenLeap → Mercury funktionierte dagegen im 20-Sekunden-Test.
OpenLeap lieferte 1.624 IR-Frames, Mercury wertete 1.423 davon aus und
erkannte in 274 Frames eine Hand im entzerrten linken Kamerabild.
Ein Fehler beim Schließen des Leser-Threads trat erst nach der Messung
auf. Stereo-Positionen in Millimetern und die Kopplung mit dem Servo
wurden in diesem Lauf noch nicht geprüft.

### Live-Anbindung an NeuroHex mit Mock-Ausgang

`python -m neuro_fly.leap_demo` verbindet den OpenLeap-Stereo-Bildstrom
mit Mercury, dem vorhandenen Annäherungsencoder, dem gepinnten
NeuroHex-Kern und dem Mock-Ausgang. Eine vorbereitende Nullreiz-Stufe
kompiliert Brian2 vor dem Live-Messfenster. Fehlende, doppelte oder
veraltete Messwerte sperren den Ausgang.

Bei der beobachteten Handbewegung wurden in 30 Sekunden 315 Stereo-Frames
eingelesen und 311 Pipelinezyklen ausgeführt. Die Standardbelichtung
des Treibers betrug 200 µs. Der Wiederholungslauf mit 500 µs lieferte
143 Stereo-Frames und 259 Zyklen. In diesem Lauf lieferte Mercury in
keinem Auge eine einzelne erkannte Hand. Beide Läufe hatten null
gültige Tiefenwerte und null SNN-Auslöseereignisse. Der Servo blieb
inaktiv. Die Berichte stehen in `artifacts/leap-project-ready.json`
und `artifacts/leap-project-exposure500.json`.

Bei der Sichtprüfung der 16 früher gespeicherten Stereo-Paare waren
die Hände häufig am unteren Bildrand und verdeckten sich gegenseitig.
Mercury erkannte bei einem Paar je eine Hand pro Bild und der
Stereo-Adapter berechnete offline 151,8 mm. Der Wert wurde vor Ort
nicht nachgemessen und gehört zu einem früheren IR-Testlauf.

Ein weiterer angekündigter 35-Sekunden-Lauf las 189 Stereo-Frames.
Mercury meldete links 0 und rechts 0 Frames mit genau einer Hand.
Gültige Tiefenwerte und Mock-Auslösungen blieben bei null
(`artifacts/leap-project-centered.json`).

Alle 33 Unit-Tests und der Integrationstest des bestehenden Mock-Pfads
mit echtem NeuroHex bestanden. Der Live-Nachweis einer gültigen
Stereo-Handtiefe und eines daraus ausgelösten Reflexes steht noch aus.

Der anschließende Live-Lauf mit zusätzlichem mittigem Bildausschnitt
verarbeitete 32 Stereo-Frames, davon 26 mit gültiger
Tiefenschätzung. Die Pipeline verarbeitete 312 Zyklen, davon
0 mit nutzbarer Eingabe. Der maximale
Annäherungsreiz betrug 0.000, die
maximale SNN-Ausgabe 0.000.
Der Mock-Ausgang wurde 0 Mal ausgelöst.
Der feste Bildausschnitt ist vorläufig und die Stereo-Tiefe noch nicht
gegen eine reale Entfernung kalibriert. Bericht:
`artifacts/leap-crop-live.json`.

Nach Anpassung des Messablaufs und direkter Auswertung des mittleren
Bildausschnitts lieferte der 30-Sekunden-Live-Test 197 Stereo-Frames,
davon 160 mit Tiefenschätzung. Von 199 Pipelinezyklen waren
155 nutzbar. Der maximale Annäherungsreiz lag
bei 0.349, die maximale SNN-Ausgabe bei
0.454. Der Mock-Ausgang löste
0 Mal aus. Bericht: `artifacts/leap-timing-live.json`.
Die maximal erlaubte Probenlücke beträgt bei diesem Experiment 2 Sekunden,
die Altersgrenze 1 Sekunde. Servo-Ansteuerung wurde nicht getestet.

Bei zwei 25-Sekunden-Live-Tests am 28.11.2026 wurde die Empfindlichkeit
des Annäherungsencoders testweise von 1,0 auf 0,6 pro Sekunde erhöht.
Bei langsamer Handbewegung löste der Mock-Ausgang zweimal aus, bei
schneller Bewegung sechsmal. Die Schwelle des SNN-Ausgangs blieb 0,5.
Die Berichte stehen in `artifacts/leap-slow.json` und
`artifacts/leap-fast.json`. Der Servo war nicht angebunden.
Ein Ruhetest und die Kalibrierung der Tiefenmessung stehen aus.

Beim 20-Sekunden-Test mit Servo am GPIO18 wurden 130 Stereo-Frames
verarbeitet, davon 84 mit Tiefenschätzung. Die SNN-Schutzlogik
registrierte drei Auslösungen. Das experimentelle PIO-Ausgabeprogramm
gab je Auslösung 1.120 µs und anschließend 620 µs aus. Die tatsächliche
Armbewegung muss durch Beobachtung bestätigt werden. Bericht:
`artifacts/leap-servo-live.json`.

Die experimentelle Servoausgabe kann die SNN-Ausgabe stufenlos auf
620–1.120 µs abbilden. Sie bewegt den Sollwert in Schritten von maximal
25 µs je 100-ms-PWM-Abschnitt, hält eine erreichte angehobene Position
0,5 Sekunden und fährt dann zur unteren Position zurück. Ein stärkeres
SNN-Signal kann das Ziel währenddessen erhöhen. Ungültige Sensordaten
leiten die Rückfahrt ein. Die Zeiten sind vorläufige technische Werte.
Ein Test mit halber Stärke wurde am angeschlossenen Servo ausgegeben.
Die stufenlose Live-Kette mit Leap wurde noch nicht erneut getestet.

Der 60-Sekunden-Live-Test mit stufenloser Servoausgabe verarbeitete
430 Stereo-Frames, davon 240 mit Tiefenschätzung.
Die SNN-Steuerung meldete 79 Erhöhungen des Servo-Sollwerts.
Diese Zählung bezeichnet Sollwertänderungen und keine einzelnen
Fluchtreflexe. Bericht: `artifacts/leap-servo-proportional.json`.
Die mechanische Beobachtung steht noch aus.

### Reflexbenchmark und Integration auf dem Pi 5

Am 24.11.2026 rief das unveränderte Upstream-Skript des Referenzcommits
`5d1052b995db12fa1baf8d42f6a94c3f0695817d` den MaleCNS-Ausschnitt
von Virtual Fly Brain ab. Die Strukturprüfung bestätigte 992 Neuronen
und 1.308 gerichtete Verbindungen. Die lokalen Datenprüfsummen stehen in
`artifacts/connectome-sha256.txt`.

| Messung mit Brian2/Cython | Leerer Cython-Cache | Gefüllter Cython-Cache |
| :--- | ---: | ---: |
| Initialisierung | 4,08 s | 0,26 s |
| Erster Simulationsschritt | 21,87 s | 0,17 s |
| Mittelwert weiterer Schritte | 165,1 ms | 98,2 ms |
| p95 weiterer Schritte | 178,6 ms | 99,5 ms |
| Peak-RAM des Python-Prozesses | 298 MiB | 158 MiB |

Beide Prüfungen bestanden mit 35 Schritten à 20 ms Simulationszeit.
Der Ruhereiz erzeugte keine Motorausgabe. Beim starken Reiz erreichte
`escape_magnitude` den Wert 1,0. Der Integrationstest mit echtem Kern
bestand. Die CLI-Demo löste bei Annäherung einen Mock-Impuls aus, bei
Stillstand keinen. Je 60 Zyklen mit 1,2 s Simulationszeit benötigten
rund 7,2 s Wandzeit. Alle 60 Zyklen lagen über dem 20-ms-Budget.
Die Abfrage nach den Tests meldete 43,3 °C und `get_throttled=0x0`.

Erneut ausführen im vorhandenen lokalen Checkout:

```bash
cd ~/neuro-fly
source artifacts/pi5-env.sh
bash scripts/setup.sh
.venv/bin/python -m unittest discover -s tests/unit -v
.venv/bin/python -m unittest discover -s tests/integration -v
.venv/bin/python -m neuro_fly demo --scenario approach --report artifacts/mock-demo.json
.venv/bin/python -m neuro_fly demo --scenario still --report artifacts/mock-still.json
```

Die Berichte des ersten Laufs liegen in `artifacts/benchmark.json`
und `artifacts/benchmark-warm.json`. Ein erneutes Setup überschreibt
`benchmark.json`. Physische Reaktionszeiten wurden bei diesen Tests
nicht gemessen.

## Neuer Softwarepfad ohne Hardware

- `neuro_fly` enthält Abstandsschnittstelle, deterministische Mock-Messreihen,
  Annäherungsencoder, Adapter für den gepinnten NeuroHex-Kern, Schutzlogik und Mock-Ausgang.
- Der Encoder nutzt relative Annäherungsrate `v/d`; Filter und Skalierung sind
  konfigurierbare Demo-Werte und noch nicht an einem realen Sensor kalibriert.
- Der Ausgang wird ausschließlich über `escape_magnitude` angesteuert:
  Schwellwert über 0,5, 250-ms-Impuls, Rücksetzen unter 0,3 und 1 s Cooldown.
  Ungültige Sensordaten und Fehler deaktivieren den Mock-Ausgang.
- 33 schnelle Unit-Tests auf Windows/Python 3.12 bestanden, darunter Tests mit
  ausdrücklich gekennzeichnetem Brain-Testdouble. Diese belegen die Logik,
  aber keinen Echtlauf mit dem neuronalen Modell.
- Unter Ubuntu/WSL/Python 3.12 bestanden alle 33 Tests in einer temporären
  Umgebung mit NumPy. Ohne NumPy werden fünf Strukturtests übersprungen.
- Eine GitHub-Actions-CI führt die schnellen Unit-Tests mit NumPy auf
  `ubuntu-latest` und `windows-latest` unter Python 3.12 aus. Sie lädt keine
  Connectome-Daten und testet weder den echten NeuroHex-Kern noch Hardware.
- `scripts/check_leap_motion.py` prüft USB-Erkennung, bekannte
  Leap-SDK-Bibliotheken und das Python-Binding. Mit `--smoke-seconds 10`
  versucht es zusätzlich eine echte LeapC-Service-Verbindung und erwartet
  Tracking-Frames. Das Ergebnis mit dem angeschlossenen Gerät steht oben.
- Der Diagnoseversuch am 16.11.2026 auf Windows 11/AMD64/Python 3.12 fand in
  dieser Arbeitsumgebung kein Leap-USB-Gerät, keine SDK-Bibliothek und kein
  `leap`-Binding; der angeforderte Livecheck endete erwartungsgemäß mit
  Exitcode 2, bevor er eine Serviceverbindung aufbauen konnte. Das sagt nichts
  über den Pi oder einen anderen Rechner aus.
- Herstellerdoku (16.11.2026) nennt allgemeine Ultraleap-Linux-Unterstützung
  für Ubuntu 22.04 x86_64, dokumentiert aber auch SDK-Pfade für Raspberry Pi OS
  und Linux-ARM-Python-Bindings. Für den Pi 5 ist die USB-Erkennung bestätigt. Die LeapC-Runtime auf
  Debian 13/ARM64 ist weiterhin offen; siehe [docs/PI_SETUP_LEAP.md](docs/PI_SETUP_LEAP.md).
- Der separate Integrationstest bestand unter WSL mit echtem NeuroHex-Kern,
  Mock-Sensor und Mock-Ausgang: Stillstand blieb ohne Impuls; Annäherung
  erzeugte eine Auslösung aus `escape_magnitude > 0,5`.
- Der gepinnte Referenz-Checkout und die am 30.10.2026 über Virtual Fly Brain
  abgerufenen Daten liegen lokal als Nachbarverzeichnis. Das WSL-Setup bestand
  nach Einrichtung der Projektumgebung; beim ersten Versuch fehlte Ubuntus
  `ensurepip`, daher wurde Pip nur in der lokalen Umgebung ergänzt. Für eine
  neue Umgebung bleibt das passende `python3-venv`-Paket Voraussetzung.

Ein zusätzlicher Demo-Lauf vom 30.10.2026 nutzte WSL2/x86_64 auf einem Intel
Core i9-12900H, Python 3.12.3, NumPy 2.5.4, Brian2 2.10.1 und Cython 3.1.3
mit warmem Cache und auf einen Thread begrenzten BLAS/OpenMP-Einstellungen.
Bei 60 synthetischen 20-ms-Schritten entstand ein Mock-Impuls: 1,2 s
Simulationszeit benötigten 18,49 s Wandzeit einschließlich 13,47 s
Initialisierung; der mittlere Brain-Step nach dem ersten lag bei 79,6 ms,
alle 60 Zyklen überschritten 20 ms. Peak-RSS des Prozesses: rund 137 MiB.
Dies ist ein einzelner Softwarelauf, keine Pi-Messung und keine physische
End-to-End-Latenz. Der lokale JSON-Bericht liegt unter
`artifacts/mock-demo-final-wsl.json` und wird nicht versioniert.

## Erledigt und überprüft

- Eigenes Repository vorhanden; NeuroHex als separater, unveränderter Referenz-Checkout.
- Referenzcommit: `5d1052b995db12fa1baf8d42f6a94c3f0695817d`.
- Python 3.12, NumPy, Brian2/Cython und vfb-connect auf Cloud-x86_64 installiert.
- Datenabruf über das unveränderte Upstream-Skript ohne protokollierte Abfragefehler.
- 992 Neuronen und 1308 gerichtete Verbindungen; Matrix und Verbindungsliste konsistent.
- Beide GF-Neuronen vorhanden; LC4: 126, LPLC2: 182, DN: 35, TTMn: 2.
- Neun Messläufe, insgesamt 315 Schritte, bestanden: Ruhezustand ohne
  Motorausgabe, Fluchtwert bei starkem Reiz bis 1,0. Keine Dummy-Daten.
- Pi-Referenzen online recherchiert; CPU-Budget-Tests mit Quellen und Einzeldaten archiviert.

## Was die Tests aussagen

| Cloud-Bedingung, jeweils ein Kern | Ø Zeit je 20-ms-Step | Synthetischer Reiz bis Fluchtschwelle |
|---|---:|---:|
| Ohne zusätzliches CPU-Limit | 69,5 ms | 0,51–0,80 s |
| 35 % CPU-Zeitbudget | 310,3 ms | 2,63–3,60 s |
| 22,24 % CPU-Zeitbudget | 554,5 ms | 4,51–5,15 s |

Je drei Wiederholungen. Prozess-Peak-RSS in dieser Serie ca. 140 MiB;
das ist nicht der RAM-Verbrauch eines vollständigen Pi-Systems.
Die Zeitbudgets ließen sich nicht stabil auf den dokumentierten
Pi-Sysbench-Wert kalibrieren. **Dies sind keine Pi-3B+-Messwerte.**
Der 20-ms-Echtzeittakt wurde in diesen Tests nicht erreicht. Die gemessene
Reaktion enthält eine synthetische Reizrampe, keine reale Sensor- oder Ausgangslatenz.
Das Ziel einer Reaktion unter einer Sekunde ist für die Hardware unbestätigt.

## Nächste Schritte ohne Hardware

- [ ] Lizenztext und Attribution mit NeuroHex klären, bevor Code übernommen wird.
- [ ] Datenprovenienz, Filter, Abrufzeitpunkt und Weitergabebedingungen nachvollziehbar sichern.
- [x] Kern-Schnittstelle mit expliziter Prüfung von Referenz und Connectome-Dateien implementieren.
- [x] Annäherungsencoder und Mock-Abstandssensor für normiertes `looming_strength` implementieren.
- [x] Mock-Ausgang mit Schwellwert, Hysterese, Impuls und Cooldown implementieren.
- [x] Kopplung und Fehlerfälle mit schnellen Unit-Tests und Brain-Testdouble absichern.
- [x] Durchgehenden Mock-Pfad mit echtem NeuroHex-Kern und validierten Daten unter Linux/WSL ausführen.
- [ ] Brain-Profiling: Python-/Brian2-Verwaltungsaufwand, Stepgröße und Monitoring
  untersuchen; Modelländerungen separat messen und biologisch begründen.
- [ ] Längere Läufe prüfen: RAM-Wachstum, Spike-Monitor, Reaktionsfähigkeit nach Ruhe.

Ein Abstandssignal als `visual_input` ist eine technische Annäherung,
keine Simulation eines vollständigen Fliegenauges.

## Offene Hardwareaufgaben

- [x] Pi 5 mit 64-Bit-OS einrichten und Brian2/Cython unter Python 3.13 prüfen.
- [ ] Passende LeapC-Runtime für den Leap Motion der ersten Generation prüfen.
- [x] Gleichen Referenzcommit und echte Daten auf dem Pi testen.
- [ ] Takt, Temperatur, Stromversorgung, CPU, RAM und Step-Laufzeiten protokollieren.
- [ ] Zwischen ToF/Laser und Ultraschall wählen; Messrauschen und Annäherungsgeschwindigkeit kalibrieren.
- [x] MG996R separat an GPIO18 prüfen und Arbeitsbereich festlegen.
- [ ] Prüfen, ob der gewählte Ausgang die schulische Aktoranforderung erfüllt.
- [x] Leap, SNN und Servo koppeln; die Servoposition hängt von der SNN-Ausgabe ab.
- [ ] Gekoppelten Langzeittest mit dem neuen dauerhaften PWM-Prozess durchführen.
- [ ] Sensorlatenz, Brain-Zeit, Ausgangslatenz, End-to-End-Reaktion und Fehlalarme messen.
- [ ] Schaltplan, Quellen, Eigenleistung und Abschlussdokumentation ergänzen.

Der Pi-5-Aufbau wurde mit Leap, echtem SNN und Servo getestet. Die aktuelle
dauerhafte PWM wurde am Servo einzeln geprüft; ein längerer gekoppelter
Live-Test damit steht aus. Die Messdaten belegen kein Echtzeitsystem.
Daten und Upstream-Code werden nicht in dieses Repository kopiert.

### Schnellere Servo-Reaktion

Die Aufwärtsbewegung nutzt maximal 250 µs je 100-ms-PWM-Abschnitt,
die Rückfahrt weiterhin 25 µs. Bei ungültiger Sensoreingabe steigt der
Sollwert nicht weiter. Die zuletzt angefahrene Position wird kurz
gehalten und danach wird zurückgefahren. Ein voller Ausschlag mit
anschließendem Rücklauf wurde am Pi ausgegeben. Eine Sichtbestätigung
und ein erneuter Live-Test mit dem Leap stehen aus.

Der anschließende 60-Sekunden-Live-Test mit Leap und schnellerer
Servo-Anfahrt verarbeitete 431 Stereo-Frames, davon 260
mit Tiefenschätzung. Die Steuerung meldete 59 Erhöhungen des
Sollwerts. Bericht: `artifacts/leap-servo-fast.json`.

Der lokale Startbefehl `bash scripts/start_leap_servo.sh` initialisiert
den Leap und startet den Live-Betrieb mit Servo ohne Zeitlimit. Strg+C
beendet ihn. Nach USB-Neuverbindung fordert das Skript bei Bedarf das
Passwort für die temporäre Gerätefreigabe an.

Das lokale Startskript zeigt im interaktiven Terminal die verfügbaren
Linux-Temperaturzonen einmal pro Sekunde in einer aktualisierten Zeile.
Auf diesem Pi meldete `cpu-thermal` CPU-Temperaturen. Die OpenLeap-
Diagnoseausgabe wird bei diesem Start in `artifacts/openleap-driver.log`
geschrieben. Start und Beenden mit Strg+C wurden geprüft.

Der Arbeitsbereich der Servoausgabe wurde anschließend auf 650–1.090 µs
eingegrenzt. Gegenüber den zuvor getesteten 620–1.120 µs bleiben so an
beiden Enden 30 µs zusätzliche Reserve. Sowohl der Python-Controller
als auch das PIO-Programm verwenden die neuen Grenzen. Die geänderten
Positionen sind noch nicht am Aufbau beobachtet worden.

## Vortrag vom 11.12.2026

Die Datei neuro-fly_Projektvorstellung_Kursauftrag_ueberarbeitet.pptx umfasst 14 Vortragsfolien mit Notizen fuer drei Personen und einem Zeitbudget von 12 Minuten. Das Demo-Video steht noch aus.
