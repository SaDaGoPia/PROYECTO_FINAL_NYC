"""
app.py
Pipeline simple: carga, enriquecimiento opcional de clima (con caché), y preprocesamiento.
Ejecuta en local con pandas; rutas relativas al proyecto.
"""

from pathlib import Path
import os
import pandas as pd
import numpy as np
import logging

try:
    from dotenv import load_dotenv  # opcional
    load_dotenv()
except Exception:
    pass

from .enrich_weather import enrich_with_open_meteo
from .data_cleaning import pipeline_limpieza_completa

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- CONFIGURACIÓN ---
PROYECTO_ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = PROYECTO_ROOT / "data" / "raw" / "train.csv"
DATA_PROCESSED_DIR = PROYECTO_ROOT / "data" / "processed"
DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

N_DATOS_A_ENRIQUECER = int(os.getenv("N_DATOS_A_ENRIQUECER", "200"))
ARCHIVO_JSON_ENRIQUECIDO = DATA_PROCESSED_DIR / "datos_enriquecidos.json"


def calcular_distancia_haversine(lon1, lat1, lon2, lat2):
    """Calcula la distancia Haversine en km para vectores numpy/pandas."""
    R = 6371.0
    lon1, lat1, lon2, lat2 = map(np.radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    c = 2 * np.arcsin(np.sqrt(a))
    return R * c


def enriquecer_muestra(df: pd.DataFrame, n: int) -> pd.DataFrame:
    """Enriquece una muestra con clima; usa caché si ya existe."""
    if ARCHIVO_JSON_ENRIQUECIDO.exists():
        print(f"-> Encontrado caché: {ARCHIVO_JSON_ENRIQUECIDO.name}. Saltando llamadas a API.")
        return pd.read_json(ARCHIVO_JSON_ENRIQUECIDO)

    print(f"\n--- Enriqueciendo una muestra de {n} filas con clima (Open-Meteo, sin API key) ---")
    muestra = df.head(n).copy()
    muestra["clima_en_recogida"] = enrich_with_open_meteo(muestra, PROYECTO_ROOT)
    muestra.to_json(ARCHIVO_JSON_ENRIQUECIDO, orient="records", force_ascii=False, indent=4)
    print(f"-> Guardado: {ARCHIVO_JSON_ENRIQUECIDO}")
    return muestra


def limpiar_y_featurizar(df: pd.DataFrame) -> pd.DataFrame:
    """Limpieza básica + features temporales y distancia."""
    df = df.copy()
    # Convertir fechas
    df["pickup_datetime"] = pd.to_datetime(df["pickup_datetime"], errors="coerce")
    df["dropoff_datetime"] = pd.to_datetime(df["dropoff_datetime"], errors="coerce")
    df = df.dropna(subset=["pickup_datetime", "dropoff_datetime"])  # filas inválidas

    # Filtros de calidad
    df_antes = len(df)
    df = df[df["passenger_count"] > 0]
    df = df[(df["trip_duration"] > 60) & (df["trip_duration"] < 86400)]
    df = df[(df["pickup_longitude"].between(-74.3, -73.7)) & (df["dropoff_longitude"].between(-74.3, -73.7))]
    df = df[(df["pickup_latitude"].between(40.5, 41.0)) & (df["dropoff_latitude"].between(40.5, 41.0))]
    print(f"-> Se eliminaron {df_antes - len(df)} filas con outliers/nulos.")

    # Features
    df["hora_recogida"] = df["pickup_datetime"].dt.hour
    df["dia_semana"] = df["pickup_datetime"].dt.dayofweek
    df["mes"] = df["pickup_datetime"].dt.month
    df["distancia_km"] = calcular_distancia_haversine(
        df["pickup_longitude"], df["pickup_latitude"], df["dropoff_longitude"], df["dropoff_latitude"]
    )
    return df


def main():
    logger.info("Iniciando pipeline de preprocesamiento")
    print("--- FASE 1: Cargando datos ---")
    if not DATA_RAW.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {DATA_RAW}")
    # Carga rápida (muestra grande) para limpieza
    df = pd.read_csv(DATA_RAW, nrows=200_000)
    logger.info(f"Cargados {len(df)} registros desde {DATA_RAW}")
    print(f"Se cargaron {len(df)} registros desde {DATA_RAW}.")

    # Enriquecimiento opcional (usa caché si existe)
    _ = enriquecer_muestra(df, N_DATOS_A_ENRIQUECER)

    print("\n--- FASE 2: Preprocesamiento y limpieza ---")
    df_proc = limpiar_y_featurizar(df)
    preview_cols = ["pickup_datetime", "hora_recogida", "dia_semana", "distancia_km", "trip_duration"]
    print("\n--- Vista rápida (5 filas) ---")
    print(df_proc[preview_cols].head())

    # Guardar dataset procesado ligero para pasos siguientes
    salida_csv = DATA_PROCESSED_DIR / "train_processed_sample.csv.gz"
    df_proc.to_csv(salida_csv, index=False, compression="gzip")
    logger.info(f"Dataset procesado guardado en: {salida_csv}")
    print(f"\n-> Guardado procesado de muestra en: {salida_csv}")
    print("\n--- Proceso completado ---")


if __name__ == "__main__":
    main()