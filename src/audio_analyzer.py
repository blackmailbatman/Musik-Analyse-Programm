"""
Zentrale Klasse für Audio-Verarbeitung und Koordination der Analysen.
"""

import librosa
import numpy as np
import os
from typing import Optional, Dict, Any
import json


class AudioAnalyzer:
    """Zentrale Klasse für Audio-Analyse."""
    
    def __init__(self, cache_dir: Optional[str] = None):
        """
        Initialisiert den Audio-Analyzer.
        
        Args:
            cache_dir: Optionales Verzeichnis für Caching von Analysen
        """
        self.cache_dir = cache_dir
        if cache_dir and not os.path.exists(cache_dir):
            os.makedirs(cache_dir)
    
    def load_audio(self, file_path: str, sr: int = 22050) -> tuple:
        """
        Lädt eine Audio-Datei.
        
        Args:
            file_path: Pfad zur Audio-Datei
            sr: Sample-Rate (Standard: 22050)
        
        Returns:
            Tuple von (y, sr) - Audio-Daten und Sample-Rate
        """
        # Prüfe ob Datei existiert
        if not os.path.exists(file_path):
            raise ValueError(f"Die Datei wurde nicht gefunden: {file_path}")
        
        file_ext = os.path.splitext(file_path)[1].lower()
        
        try:
            # Versuche zuerst direkt mit librosa
            y, sr = librosa.load(file_path, sr=sr)
            return y, sr
        except Exception as e:
            # Für MP4/Video-Dateien: Versuche mit pydub
            if file_ext in ['.mp4', '.m4v', '.mov']:
                try:
                    from pydub import AudioSegment
                    import tempfile
                    import shutil
                    import sys
                    
                    # Aktualisiere PATH zur Laufzeit (für neu installiertes FFmpeg)
                    try:
                        if sys.platform == "win32":
                            import winreg
                            # Lese System-PATH
                            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                                              r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment") as key:
                                system_path = winreg.QueryValueEx(key, "Path")[0]
                            # Lese User-PATH
                            try:
                                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment") as key:
                                    user_path = winreg.QueryValueEx(key, "Path")[0]
                            except:
                                user_path = ""
                            # Kombiniere und aktualisiere os.environ
                            combined_path = system_path + ";" + user_path
                            os.environ["PATH"] = combined_path + ";" + os.environ.get("PATH", "")
                    except Exception:
                        pass  # Falls Registry-Zugriff fehlschlägt, verwende vorhandenen PATH
                    
                    # Prüfe ob FFmpeg verfügbar ist
                    ffmpeg_path = shutil.which("ffmpeg")
                    
                    # Falls nicht im PATH, suche in typischen Installationspfaden
                    if not ffmpeg_path:
                        import glob
                        possible_paths = [
                            r"C:\ffmpeg\bin\ffmpeg.exe",
                            os.path.expanduser(r"~\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_*\ffmpeg-*\bin\ffmpeg.exe"),
                            r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
                            r"C:\Program Files (x86)\ffmpeg\bin\ffmpeg.exe",
                        ]
                        for path_pattern in possible_paths:
                            matches = glob.glob(path_pattern)
                            if matches:
                                ffmpeg_path = matches[0]
                                break
                    
                    # Falls immer noch nicht gefunden, durchsuche PATH manuell
                    if not ffmpeg_path:
                        for path_dir in os.environ.get("PATH", "").split(os.pathsep):
                            test_path = os.path.join(path_dir, "ffmpeg.exe")
                            if os.path.exists(test_path):
                                ffmpeg_path = test_path
                                break
                    
                    if not ffmpeg_path:
                        raise ValueError(
                            f"FFmpeg ist nicht installiert oder nicht im PATH.\n\n"
                            f"MP4-Videodateien benötigen FFmpeg zum Laden.\n\n"
                            f"Installation:\n"
                            f"- Windows: Download von https://ffmpeg.org/download.html\n"
                            f"- Oder mit Chocolatey: choco install ffmpeg\n"
                            f"- Oder mit winget: winget install ffmpeg\n\n"
                            f"Nach der Installation Terminal/Python neu starten!"
                        )
                    
                    # Setze FFmpeg-Pfad explizit für pydub
                    # pydub erwartet das Verzeichnis, in dem ffmpeg.exe liegt
                    ffmpeg_dir = os.path.dirname(ffmpeg_path)
                    
                    # Setze Converter für pydub - muss das Verzeichnis sein (mit abschließendem Backslash)
                    if not ffmpeg_dir.endswith(os.sep):
                        ffmpeg_dir += os.sep
                    AudioSegment.converter = ffmpeg_dir
                    
                    # Setze auch ffprobe falls vorhanden
                    ffprobe_path = os.path.join(ffmpeg_dir.rstrip(os.sep), "ffprobe.exe")
                    if os.path.exists(ffprobe_path):
                        AudioSegment.ffprobe = ffprobe_path
                    
                    # Setze PATH-Umgebungsvariable für pydub, damit es FFmpeg findet
                    current_path = os.environ.get("PATH", "")
                    if ffmpeg_dir.rstrip(os.sep) not in current_path:
                        os.environ["PATH"] = ffmpeg_dir.rstrip(os.sep) + os.pathsep + current_path
                    
                    # Stelle sicher, dass FFmpeg ausführbar ist
                    import subprocess
                    try:
                        # Teste FFmpeg mit CREATE_NO_WINDOW Flag
                        CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
                        result = subprocess.run(
                            [ffmpeg_path, "-version"],
                            capture_output=True,
                            timeout=5,
                            text=True,
                            check=False,
                            creationflags=CREATE_NO_WINDOW
                        )
                        if result.returncode != 0:
                            raise ValueError(
                                f"FFmpeg wurde gefunden, gibt aber einen Fehler zurück.\n"
                                f"Pfad: {ffmpeg_path}\n"
                                f"Returncode: {result.returncode}"
                            )
                    except PermissionError as pe:
                        raise ValueError(
                            f"FFmpeg wurde gefunden, aber Zugriff verweigert.\n"
                            f"Pfad: {ffmpeg_path}\n"
                            f"Fehler: {str(pe)}\n\n"
                            f"Mögliche Lösungen:\n"
                            f"- Führen Sie das Programm als Administrator aus\n"
                            f"- Prüfen Sie die Dateiberechtigungen für FFmpeg\n"
                            f"- Versuchen Sie, FFmpeg neu zu installieren"
                        )
                    except Exception as e:
                        # Wenn Test fehlschlägt, versuche trotzdem zu laden
                        pass
                    
                    # Verwende direkt subprocess mit FFmpeg, um Audio zu extrahieren
                    # Das umgeht pydub und mögliche Berechtigungsprobleme
                    temp_wav = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
                    temp_wav.close()  # Schließe Datei, damit sie geschrieben werden kann
                    
                    try:
                        # Rufe FFmpeg direkt auf, um Audio aus MP4 zu extrahieren
                        CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
                        ffmpeg_cmd = [
                            ffmpeg_path,
                            "-i", file_path,  # Input-Datei
                            "-vn",  # Kein Video
                            "-acodec", "pcm_s16le",  # PCM Audio Codec
                            "-ar", str(sr),  # Sample-Rate
                            "-ac", "2",  # Stereo
                            "-y",  # Überschreibe Output-Datei
                            temp_wav.name  # Output-Datei
                        ]
                        
                        result = subprocess.run(
                            ffmpeg_cmd,
                            capture_output=True,
                            timeout=300,  # 5 Minuten Timeout
                            text=True,
                            check=False,
                            creationflags=CREATE_NO_WINDOW
                        )
                        
                        if result.returncode != 0:
                            # Falls FFmpeg fehlschlägt, versuche mit pydub als Fallback
                            try:
                                audio = AudioSegment.from_file(file_path, format="mp4")
                                audio.export(temp_wav.name, format="wav")
                            except Exception as pydub_error:
                                raise ValueError(
                                    f"Fehler beim Extrahieren des Audios aus MP4.\n\n"
                                    f"FFmpeg-Fehler: {result.stderr[:200] if result.stderr else 'Unbekannt'}\n"
                                    f"pydub-Fehler: {str(pydub_error)}\n\n"
                                    f"Bitte prüfen Sie, ob die MP4-Datei gültig ist."
                                )
                        else:
                            # FFmpeg war erfolgreich, lade die WAV-Datei mit librosa
                            if not os.path.exists(temp_wav.name) or os.path.getsize(temp_wav.name) == 0:
                                raise ValueError("FFmpeg hat keine Audio-Daten extrahiert.")
                        
                        # Lade mit librosa
                        y, sr = librosa.load(temp_wav.name, sr=sr)
                        
                        return y, sr
                    finally:
                        # Lösche temporäre Datei
                        try:
                            if os.path.exists(temp_wav.name):
                                os.unlink(temp_wav.name)
                        except Exception:
                            pass
                    
                except ImportError:
                    raise ValueError(
                        f"Fehler beim Laden der Audio-Datei: {str(e)}\n\n"
                        f"MP4-Videodateien benötigen pydub. Bitte installieren Sie es mit:\n"
                        f"pip install pydub"
                    )
                except ValueError as ve:
                    # Re-raise ValueError direkt (z.B. FFmpeg-Fehler)
                    raise ve
                except Exception as e2:
                    error_str = str(e2).lower()
                    if "ffmpeg" in error_str or "ffprobe" in error_str or "winerror 2" in error_str:
                        raise ValueError(
                            f"FFmpeg ist nicht installiert oder nicht im PATH.\n\n"
                            f"MP4-Videodateien benötigen FFmpeg zum Laden.\n\n"
                            f"Installation:\n"
                            f"- Windows: Download von https://ffmpeg.org/download.html\n"
                            f"- Oder mit Chocolatey: choco install ffmpeg\n"
                            f"- Oder mit winget: winget install ffmpeg\n\n"
                            f"Nach der Installation Terminal neu starten!\n\n"
                            f"Original-Fehler: {str(e2)}"
                        )
                    else:
                        raise ValueError(
                            f"Fehler beim Laden der Audio-Datei: {str(e)}\n"
                            f"Fallback-Fehler: {str(e2)}"
                        )
            else:
                # Für andere Dateiformate: Zeige ursprünglichen Fehler
                raise ValueError(
                    f"Fehler beim Laden der Audio-Datei: {str(e)}\n\n"
                    f"Mögliche Ursachen:\n"
                    f"- Dateiformat wird nicht unterstützt\n"
                    f"- Datei ist beschädigt\n"
                    f"- FFmpeg fehlt (für einige Formate erforderlich)"
                )
    
    def get_cache_path(self, file_path: str) -> Optional[str]:
        """Gibt den Cache-Pfad für eine Datei zurück."""
        if not self.cache_dir:
            return None
        file_hash = str(hash(file_path))
        return os.path.join(self.cache_dir, f"{file_hash}.json")
    
    def load_cache(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Lädt gecachte Analyse-Ergebnisse."""
        cache_path = self.get_cache_path(file_path)
        if cache_path and os.path.exists(cache_path):
            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return None
        return None
    
    def save_cache(self, file_path: str, results: Dict[str, Any]):
        """Speichert Analyse-Ergebnisse im Cache."""
        cache_path = self.get_cache_path(file_path)
        if cache_path:
            try:
                with open(cache_path, 'w', encoding='utf-8') as f:
                    json.dump(results, f, indent=2)
            except Exception:
                pass  # Cache-Fehler sind nicht kritisch
