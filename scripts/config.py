"""
config.py
Rutas y constantes centralizadas del proyecto.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw" / "train.csv"
DATA_PROCESSED = ROOT / "data" / "processed"
MODELS_DIR = ROOT / "models"
DOCS_DIR = ROOT / "docs"

for p in (DATA_PROCESSED, MODELS_DIR, DOCS_DIR):
    p.mkdir(parents=True, exist_ok=True)

# Parámetros por defecto (si se usan en el futuro)
NROWS_SAMPLE = 200000