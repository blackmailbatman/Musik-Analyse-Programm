"""
Instrumentenerkennung mit Spleeter (Source Separation) und Spektralanalyse.
"""

import librosa
import numpy as np
from typing import List, Dict, Optional
import os
import tempfile
import shutil


class InstrumentDetector:
    """Erkennt Instrumente in Audio-Dateien durch Source Separation und Spektralanalyse."""
    
    def __init__(self):
        """Initialisiert den Instrument-Detector."""
        self.instrument_features = {
            'vocals': {
                'freq_range': (80, 2000),
                'spectral_centroid_range': (1000, 4000),
                'zcr_range': (0.1, 0.3),
            },
            'drums': {
                'freq_range': (20, 200),
                'spectral_centroid_range': (500, 3000),
                'zcr_range': (0.05, 0.15),
            },
            'bass': {
                'freq_range': (20, 300),
                'spectral_centroid_range': (100, 800),
                'zcr_range': (0.02, 0.1),
            },
            'piano': {
                'freq_range': (50, 4000),
                'spectral_centroid_range': (500, 2500),
                'zcr_range': (0.05, 0.2),
            },
            'guitar': {
                'freq_range': (80, 2000),
                'spectral_centroid_range': (500, 3000),
                'zcr_range': (0.08, 0.25),
            },
        }
    
    def separate_sources(self, file_path: str) -> Optional[tuple]:
        """
        Trennt Audio in verschiedene Quellen mit Spleeter.
        
        Args:
            file_path: Pfad zur Audio-Datei
        
        Returns:
            Tuple von (stems_dict, output_dir) oder None bei Fehler
            stems_dict: Dictionary mit Pfaden zu getrennten Stems
            output_dir: Temporäres Verzeichnis (zum Aufräumen)
        """
        try:
            from spleeter.separator import Separator
            
            # Verwende 5stems Modell für beste Trennung
            separator = Separator('spleeter:5stems-16kHz')
            
            # Erstelle temporäres Verzeichnis für Output
            output_dir = tempfile.mkdtemp()
            
            # Trenne Audio
            separator.separate_to_file(file_path, output_dir)
            
            # Finde die generierten Dateien
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            stem_dir = os.path.join(output_dir, base_name)
            
            if not os.path.exists(stem_dir):
                return None
            
            stems = {}
            for stem_name in ['vocals', 'drums', 'bass', 'piano', 'other']:
                stem_file = os.path.join(stem_dir, f'{stem_name}.wav')
                if os.path.exists(stem_file):
                    stems[stem_name] = stem_file
            
            return (stems, output_dir) if stems else None
            
        except ImportError:
            # Spleeter nicht verfügbar, verwende alternative Methode
            return None
        except Exception as e:
            print(f"Fehler bei Source Separation: {str(e)}")
            return None
    
    def analyze_stem(self, stem_path: str) -> Dict[str, float]:
        """
        Analysiert ein einzelnes Stem auf Audio-Features.
        
        Args:
            stem_path: Pfad zum Stem
        
        Returns:
            Dictionary mit Audio-Features
        """
        try:
            y, sr = librosa.load(stem_path, sr=22050)
            
            # Berechne verschiedene Features
            spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
            zcr = librosa.feature.zero_crossing_rate(y)[0]
            
            # Frequenzspektrum
            stft = librosa.stft(y)
            magnitude = np.abs(stft)
            frequencies = librosa.fft_frequencies(sr=sr)
            
            # Finde dominante Frequenzen
            power = np.sum(magnitude, axis=1)
            dominant_freq_idx = np.argmax(power)
            dominant_freq = frequencies[dominant_freq_idx]
            
            return {
                'spectral_centroid_mean': float(np.mean(spectral_centroids)),
                'spectral_centroid_std': float(np.std(spectral_centroids)),
                'zcr_mean': float(np.mean(zcr)),
                'zcr_std': float(np.std(zcr)),
                'dominant_frequency': float(dominant_freq),
                'rms_energy': float(np.mean(librosa.feature.rms(y=y)[0])),
            }
        except Exception:
            return {}
    
    def classify_instrument(self, features: Dict[str, float], stem_name: str) -> List[str]:
        """
        Klassifiziert Instrumente basierend auf Features.
        
        Args:
            features: Audio-Features
            stem_name: Name des Stems (vocals, drums, etc.)
        
        Returns:
            Liste von erkannten Instrumenten
        """
        if not features:
            return []
        
        detected_instruments = []
        
        # Basierend auf Stem-Name
        stem_mapping = {
            'vocals': ['Vocals', 'Gesang'],
            'drums': ['Schlagzeug', 'Drums', 'Percussion'],
            'bass': ['Bass', 'E-Bass', 'Kontrabass'],
            'piano': ['Klavier', 'Piano'],
            'other': []
        }
        
        if stem_name in stem_mapping:
            detected_instruments.extend(stem_mapping[stem_name])
        
        # Zusätzliche Klassifikation basierend auf Features
        spectral_centroid = features.get('spectral_centroid_mean', 0)
        zcr = features.get('zcr_mean', 0)
        dominant_freq = features.get('dominant_frequency', 0)
        rms = features.get('rms_energy', 0)
        
        # Gitarre-Erkennung
        if (400 <= dominant_freq <= 2000 and 
            0.08 <= zcr <= 0.25 and 
            rms > 0.01):
            if 'Gitarre' not in detected_instruments:
                detected_instruments.append('Gitarre')
        
        # Klavier-Erkennung (zusätzlich zu Piano-Stem)
        if (500 <= spectral_centroid <= 2500 and 
            0.05 <= zcr <= 0.2 and
            stem_name != 'piano'):
            if 'Klavier' not in detected_instruments:
                detected_instruments.append('Klavier')
        
        # Synthesizer-Erkennung
        if (spectral_centroid > 2000 and 
            zcr < 0.1 and
            rms > 0.005):
            if 'Synthesizer' not in detected_instruments:
                detected_instruments.append('Synthesizer')
        
        return detected_instruments
    
    def detect_instruments(self, file_path: str) -> List[str]:
        """
        Erkennt Instrumente in einer Audio-Datei.
        
        Args:
            file_path: Pfad zur Audio-Datei
        
        Returns:
            Liste von erkannten Instrumenten
        """
        all_instruments = []
        
        # Versuche Source Separation
        separation_result = self.separate_sources(file_path)
        
        if separation_result:
            stems, output_dir = separation_result
            
            # Analysiere jedes Stem
            for stem_name, stem_path in stems.items():
                features = self.analyze_stem(stem_path)
                instruments = self.classify_instrument(features, stem_name)
                all_instruments.extend(instruments)
            
            # Aufräumen: Lösche temporäres Verzeichnis
            try:
                if os.path.exists(output_dir):
                    shutil.rmtree(output_dir)
            except Exception:
                pass
        else:
            # Fallback: Analysiere gesamtes Audio
            try:
                y, sr = librosa.load(file_path, sr=22050)
                features = {
                    'spectral_centroid_mean': float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)[0])),
                    'zcr_mean': float(np.mean(librosa.feature.zero_crossing_rate(y)[0])),
                    'rms_energy': float(np.mean(librosa.feature.rms(y=y)[0])),
                }
                
                # Vereinfachte Klassifikation ohne Separation
                spectral_centroid = features['spectral_centroid_mean']
                zcr = features['zcr_mean']
                rms = features['rms_energy']
                
                if rms > 0.01:
                    if 100 <= spectral_centroid <= 800:
                        all_instruments.append('Bass')
                    if 500 <= spectral_centroid <= 3000:
                        all_instruments.append('Gitarre')
                    if spectral_centroid > 2000:
                        all_instruments.append('Vocals')
                    if zcr < 0.1:
                        all_instruments.append('Schlagzeug')
            except Exception:
                pass
        
        # Entferne Duplikate und sortiere
        unique_instruments = list(dict.fromkeys(all_instruments))  # Behält Reihenfolge bei
        return unique_instruments if unique_instruments else ['Unbekannt']
