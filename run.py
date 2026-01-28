"""
Einfacher Startpunkt für das Musik-Analyse Programm.
"""

import sys
from pathlib import Path

# Füge src-Verzeichnis zum Python-Path hinzu
src_path = Path(__file__).parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from main import main

if __name__ == "__main__":
    main()
