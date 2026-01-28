"""
Taktart-Erkennung basierend auf Beat-Pattern-Analyse.
"""

import librosa
import numpy as np
from typing import Tuple, Optional
from collections import Counter


class TimeSignatureDetector:
    """Erkennt Taktart (Time Signature) in Audio-Dateien."""
    
    def __init__(self):
        """Initialisiert den Time-Signature-Detector."""
        # Häufigste Taktarten
        self.common_signatures = [
            (4, 4),  # Am häufigsten
            (3, 4),  # Walzer
            (2, 4),  # Marsch
            (6, 8),  # Jig
            (5, 4),  # Ungewöhnlich
        ]
    
    def detect_onsets(self, y: np.ndarray, sr: int) -> np.ndarray:
        """
        Erkennt Onsets (Einsätze) im Audio.
        
        Args:
            y: Audio-Daten
            sr: Sample-Rate
        
        Returns:
            Array von Onset-Zeitpunkten
        """
        try:
            onsets = librosa.onset.onset_detect(
                y=y,
                sr=sr,
                units='time',
                backtrack=True
            )
            return onsets
        except Exception:
            return np.array([])
    
    def detect_beats(self, y: np.ndarray, sr: int) -> np.ndarray:
        """
        Erkennt Beats im Audio.
        
        Args:
            y: Audio-Daten
            sr: Sample-Rate
        
        Returns:
            Array von Beat-Zeitpunkten
        """
        try:
            tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units='time')
            return beats
        except Exception:
            return np.array([])
    
    def analyze_beat_intervals(self, beats: np.ndarray) -> Tuple[int, int]:
        """
        Analysiert Beat-Intervalle zur Taktart-Schätzung.
        
        Args:
            beats: Array von Beat-Zeitpunkten
        
        Returns:
            Tuple von (numerator, denominator) - geschätzte Taktart
        """
        if len(beats) < 4:
            return (4, 4)  # Standard-Fallback
        
        # Berechne Intervalle zwischen Beats
        intervals = np.diff(beats)
        
        if len(intervals) == 0:
            return (4, 4)
        
        # Finde das häufigste Intervall (Grundschlag)
        median_interval = np.median(intervals)
        
        # Gruppiere Intervalle in "kurz" und "lang"
        # Ein Takt besteht normalerweise aus mehreren Beats
        threshold = median_interval * 1.5
        
        # Zähle Beats pro Gruppe (potentieller Takt)
        beat_groups = []
        current_group = []
        
        for i, interval in enumerate(intervals):
            if interval < threshold:
                current_group.append(interval)
            else:
                if len(current_group) > 0:
                    beat_groups.append(len(current_group) + 1)
                current_group = []
        
        if len(current_group) > 0:
            beat_groups.append(len(current_group) + 1)
        
        # Bestimme häufigste Gruppengröße
        if len(beat_groups) > 0:
            counter = Counter(beat_groups)
            most_common_beats = counter.most_common(1)[0][0]
            
            # Konvertiere zu Taktart
            if most_common_beats == 3:
                return (3, 4)
            elif most_common_beats == 2:
                return (2, 4)
            elif most_common_beats >= 4:
                return (4, 4)
            elif most_common_beats == 6:
                return (6, 8)
        
        # Fallback: Analysiere Periodizität mit Autokorrelation
        return self._detect_by_autocorrelation(beats)
    
    def _detect_by_autocorrelation(self, beats: np.ndarray) -> Tuple[int, int]:
        """
        Verwendet Autokorrelation zur Taktart-Erkennung.
        
        Args:
            beats: Array von Beat-Zeitpunkten
        
        Returns:
            Tuple von (numerator, denominator)
        """
        if len(beats) < 8:
            return (4, 4)
        
        # Erstelle binäres Signal für Beats
        duration = beats[-1] - beats[0]
        if duration == 0:
            return (4, 4)
        
        # Vereinfachte Analyse: Suche nach Periodizität
        intervals = np.diff(beats)
        median_interval = np.median(intervals)
        
        # Zähle wie viele Beats in einem "Takt" passen könnten
        # Ein Takt ist normalerweise 2-4 mal so lang wie ein Beat
        if median_interval > 0:
            beats_per_measure = []
            for multiplier in [2, 3, 4, 6]:
                measure_length = median_interval * multiplier
                # Zähle wie viele vollständige Takte in der Gesamtlänge passen
                num_measures = int(duration / measure_length)
                if num_measures > 0:
                    beats_per_measure.append((multiplier, num_measures))
            
            if beats_per_measure:
                # Wähle die häufigste Taktlänge
                beats_per_measure.sort(key=lambda x: x[1], reverse=True)
                beats_in_measure = beats_per_measure[0][0]
                
                if beats_in_measure == 3:
                    return (3, 4)
                elif beats_in_measure == 2:
                    return (2, 4)
                elif beats_in_measure == 6:
                    return (6, 8)
        
        return (4, 4)  # Standard-Fallback
    
    def detect_time_signature(self, y: np.ndarray, sr: int) -> Tuple[int, int]:
        """
        Erkennt die Taktart eines Audio-Signals.
        
        Args:
            y: Audio-Daten
            sr: Sample-Rate
        
        Returns:
            Tuple von (numerator, denominator) - geschätzte Taktart
        """
        # Methode 1: Beat-basierte Analyse
        beats = self.detect_beats(y, sr)
        if len(beats) >= 4:
            signature = self.analyze_beat_intervals(beats)
            if signature != (4, 4) or len(beats) < 8:
                return signature
        
        # Methode 2: Onset-basierte Analyse als Fallback
        onsets = self.detect_onsets(y, sr)
        if len(onsets) >= 4:
            # Konvertiere Onsets zu "Beats" für Analyse
            onset_intervals = np.diff(onsets)
            if len(onset_intervals) > 0:
                median_interval = np.median(onset_intervals)
                # Vereinfachte Schätzung basierend auf Onset-Dichte
                if median_interval > 0:
                    # Wenn viele Onsets pro Sekunde -> komplexeres Pattern
                    onsets_per_second = 1.0 / median_interval
                    if onsets_per_second > 3:
                        return (4, 4)
                    elif onsets_per_second > 2:
                        return (3, 4)
                    else:
                        return (2, 4)
        
        # Standard-Fallback
        return (4, 4)
