"""
Visualisierung der Waveform mit eingezeichneten Taktschlägen.
"""

import librosa
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from typing import Tuple, Optional, List


class WaveformVisualizer:
    """Visualisiert Waveform mit Beat-Markierungen."""
    
    def __init__(self):
        """Initialisiert den Visualizer."""
        pass
    
    def detect_beats(self, y: np.ndarray, sr: int) -> np.ndarray:
        """
        Erkennt Beat-Positionen im Audio.
        
        Args:
            y: Audio-Daten
            sr: Sample-Rate
        
        Returns:
            Array von Beat-Zeitpunkten in Sekunden
        """
        try:
            tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units='time')
            return beats
        except Exception:
            # Fallback: Verwende Onsets
            try:
                onsets = librosa.onset.onset_detect(y=y, sr=sr, units='time')
                return onsets
            except Exception:
                return np.array([])
    
    def create_waveform_plot(
        self,
        y: np.ndarray,
        sr: int,
        beats: Optional[np.ndarray] = None,
        title: str = "Waveform mit Taktschlägen",
        bpm_segments: Optional[Tuple[np.ndarray, np.ndarray]] = None
    ) -> Figure:
        """
        Erstellt eine matplotlib Figure mit Waveform und Beat-Markierungen.
        
        Args:
            y: Audio-Daten
            sr: Sample-Rate
            beats: Optional - Array von Beat-Zeitpunkten
            title: Titel des Plots
        
        Returns:
            matplotlib Figure
        """
        # Erstelle Figure mit angepasstem Layout
        fig = Figure(figsize=(12, 4), dpi=100)
        ax = fig.add_subplot(111)
        fig.subplots_adjust(left=0.08, right=0.95, top=0.92, bottom=0.15)
        
        # Berechne Zeitachse
        duration = len(y) / sr
        times = np.linspace(0, duration, len(y))
        
        # Zeichne BPM-Bereiche als Hintergrund falls vorhanden
        if bpm_segments is not None:
            bpm_times, bpm_values = bpm_segments
            
            # Gruppiere ähnliche BPM-Werte zu Bereichen
            segments = self._group_bpm_segments(bpm_times, bpm_values)
            
            # Definiere Farbpalette für verschiedene BPM-Bereiche
            colors = plt.cm.viridis(np.linspace(0.2, 0.9, len(segments)))
            
            # Zeichne Hintergrund-Bereiche für jeden BPM-Segment
            y_max = np.max(np.abs(y))
            for i, (start_time, end_time, bpm_value) in enumerate(segments):
                ax.axvspan(start_time, end_time, alpha=0.15, color=colors[i % len(colors)], 
                          label=f'{bpm_value:.0f} BPM' if i < 5 else '')  # Max 5 Labels
        
        # Zeichne Waveform
        ax.plot(times, y, linewidth=0.5, color='#2E86AB', alpha=0.7)
        ax.fill_between(times, y, 0, alpha=0.3, color='#2E86AB')
        
        # Beat-Markierungen wurden entfernt auf Wunsch des Benutzers
        
        # Zeichne BPM-Linie falls zeitvariante BPM vorhanden
        if bpm_segments is not None:
            bpm_times, bpm_values = bpm_segments
            # Normalisiere BPM-Werte für Anzeige auf sekundärer y-Achse
            ax2 = ax.twinx()
            ax2.plot(bpm_times, bpm_values, color='red', linewidth=2, alpha=0.6, label='BPM')
            ax2.set_ylabel('BPM', fontsize=10, color='red')
            ax2.tick_params(axis='y', labelcolor='red')
            ax2.set_ylim(0, max(bpm_values) * 1.2)
            ax2.grid(True, alpha=0.2, linestyle=':', color='red')
        
        # Formatierung
        ax.set_xlabel('Zeit (Sekunden)', fontsize=10)
        ax.set_ylabel('Amplitude', fontsize=10)
        ax.set_title(title, fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3, linestyle='--')
        ax.set_xlim(0, duration)
        
        # Setze y-Limits für bessere Darstellung
        y_max = np.max(np.abs(y))
        ax.set_ylim(-y_max * 1.1, y_max * 1.1)
        
        # Zeige Legende (nur für BPM-Bereiche und BPM-Linie)
        handles, labels = ax.get_legend_handles_labels()
        if bpm_segments is not None:
            handles2, labels2 = ax2.get_legend_handles_labels()
            handles.extend(handles2)
            labels.extend(labels2)
        if handles:
            ax.legend(handles, labels, loc='upper right', fontsize=8, ncol=2)
        
        # Angepasstes Layout, damit nichts abgeschnitten wird
        fig.tight_layout(rect=[0, 0.05, 0.98, 0.98])
        return fig
    
    def _group_bpm_segments(self, times: np.ndarray, bpms: np.ndarray, threshold: float = 5.0) -> List[Tuple[float, float, float]]:
        """
        Gruppiert ähnliche BPM-Werte zu Segmenten.
        
        Args:
            times: Zeitpunkte
            bpms: BPM-Werte
            threshold: Schwellenwert für BPM-Änderung (in BPM)
        
        Returns:
            Liste von (start_time, end_time, avg_bpm) Tupeln
        """
        if len(times) == 0 or len(bpms) == 0:
            return []
        
        segments = []
        current_start = times[0]
        current_bpms = [bpms[0]]
        
        for i in range(1, len(times)):
            # Prüfe ob BPM-Änderung größer als Schwellenwert
            if abs(bpms[i] - np.mean(current_bpms)) > threshold:
                # Speichere aktuelles Segment
                segments.append((
                    current_start,
                    times[i-1],
                    np.mean(current_bpms)
                ))
                # Starte neues Segment
                current_start = times[i]
                current_bpms = [bpms[i]]
            else:
                current_bpms.append(bpms[i])
        
        # Füge letztes Segment hinzu
        if len(current_bpms) > 0:
            segments.append((
                current_start,
                times[-1],
                np.mean(current_bpms)
            ))
        
        return segments
    
    def visualize_in_gui(
        self,
        parent_widget,
        y: np.ndarray,
        sr: int,
        beats: Optional[np.ndarray] = None,
        title: str = "Waveform mit Taktschlägen",
        bpm_segments: Optional[Tuple[np.ndarray, np.ndarray]] = None
    ) -> Tuple[FigureCanvasTkAgg, NavigationToolbar2Tk]:
        """
        Erstellt eine Visualisierung in einem tkinter Widget mit Zoom- und Pan-Funktionalität.
        
        Args:
            parent_widget: tkinter Widget (z.B. Frame) für den Plot
            y: Audio-Daten
            sr: Sample-Rate
            beats: Optional - Array von Beat-Zeitpunkten
            title: Titel des Plots
        
        Returns:
            Tuple von (FigureCanvasTkAgg Widget, NavigationToolbar2Tk)
        """
        fig = self.create_waveform_plot(y, sr, beats, title, bpm_segments)
        canvas = FigureCanvasTkAgg(fig, parent_widget)
        
        # Erstelle Navigation Toolbar für Zoom und Pan
        toolbar = NavigationToolbar2Tk(canvas, parent_widget)
        toolbar.update()
        
        return canvas, toolbar
