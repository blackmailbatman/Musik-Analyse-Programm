"""
Hauptprogramm mit GUI für Musik-Analyse.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import threading
import json
from pathlib import Path
from typing import Optional
import numpy as np

import sys
from pathlib import Path

# Füge src-Verzeichnis zum Python-Path hinzu
src_path = Path(__file__).parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from audio_analyzer import AudioAnalyzer
from bpm_detector import BPMDetector
from time_signature import TimeSignatureDetector
from instrument_detector import InstrumentDetector
from waveform_visualizer import WaveformVisualizer


class MusicAnalysisApp:
    """Hauptanwendung mit GUI."""
    
    def __init__(self, root: tk.Tk):
        """
        Initialisiert die Anwendung.
        
        Args:
            root: Tkinter Root-Fenster
        """
        self.root = root
        self.root.title("Musik-Analyse Programm")
        self.root.geometry("1200x900")
        
        # Setze Standard-Pfad auf Music-Ordner
        self.music_folder = os.path.join(os.getcwd(), "Music")
        
        # Initialisiere Analyzer
        self.audio_analyzer = AudioAnalyzer()
        self.bpm_detector = BPMDetector()
        self.time_signature_detector = TimeSignatureDetector()
        self.instrument_detector = InstrumentDetector()
        self.waveform_visualizer = WaveformVisualizer()
        
        # Aktuelle Analyse-Ergebnisse
        self.current_results = {}
        self.current_audio_data = None  # (y, sr) für Visualisierung
        self.current_beats = None  # Beat-Positionen für Visualisierung
        self.current_bpm_segments = None  # Zeitvariante BPM-Segmente für Visualisierung
        self.waveform_toolbar = None  # Navigation Toolbar für Waveform
        
        # Erstelle GUI
        self.create_widgets()
    
    def create_widgets(self):
        """Erstellt die GUI-Widgets."""
        # Hauptframe
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # Titel
        title_label = ttk.Label(
            main_frame,
            text="Musik-Analyse Programm",
            font=("Arial", 16, "bold")
        )
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Dateiauswahl-Frame
        file_frame = ttk.LabelFrame(main_frame, text="Dateiauswahl", padding="10")
        file_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        file_frame.columnconfigure(1, weight=1)
        
        ttk.Label(file_frame, text="Musik-Ordner:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.folder_var = tk.StringVar(value=self.music_folder)
        folder_entry = ttk.Entry(file_frame, textvariable=self.folder_var, width=50)
        folder_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        
        ttk.Button(
            file_frame,
            text="Ordner wählen",
            command=self.select_folder
        ).grid(row=0, column=2)
        
        ttk.Button(
            file_frame,
            text="Datei wählen",
            command=self.select_file
        ).grid(row=1, column=0, columnspan=3, pady=(10, 0), sticky=(tk.W, tk.E))
        
        # Dateiliste
        list_frame = ttk.LabelFrame(main_frame, text="Verfügbare Dateien", padding="10")
        list_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Scrollbare Liste
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        self.file_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set)
        self.file_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.config(command=self.file_listbox.yview)
        
        # Buttons-Frame
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=2, pady=(0, 10))
        
        ttk.Button(
            button_frame,
            text="Analysieren",
            command=self.start_analysis
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(
            button_frame,
            text="Ergebnisse exportieren",
            command=self.export_results
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(
            button_frame,
            text="Ordner aktualisieren",
            command=self.refresh_file_list
        ).pack(side=tk.LEFT)
        
        # Fortschrittsanzeige
        self.progress_var = tk.StringVar(value="Bereit")
        progress_label = ttk.Label(main_frame, textvariable=self.progress_var)
        progress_label.grid(row=4, column=0, columnspan=2, pady=(0, 10))
        
        self.progress_bar = ttk.Progressbar(
            main_frame,
            mode='indeterminate',
            length=400
        )
        self.progress_bar.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Ergebnisanzeige - Links: Text, Rechts: Visualisierung
        result_frame = ttk.LabelFrame(main_frame, text="Analyse-Ergebnisse", padding="10")
        result_frame.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        result_frame.columnconfigure(0, weight=1)
        result_frame.columnconfigure(1, weight=2)
        result_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(6, weight=1)
        
        # Linke Seite: Text-Ergebnisse
        text_frame = ttk.Frame(result_frame)
        text_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)
        
        self.result_text = scrolledtext.ScrolledText(
            text_frame,
            height=15,
            wrap=tk.WORD,
            state=tk.DISABLED,
            width=40
        )
        self.result_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Rechte Seite: Waveform-Visualisierung
        viz_frame = ttk.LabelFrame(result_frame, text="Waveform mit BPM-Bereichen", padding="5")
        viz_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(10, 0))
        viz_frame.columnconfigure(0, weight=1)
        viz_frame.rowconfigure(0, weight=1)
        
        self.waveform_canvas = None
        self.waveform_frame = ttk.Frame(viz_frame)
        self.waveform_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.waveform_frame.columnconfigure(0, weight=1)
        self.waveform_frame.rowconfigure(0, weight=1)
        
        # Lade initial Dateiliste
        self.refresh_file_list()
    
    def select_folder(self):
        """Öffnet Dialog zur Ordnerauswahl."""
        folder = filedialog.askdirectory(initialdir=self.music_folder)
        if folder:
            self.music_folder = folder
            self.folder_var.set(folder)
            self.refresh_file_list()
    
    def select_file(self):
        """Öffnet Dialog zur Dateiauswahl."""
        file_path = filedialog.askopenfilename(
            initialdir=self.music_folder,
            title="Musikdatei wählen",
            filetypes=[
                ("Audio-Dateien", "*.mp3 *.wav *.flac *.m4a *.mp4"),
                ("Alle Dateien", "*.*")
            ]
        )
        if file_path:
            # Füge zur Liste hinzu, wenn nicht bereits vorhanden
            if file_path not in self.file_listbox.get(0, tk.END):
                self.file_listbox.insert(tk.END, file_path)
    
    def refresh_file_list(self):
        """Aktualisiert die Dateiliste aus dem Music-Ordner."""
        self.file_listbox.delete(0, tk.END)
        
        if not os.path.exists(self.music_folder):
            return
        
        # Unterstützte Audio-Formate
        audio_extensions = ['.mp3', '.wav', '.flac', '.m4a', '.mp4', '.ogg', '.aac']
        
        for file_name in os.listdir(self.music_folder):
            file_path = os.path.join(self.music_folder, file_name)
            if os.path.isfile(file_path):
                ext = os.path.splitext(file_name)[1].lower()
                if ext in audio_extensions:
                    self.file_listbox.insert(tk.END, file_path)
    
    def get_selected_file(self) -> Optional[str]:
        """Gibt die ausgewählte Datei zurück."""
        selection = self.file_listbox.curselection()
        if selection:
            return self.file_listbox.get(selection[0])
        return None
    
    def start_analysis(self):
        """Startet die Analyse in einem separaten Thread."""
        file_path = self.get_selected_file()
        
        if not file_path:
            messagebox.showwarning("Keine Datei", "Bitte wählen Sie eine Datei aus.")
            return
        
        if not os.path.exists(file_path):
            messagebox.showerror("Fehler", "Die ausgewählte Datei existiert nicht.")
            return
        
        # Starte Analyse in separatem Thread
        thread = threading.Thread(target=self.analyze_file, args=(file_path,))
        thread.daemon = True
        thread.start()
    
    def analyze_file(self, file_path: str):
        """Führt die Analyse einer Datei durch."""
        try:
            # Aktiviere Fortschrittsanzeige
            self.root.after(0, self.progress_bar.start)
            self.root.after(0, lambda: self.progress_var.set("Lade Audio..."))
            
            # Prüfe Cache
            cached_results = self.audio_analyzer.load_cache(file_path)
            if cached_results:
                self.root.after(0, lambda: self.progress_var.set("Lade aus Cache..."))
                self.current_results = cached_results
                self.root.after(0, self.display_results)
                self.root.after(0, self.progress_bar.stop)
                return
            
            # Lade Audio
            y, sr = self.audio_analyzer.load_audio(file_path)
            
            # Speichere Audio-Daten für Visualisierung
            self.current_audio_data = (y, sr)
            
            # BPM-Erkennung
            self.root.after(0, lambda: self.progress_var.set("Erkenne BPM..."))
            bpm = self.bpm_detector.detect_bpm(y, sr, file_path)
            
            # Erkenne Beats für Visualisierung
            self.root.after(0, lambda: self.progress_var.set("Erkenne Taktschläge..."))
            beats = self.waveform_visualizer.detect_beats(y, sr)
            self.current_beats = beats
            
            # Erkenne zeitvariante BPM für Visualisierung (asynchron im Hintergrund)
            # Setze zunächst None, wird später berechnet
            self.current_bpm_segments = None
            
            # Taktart-Erkennung
            self.root.after(0, lambda: self.progress_var.set("Erkenne Taktart..."))
            time_signature = self.time_signature_detector.detect_time_signature(y, sr)
            
            # Instrumentenerkennung
            self.root.after(0, lambda: self.progress_var.set("Erkenne Instrumente..."))
            instruments = self.instrument_detector.detect_instruments(file_path)
            
            # Speichere Ergebnisse
            self.current_results = {
                'file_path': file_path,
                'file_name': os.path.basename(file_path),
                'bpm': round(bpm, 2),
                'time_signature': f"{time_signature[0]}/{time_signature[1]}",
                'instruments': instruments
            }
            
            # Cache Ergebnisse
            self.audio_analyzer.save_cache(file_path, self.current_results)
            
            # Zeige Ergebnisse
            self.root.after(0, self.display_results)
            self.root.after(0, self.display_waveform)
            self.root.after(0, lambda: self.progress_var.set("Analyse abgeschlossen!"))
            self.root.after(0, self.progress_bar.stop)
            
            # Berechne zeitvariante BPM asynchron im Hintergrund
            self.root.after(0, lambda: self.progress_var.set("Berechne BPM-Bereiche..."))
            thread_bpm = threading.Thread(target=self.calculate_bpm_segments_background, args=(y, sr))
            thread_bpm.daemon = True
            thread_bpm.start()
            
        except Exception as e:
            import traceback
            error_msg = f"Fehler bei der Analyse:\n{str(e)}"
            # Zeige detaillierte Fehlermeldung für Debugging
            full_error = traceback.format_exc()
            print(f"Vollständiger Fehler:\n{full_error}")  # Für Debugging in Konsole
            self.root.after(0, lambda: messagebox.showerror("Fehler", error_msg))
            self.root.after(0, lambda: self.progress_var.set(f"Fehler: {str(e)[:50]}..."))
            self.root.after(0, self.progress_bar.stop)
    
    def display_results(self):
        """Zeigt die Analyse-Ergebnisse an."""
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        
        if not self.current_results:
            self.result_text.insert(tk.END, "Keine Ergebnisse verfügbar.")
            self.result_text.config(state=tk.DISABLED)
            return
        
        results = self.current_results
        
        output = f"Datei: {results.get('file_name', 'Unbekannt')}\n"
        output += "=" * 60 + "\n\n"
        
        output += f"BPM: {results.get('bpm', 'N/A')}\n\n"
        
        output += f"Taktart: {results.get('time_signature', 'N/A')}\n\n"
        
        instruments = results.get('instruments', [])
        if instruments:
            output += "Erkannte Instrumente:\n"
            for instrument in instruments:
                output += f"  • {instrument}\n"
        else:
            output += "Erkannte Instrumente: Keine erkannt\n"
        
        self.result_text.insert(1.0, output)
        self.result_text.config(state=tk.DISABLED)
    
    def calculate_bpm_segments_background(self, y: np.ndarray, sr: int):
        """Berechnet BPM-Segmente im Hintergrund und aktualisiert die Visualisierung."""
        try:
            bpm_segments = self.bpm_detector.detect_time_varying_bpm(y, sr)
            self.current_bpm_segments = bpm_segments
            
            # Aktualisiere Visualisierung im Hauptthread
            self.root.after(0, self.update_waveform_bpm_segments)
        except Exception as e:
            print(f"Fehler bei BPM-Segment-Berechnung: {str(e)}")
            # Fallback: Verwende konstante BPM
            duration = len(y) / sr
            times = np.array([0, duration])
            bpm = self.bpm_detector.detect_bpm(y, sr)
            bpms = np.array([bpm, bpm])
            self.current_bpm_segments = (times, bpms)
            self.root.after(0, self.update_waveform_bpm_segments)
    
    def update_waveform_bpm_segments(self):
        """Aktualisiert die Waveform-Visualisierung mit BPM-Segmenten."""
        if self.waveform_canvas is None or self.current_audio_data is None:
            return
        
        try:
            y, sr = self.current_audio_data
            title = f"Waveform: {self.current_results.get('file_name', 'Unbekannt')}"
            
            # Erstelle neue Visualisierung mit BPM-Segmenten
            old_canvas = self.waveform_canvas
            old_toolbar = self.waveform_toolbar
            
            self.waveform_canvas, self.waveform_toolbar = self.waveform_visualizer.visualize_in_gui(
                self.waveform_frame,
                y,
                sr,
                self.current_beats,
                title,
                self.current_bpm_segments
            )
            
            # Entferne alte Visualisierung
            if old_canvas is not None:
                old_canvas.get_tk_widget().destroy()
            if old_toolbar is not None:
                old_toolbar.destroy()
            
            # Packe neue Visualisierung
            self.waveform_canvas.draw()
            self.waveform_toolbar.pack(side=tk.BOTTOM, fill=tk.X)
            self.waveform_canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
            
            self.root.after(0, lambda: self.progress_var.set("Analyse abgeschlossen!"))
        except Exception as e:
            print(f"Fehler bei Waveform-Update: {str(e)}")
    
    def display_waveform(self):
        """Zeigt die Waveform-Visualisierung an."""
        # Entferne alte Visualisierung falls vorhanden
        if self.waveform_canvas is not None:
            self.waveform_canvas.get_tk_widget().destroy()
            self.waveform_canvas = None
        if hasattr(self, 'waveform_toolbar') and self.waveform_toolbar is not None:
            self.waveform_toolbar.destroy()
            self.waveform_toolbar = None
        
        # Prüfe ob Audio-Daten vorhanden sind
        if self.current_audio_data is None:
            return
        
        y, sr = self.current_audio_data
        
        # Erstelle Visualisierung (ohne BPM-Segmente, werden später hinzugefügt)
        try:
            title = f"Waveform: {self.current_results.get('file_name', 'Unbekannt')}"
            self.waveform_canvas, self.waveform_toolbar = self.waveform_visualizer.visualize_in_gui(
                self.waveform_frame,
                y,
                sr,
                self.current_beats,
                title,
                None  # Keine BPM-Segmente initial
            )
            self.waveform_canvas.draw()
            
            # Packe Toolbar und Canvas
            self.waveform_toolbar.pack(side=tk.BOTTOM, fill=tk.X)
            self.waveform_canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        except Exception as e:
            print(f"Fehler bei Waveform-Visualisierung: {str(e)}")
            import traceback
            traceback.print_exc()
            # Zeige Fehlermeldung in Visualisierungsbereich
            error_label = ttk.Label(
                self.waveform_frame,
                text=f"Visualisierung konnte nicht erstellt werden:\n{str(e)}",
                foreground="red"
            )
            error_label.pack(expand=True)
    
    def export_results(self):
        """Exportiert die Ergebnisse als JSON oder CSV."""
        if not self.current_results:
            messagebox.showwarning("Keine Ergebnisse", "Keine Ergebnisse zum Exportieren verfügbar.")
            return
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[
                ("JSON-Datei", "*.json"),
                ("CSV-Datei", "*.csv"),
                ("Alle Dateien", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            if file_path.endswith('.json'):
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(self.current_results, f, indent=2, ensure_ascii=False)
            elif file_path.endswith('.csv'):
                import csv
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Eigenschaft', 'Wert'])
                    writer.writerow(['Datei', self.current_results.get('file_name', '')])
                    writer.writerow(['BPM', self.current_results.get('bpm', '')])
                    writer.writerow(['Taktart', self.current_results.get('time_signature', '')])
                    instruments = ', '.join(self.current_results.get('instruments', []))
                    writer.writerow(['Instrumente', instruments])
            
            messagebox.showinfo("Erfolg", f"Ergebnisse wurden exportiert nach:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Exportieren: {str(e)}")


def main():
    """Hauptfunktion."""
    root = tk.Tk()
    app = MusicAnalysisApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
