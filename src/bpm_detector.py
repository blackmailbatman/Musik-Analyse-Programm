"""
BPM-Erkennung mit librosa und madmom.
"""

import librosa
import numpy as np
from typing import Optional, Tuple
from collections import Counter


class BPMDetector:
    """Erkennt BPM (Beats Per Minute) in Audio-Dateien."""
    
    def __init__(self):
        """Initialisiert den BPM-Detector."""
        pass
    
    def detect_bpm_librosa(self, y: np.ndarray, sr: int) -> float:
        """
        Erkennt BPM mit librosa.
        
        Args:
            y: Audio-Daten
            sr: Sample-Rate
        
        Returns:
            Geschätzte BPM
        """
        bpm_candidates = []
        
        # Versuche verschiedene start_bpm Werte für bessere Erkennung
        start_bpms = [60, 90, 120, 150, 180]
        
        for start_bpm in start_bpms:
            try:
                tempo, _ = librosa.beat.beat_track(y=y, sr=sr, start_bpm=start_bpm)
                if tempo > 0:
                    bpm_candidates.append(float(tempo))
            except Exception:
                pass
        
        # Versuche auch librosa.beat.tempo mit verschiedenen Parametern
        try:
            tempo, _ = librosa.beat.tempo(y=y, sr=sr, start_bpm=120.0)
            if tempo > 0:
                bpm_candidates.append(float(tempo))
        except Exception:
            pass
        
        try:
            tempo, _ = librosa.beat.tempo(y=y, sr=sr, start_bpm=180.0)
            if tempo > 0:
                bpm_candidates.append(float(tempo))
        except Exception:
            pass
        
        if not bpm_candidates:
            return 0.0
        
        # Wähle den höchsten plausiblen Wert (vermeidet Halbzeit-Erkennung)
        # Wenn mehrere ähnliche Werte vorhanden sind, nimm den häufigsten
        if len(bpm_candidates) > 0:
            # Gruppiere ähnliche BPM-Werte (innerhalb von 5 BPM)
            rounded_candidates = [round(bpm / 5) * 5 for bpm in bpm_candidates]
            counter = Counter(rounded_candidates)
            most_common = counter.most_common(1)[0][0]
            
            # Finde den tatsächlichen Wert, der am nächsten am häufigsten liegt
            closest = min(bpm_candidates, key=lambda x: abs(x - most_common))
            
            # Prüfe ob verdoppelt werden sollte (wenn Ergebnis sehr niedrig ist)
            # Typische BPM-Bereiche: 60-200 für die meisten Songs
            if closest < 80 and len(bpm_candidates) > 1:
                # Prüfe ob es einen doppelten Wert gibt
                doubled = closest * 2
                for candidate in bpm_candidates:
                    if abs(candidate - doubled) < 10:  # Innerhalb von 10 BPM
                        return doubled
            
            return closest
        
        return bpm_candidates[0]
    
    def detect_bpm_madmom(self, file_path: str) -> Optional[float]:
        """
        Erkennt BPM mit madmom (präziser).
        
        Args:
            file_path: Pfad zur Audio-Datei
        
        Returns:
            Geschätzte BPM oder None bei Fehler
        """
        try:
            from madmom.features.beats import RNNBeatProcessor, BeatTrackingProcessor
            
            # Lade Audio mit madmom
            proc = RNNBeatProcessor()
            act = proc(file_path)
            
            # Beat-Tracking
            beat_tracker = BeatTrackingProcessor(fps=100)
            beats = beat_tracker(act)
            
            if len(beats) < 2:
                return None
            
            # Berechne BPM aus Beat-Intervallen
            intervals = np.diff(beats)
            median_interval = np.median(intervals)
            
            if median_interval > 0:
                bpm = 60.0 / median_interval
                return float(bpm)
            
            return None
        except ImportError:
            # madmom nicht verfügbar
            return None
        except Exception:
            return None
    
    def detect_bpm(self, y: np.ndarray, sr: int, file_path: Optional[str] = None) -> float:
        """
        Erkennt BPM mit kombinierter Methode.
        
        Args:
            y: Audio-Daten
            sr: Sample-Rate
            file_path: Optionaler Pfad zur Datei für madmom
        
        Returns:
            Geschätzte BPM
        """
        all_bpm_candidates = []
        
        # Versuche zuerst madmom (präziser)
        if file_path:
            madmom_bpm = self.detect_bpm_madmom(file_path)
            if madmom_bpm and madmom_bpm > 0:
                all_bpm_candidates.append(madmom_bpm)
        
        # librosa BPM-Erkennung
        librosa_bpm = self.detect_bpm_librosa(y, sr)
        if librosa_bpm > 0:
            all_bpm_candidates.append(librosa_bpm)
        
        if not all_bpm_candidates:
            return 120.0  # Fallback
        
        # Wähle den höchsten plausiblen Wert
        # Dies hilft, Halbzeit-Erkennung zu vermeiden
        valid_bpms = [bpm for bpm in all_bpm_candidates if 40 <= bpm <= 250]
        
        if valid_bpms:
            # Wenn der niedrigste Wert deutlich niedriger ist, prüfe ob verdoppelt werden sollte
            min_bpm = min(valid_bpms)
            max_bpm = max(valid_bpms)
            
            # Wenn max etwa doppelt so hoch wie min ist, nimm max (vermeidet Halbzeit)
            if max_bpm > min_bpm * 1.8 and min_bpm < 100:
                return max_bpm
            
            # Zusätzliche Prüfung: Wenn alle Werte unter 90 sind, prüfe ob verdoppelt werden sollte
            if max_bpm < 90:
                # Versuche mit höherem start_bpm nochmal
                try:
                    tempo_high, _ = librosa.beat.tempo(y=y, sr=sr, start_bpm=180.0)
                    if tempo_high > max_bpm * 1.5 and tempo_high <= 250:
                        return float(tempo_high)
                except Exception:
                    pass
                
                # Versuche auch mit beat_track und hohem start_bpm
                try:
                    tempo_high, _ = librosa.beat.beat_track(y=y, sr=sr, start_bpm=180.0)
                    if tempo_high > max_bpm * 1.5 and tempo_high <= 250:
                        return float(tempo_high)
                except Exception:
                    pass
            
            # Wenn Ergebnis sehr niedrig ist (< 85), prüfe ob es verdoppelt werden sollte
            median_bpm = sorted(valid_bpms)[len(valid_bpms) // 2]
            if median_bpm < 85:
                # Versuche explizit mit verdoppeltem start_bpm
                try:
                    tempo_doubled, _ = librosa.beat.tempo(y=y, sr=sr, start_bpm=median_bpm * 2)
                    if 100 <= tempo_doubled <= 250 and abs(tempo_doubled - median_bpm * 2) < 20:
                        return float(tempo_doubled)
                except Exception:
                    pass
            
            # Ansonsten nimm den Median für Stabilität
            return median_bpm
        
        # Fallback: Nimm den ersten Wert oder Standard
        return all_bpm_candidates[0] if all_bpm_candidates else 120.0
    
    def detect_time_varying_bpm(self, y: np.ndarray, sr: int, window_size: float = 3.0) -> Tuple[np.ndarray, np.ndarray]:
        """
        Erkennt zeitvariante BPM (Tempo-Änderungen über die Zeit).
        Optimiert für Performance mit größerem hop_length.
        
        Args:
            y: Audio-Daten
            sr: Sample-Rate
            window_size: Größe des Analysefensters in Sekunden
        
        Returns:
            Tuple von (Zeitpunkte, BPM-Werte)
        """
        try:
            # Verwende größeren hop_length für schnellere Berechnung
            # Reduziert die Anzahl der Datenpunkte erheblich
            hop_length = 2048  # Statt 512 - 4x weniger Datenpunkte
            
            # Berechne Onset-Stärke mit größerem hop_length
            onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop_length)
            
            # Erkenne zeitvariante BPM (ohne Aggregation)
            tempo_timeseries = librosa.feature.tempo(
                onset_envelope=onset_env,
                sr=sr,
                hop_length=hop_length,
                aggregate=None,  # Keine Aggregation = zeitvariante BPM
                start_bpm=120.0
            )
            
            # Konvertiere zu Zeitpunkten
            times = librosa.times_like(onset_env, sr=sr, hop_length=hop_length)
            
            # Glätte die BPM-Werte für stabilere Bereiche
            from scipy import signal
            if len(tempo_timeseries) > 10:
                # Verwende ein gleitendes Fenster für Glättung
                window_samples = max(5, int(window_size * sr / hop_length))
                if window_samples % 2 == 0:
                    window_samples += 1
                # Begrenze Fenstergröße für Performance
                window_samples = min(window_samples, len(tempo_timeseries) // 2)
                if window_samples >= 3:
                    tempo_smoothed = signal.savgol_filter(tempo_timeseries, window_samples, 2)
                else:
                    tempo_smoothed = tempo_timeseries
            else:
                tempo_smoothed = tempo_timeseries
            
            return times[:len(tempo_smoothed)], tempo_smoothed
            
        except Exception as e:
            # Fallback: Verwende konstante BPM
            duration = len(y) / sr
            times = np.array([0, duration])
            bpm = self.detect_bpm(y, sr)
            bpms = np.array([bpm, bpm])
            return times, bpms