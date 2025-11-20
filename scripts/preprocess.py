"""
preprocess.py
Carga por chunks (pandas) o con Spark si está disponible; limpia y genera features.
Guarda un dataset procesado en data/processed.
"""
from pathlib import Path
import pandas as pd
import numpy as np
from typing import Optional

from .config import DATA_RAW, DATA_PROCESSED, NROWS_SAMPLE


def calcular_distancia_haversine(lon1, lat1, lon2, lat2):
    R = 6371.0
    lon1, lat1, lon2, lat2 = map(np.radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    c = 2 * np.arcsin(np.sqrt(a))
    return R * c


def limpiar_y_featurizar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["pickup_datetime"] = pd.to_datetime(df["pickup_datetime"], errors="coerce")
    df["dropoff_datetime"] = pd.to_datetime(df["dropoff_datetime"], errors="coerce")
    df = df.dropna(subset=["pickup_datetime", "dropoff_datetime"]) 

    df = df[df["passenger_count"] > 0]
    df = df[(df["trip_duration"] > 60) & (df["trip_duration"] < 86400)]
    df = df[(df["pickup_longitude"].between(-74.3, -73.7)) & (df["dropoff_longitude"].between(-74.3, -73.7))]
    df = df[(df["pickup_latitude"].between(40.5, 41.0)) & (df["dropoff_latitude"].between(40.5, 41.0))]

    df["hora_recogida"] = df["pickup_datetime"].dt.hour
    df["dia_semana"] = df["pickup_datetime"].dt.dayofweek
    df["mes"] = df["pickup_datetime"].dt.month
    df["distancia_km"] = calcular_distancia_haversine(
        df["pickup_longitude"], df["pickup_latitude"], df["dropoff_longitude"], df["dropoff_latitude"]
    )
    return df


def procesar_en_pandas(path_csv: Path, chunksize: Optional[int] = 200_000) -> Path:
    """Procesa por chunks con pandas para escalar en memoria limitada."""
    salida = DATA_PROCESSED / "train_processed.csv.gz"
    writer = None
    total = 0
    for chunk in pd.read_csv(path_csv, chunksize=chunksize):
        dfc = limpiar_y_featurizar(chunk)
        if writer is None:
            dfc.to_csv(salida, index=False, compression="gzip")
        else:
            dfc.to_csv(salida, index=False, header=False, mode="a", compression="gzip")
        total += len(dfc)
        print(f"   + Procesadas {len(dfc)} filas (acumulado {total})")
    print(f"-> Guardado: {salida}")
    return salida


def procesar_con_spark(path_csv: Path) -> Path:
    """Si pyspark está disponible, procesa con Spark (agregación de ejemplo)."""
    try:
        from pyspark.sql import SparkSession
        from pyspark.sql.functions import hour, col
    except Exception:
        print("PySpark no está disponible; usando pandas.")
        return procesar_en_pandas(path_csv)

    spark = SparkSession.builder.appName("nyc-preprocess").getOrCreate()
    df = spark.read.csv(str(path_csv), header=True, inferSchema=True)
    df = df.dropna(subset=["pickup_datetime", "dropoff_datetime"])  # simplificado
    df = df.withColumn("hora_recogida", hour(col("pickup_datetime")))
    agg = df.groupBy("hora_recogida").count().orderBy("hora_recogida")
    salida = DATA_PROCESSED / "agg_trips_por_hora.parquet"
    agg.write.mode("overwrite").parquet(str(salida))
    spark.stop()
    print(f"-> Guardado: {salida}")
    return salida


def main():
    print("--- Preprocesamiento (pandas por chunks o Spark) ---")
    if not DATA_RAW.exists():
        raise FileNotFoundError(f"No existe: {DATA_RAW}")
    # Intentar Spark; si no, pandas
    procesar_con_spark(DATA_RAW)


if __name__ == "__main__":
    main()