"""
anonymize.py
Anonimización de datos para cumplir con privacidad (k-anonymity espacial).

Técnicas:
- Redondeo de coordenadas (lat/lon) a N decimales
- Eliminación de celdas con < k registros
- Eliminación de IDs directos
"""
import pandas as pd
import logging
from pathlib import Path
from typing import Optional

from .config import DATA_PROCESSED

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def redondear_coordenadas(df: pd.DataFrame, decimales: int = 3) -> pd.DataFrame:
    """
    Redondea lat/lon a N decimales para reducir precisión espacial.
    
    - 3 decimales ≈ 111m (recomendado para privacidad urbana)
    - 2 decimales ≈ 1.1km
    """
    df = df.copy()
    df["pickup_longitude"] = df["pickup_longitude"].round(decimales)
    df["pickup_latitude"] = df["pickup_latitude"].round(decimales)
    df["dropoff_longitude"] = df["dropoff_longitude"].round(decimales)
    df["dropoff_latitude"] = df["dropoff_latitude"].round(decimales)
    logger.info(f"Coordenadas redondeadas a {decimales} decimales")
    return df


def aplicar_k_anonymity(df: pd.DataFrame, k: int = 5) -> pd.DataFrame:
    """
    Elimina registros de celdas espaciales con < k ocurrencias.
    
    Agrupa por (pickup_lat, pickup_lon) y solo conserva grupos con >= k registros.
    """
    df = df.copy()
    antes = len(df)
    
    # Contar ocurrencias por celda de pickup
    conteos = df.groupby(["pickup_latitude", "pickup_longitude"]).size()
    celdas_validas = conteos[conteos >= k].index
    
    # Filtrar
    df = df[df.set_index(["pickup_latitude", "pickup_longitude"]).index.isin(celdas_validas)]
    
    eliminadas = antes - len(df)
    logger.info(f"k-anonymity (k={k}): eliminadas {eliminadas} filas ({eliminadas/antes*100:.1f}%)")
    return df


def eliminar_ids_directos(df: pd.DataFrame) -> pd.DataFrame:
    """Elimina columnas de identificadores directos que podrían reidentificar usuarios."""
    df = df.copy()
    columnas_a_eliminar = ["id"]  # Añade más si es necesario
    for col in columnas_a_eliminar:
        if col in df.columns:
            df = df.drop(columns=[col])
            logger.info(f"Columna '{col}' eliminada")
    return df


def anonimizar_dataset(
    df: pd.DataFrame,
    decimales: int = 3,
    k: int = 5,
    eliminar_ids: bool = True
) -> pd.DataFrame:
    """Pipeline completo de anonimización."""
    logger.info(f"Iniciando anonimización (decimales={decimales}, k={k}, eliminar_ids={eliminar_ids})")
    df = redondear_coordenadas(df, decimales)
    df = aplicar_k_anonymity(df, k)
    if eliminar_ids:
        df = eliminar_ids_directos(df)
    logger.info(f"Anonimización completada. Dataset final: {len(df)} filas.")
    return df


def main():
    """Carga dataset procesado, aplica anonimización y guarda resultado."""
    path_in = DATA_PROCESSED / "train_processed_sample.csv.gz"
    path_out = DATA_PROCESSED / "train_anonymized.csv.gz"
    
    if not path_in.exists():
        raise FileNotFoundError(f"No existe {path_in}. Ejecuta primero scripts/app.py")
    
    logger.info(f"Cargando dataset desde {path_in}")
    df = pd.read_csv(path_in)
    
    # Aplicar anonimización
    df_anon = anonimizar_dataset(df, decimales=3, k=5, eliminar_ids=True)
    
    # Guardar
    df_anon.to_csv(path_out, index=False, compression="gzip")
    logger.info(f"Dataset anonimizado guardado en: {path_out}")
    print(f"\n-> Dataset anonimizado guardado: {path_out}")
    print(f"   Filas originales: {len(df):,}")
    print(f"   Filas anonimizadas: {len(df_anon):,}")
    print(f"   Tasa de retención: {len(df_anon)/len(df)*100:.1f}%")


if __name__ == "__main__":
    main()
