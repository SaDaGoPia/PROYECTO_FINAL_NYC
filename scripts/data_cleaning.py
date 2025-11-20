"""
data_cleaning.py
Módulo centralizado con funciones de limpieza y featurización reutilizables.
"""
import numpy as np
import pandas as pd


def calcular_distancia_haversine(lon1, lat1, lon2, lat2):
    """Calcula la distancia Haversine en km para vectores numpy/pandas."""
    R = 6371.0
    lon1, lat1, lon2, lat2 = map(np.radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    c = 2 * np.arcsin(np.sqrt(a))
    return R * c


def limpiar_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """
    Limpieza estándar del dataset NYC Taxi.
    
    - Convierte fechas
    - Elimina outliers geográficos y de duración
    - Filtra pasajeros inválidos
    """
    df = df.copy()
    
    # Convertir fechas
    df["pickup_datetime"] = pd.to_datetime(df["pickup_datetime"], errors="coerce")
    df["dropoff_datetime"] = pd.to_datetime(df["dropoff_datetime"], errors="coerce")
    df = df.dropna(subset=["pickup_datetime", "dropoff_datetime"])
    
    # Filtros de calidad
    df_antes = len(df)
    df = df[df["passenger_count"] > 0]
    df = df[(df["trip_duration"] > 60) & (df["trip_duration"] < 86400)]
    df = df[(df["pickup_longitude"].between(-74.3, -73.7)) & (df["dropoff_longitude"].between(-74.3, -73.7))]
    df = df[(df["pickup_latitude"].between(40.5, 41.0)) & (df["dropoff_latitude"].between(40.5, 41.0))]
    
    filas_eliminadas = df_antes - len(df)
    print(f"-> Se eliminaron {filas_eliminadas} filas con outliers/nulos ({filas_eliminadas/df_antes*100:.1f}%).")
    
    return df


def agregar_features_temporales(df: pd.DataFrame) -> pd.DataFrame:
    """
    Agrega features temporales basadas en pickup_datetime.
    
    - hora_recogida (0-23)
    - dia_semana (0=Lunes, 6=Domingo)
    - mes (1-12)
    """
    df = df.copy()
    df["hora_recogida"] = df["pickup_datetime"].dt.hour
    df["dia_semana"] = df["pickup_datetime"].dt.dayofweek
    df["mes"] = df["pickup_datetime"].dt.month
    return df


def agregar_distancia(df: pd.DataFrame) -> pd.DataFrame:
    """Agrega columna distancia_km usando Haversine."""
    df = df.copy()
    df["distancia_km"] = calcular_distancia_haversine(
        df["pickup_longitude"], df["pickup_latitude"], 
        df["dropoff_longitude"], df["dropoff_latitude"]
    )
    return df


def pipeline_limpieza_completa(df: pd.DataFrame) -> pd.DataFrame:
    """Pipeline completo: limpieza + features temporales + distancia."""
    df = limpiar_dataset(df)
    df = agregar_features_temporales(df)
    df = agregar_distancia(df)
    print(f"-> Pipeline de limpieza completado. Dataset final: {len(df)} filas.")
    return df
