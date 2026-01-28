# Musik-Analyse Programm

Ein Python-Programm zur Analyse von Musikstücken mit automatischer Erkennung von BPM, Taktart und Instrumenten.

## Features

- **BPM-Erkennung**: Automatische Erkennung der Beats Per Minute (Tempo)
- **Taktart-Erkennung**: Schätzung der Taktart (z.B. 4/4, 3/4)
- **Instrumentenerkennung**: Erweiterte Erkennung durch Source Separation
- **Benutzerfreundliche GUI**: Grafische Oberfläche mit tkinter
- **Export-Funktion**: Ergebnisse als JSON oder CSV exportieren
- **Caching**: Schnellere wiederholte Analysen durch Caching

## Installation

### Voraussetzungen

- Python 3.8 oder höher
- FFmpeg (für Audio-Verarbeitung)

### FFmpeg Installation

**Windows:**
- Download von https://ffmpeg.org/download.html
- Oder mit Chocolatey: `choco install ffmpeg`

**Linux:**
```bash
sudo apt-get install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

### Python-Abhängigkeiten

Installieren Sie die benötigten Pakete:

```bash
pip install -r requirements.txt
```

**Hinweis:** Spleeter benötigt TensorFlow, was eine größere Installation sein kann. Die Installation kann einige Minuten dauern.

## Verwendung

1. Starten Sie das Programm:
```bash
python src/main.py
```

2. Wählen Sie den Musik-Ordner oder eine einzelne Datei aus

3. Klicken Sie auf "Analysieren"

4. Die Ergebnisse werden angezeigt:
   - BPM (Beats Per Minute)
   - Taktart (z.B. 4/4)
   - Liste der erkannten Instrumente

5. Optional: Exportieren Sie die Ergebnisse als JSON oder CSV

## Unterstützte Audio-Formate

- MP3
- WAV
- FLAC
- M4A
- MP4 (Audio)
- OGG
- AAC

## Projektstruktur

```
DMDM/
├── Music/                    # Eingabe-Ordner für Musikdateien
├── src/
│   ├── main.py              # Hauptprogramm mit GUI
│   ├── audio_analyzer.py    # Audio-Verarbeitung
│   ├── bpm_detector.py      # BPM-Erkennung
│   ├── time_signature.py    # Taktart-Erkennung
│   └── instrument_detector.py # Instrumentenerkennung
├── requirements.txt         # Python-Abhängigkeiten
└── README.md               # Diese Datei
```

## Technische Details

### BPM-Erkennung
- Verwendet `librosa` für grundlegende Tempo-Erkennung
- Kombiniert mit `madmom` für präzisere Ergebnisse
- Validierung der Ergebnisse im realistischen Bereich (30-300 BPM)

### Taktart-Erkennung
- Analyse von Beat-Patterns
- Onset-Detection mit librosa
- Statistische Methoden zur Schätzung der Taktart
- Fallback auf häufigste Taktarten (4/4, 3/4)

### Instrumentenerkennung
- Verwendet `spleeter` für Source Separation
- Trennt Audio in: Vocals, Drums, Bass, Piano, Other
- Spektralanalyse jedes Stems
- Klassifikation basierend auf Audio-Features:
  - Frequenzspektrum
  - Spektralcentroid
  - Zero-Crossing-Rate

## Bekannte Einschränkungen

1. **Taktart-Erkennung**: Sehr komplex und nicht immer zuverlässig. Die Erkennung basiert auf statistischen Methoden und kann bei komplexen Rhythmen fehlschlagen.

2. **Instrumentenerkennung**: Die Genauigkeit hängt von der Qualität der Source Separation ab. Manche Instrumente können übersehen werden.

3. **Performance**: Spleeter kann bei langen Songs (über 5 Minuten) einige Minuten benötigen. Die GUI zeigt eine Fortschrittsanzeige.

## Fehlerbehebung

### "FFmpeg nicht gefunden"
Stellen Sie sicher, dass FFmpeg installiert ist und im PATH verfügbar ist.

### "Spleeter-Modell nicht gefunden"
Beim ersten Start lädt Spleeter automatisch das benötigte Modell herunter. Dies kann einige Minuten dauern.

### "Out of Memory"
Bei sehr langen Songs kann der Speicherverbrauch hoch sein. Versuchen Sie kürzere Dateien oder reduzieren Sie die Sample-Rate.

## Lizenz

Dieses Projekt ist für den persönlichen Gebrauch bestimmt.
