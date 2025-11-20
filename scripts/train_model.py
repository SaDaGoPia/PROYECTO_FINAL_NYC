"""
train_model.py
Entrena un modelo para predecir trip_duration (segundos) usando features ingenierizadas.
Incluye pruebas no paramétricas (Mann-Whitney, KS) entre distribuciones por segmentos.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from typing import Tuple, Dict
import logging

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
import joblib

from scipy import stats

from .config import DATA_PROCESSED, MODELS_DIR

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def cargar_dataset() -> pd.DataFrame:
    path_csv = DATA_PROCESSED / "train_processed_sample.csv.gz"
    if not path_csv.exists():
        raise FileNotFoundError(
            f"No existe {path_csv}. Ejecuta primero scripts/app.py para generar el procesado."
        )
    df = pd.read_csv(path_csv)
    df["pickup_datetime"] = pd.to_datetime(df["pickup_datetime"])  # asegurar dtype
    return df


def split_temporal(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    corte = df["pickup_datetime"].quantile(0.8)
    train = df[df["pickup_datetime"] <= corte]
    test = df[df["pickup_datetime"] > corte]
    return train, test


def evaluar_distribuciones(train: pd.DataFrame, test: pd.DataFrame) -> None:
    """Pruebas no paramétricas entre train/test para trip_duration."""
    x = train["trip_duration"].values
    y = test["trip_duration"].values
    # Mann-Whitney U
    u_stat, u_p = stats.mannwhitneyu(x, y, alternative="two-sided")
    # Kolmogorov-Smirnov
    ks_stat, ks_p = stats.ks_2samp(x, y)
    print("\n--- Pruebas no paramétricas ---")
    print(f"Mann-Whitney U: U={u_stat:.2f}, p={u_p:.3e}")
    print(f"Kolmogorov-Smirnov: D={ks_stat:.3f}, p={ks_p:.3e}")


def resumen_insights(df: pd.DataFrame) -> None:
    """Genera insights accionables del dataset."""
    print("\n--- INSIGHTS ACCIONABLES ---")
    
    # Top 5 horas por número de viajes
    top_horas = df.groupby("hora_recogida").size().sort_values(ascending=False).head(5)
    print("\nTop 5 horas con más viajes:")
    for hora, count in top_horas.items():
        print(f"  {int(hora):02d}:00 - {count:,} viajes")
    
    # Duración media por día de semana
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    duracion_por_dia = df.groupby("dia_semana")["trip_duration"].mean()
    print("\nDuración promedio por día de semana:")
    for dia_num, dur in duracion_por_dia.items():
        print(f"  {dias[int(dia_num)]}: {dur/60:.1f} minutos")
    
    # Distancia promedio por hora
    dist_por_hora = df.groupby("hora_recogida")["distancia_km"].mean().round(2)
    print("\nDistancia promedio por hora (top 5):")
    for hora, dist in dist_por_hora.sort_values(ascending=False).head(5).items():
        print(f"  {int(hora):02d}:00 - {dist:.2f} km")


def entrenar_y_evaluar(train: pd.DataFrame, test: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    """Entrena modelos y devuelve test con predicciones y métricas."""
    y_train = train["trip_duration"].values
    y_test = test["trip_duration"].values

    features_num = ["distancia_km", "passenger_count", "hora_recogida", "dia_semana", "mes"]
    features_cat = ["vendor_id", "store_and_fwd_flag"]
    X_train = train[features_num + features_cat]
    X_test = test[features_num + features_cat]

    pre = ColumnTransformer(
        transformers=[
            ("num", "passthrough", features_num),
            ("cat", OneHotEncoder(handle_unknown="ignore"), features_cat),
        ]
    )

    modelos = {
        "baseline_lineal": LinearRegression(),
        "random_forest": RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1),
    }

    resultados = []
    for nombre, modelo in modelos.items():
        pipe = Pipeline(steps=[("pre", pre), ("model", modelo)])
        pipe.fit(X_train, y_train)
        pred = pipe.predict(X_test)
        mae = mean_absolute_error(y_test, pred)
        rmse = mean_squared_error(y_test, pred, squared=False)
        r2 = r2_score(y_test, pred)
        resultados.append((nombre, mae, rmse, r2))
        # Guardar modelo
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(pipe, MODELS_DIR / f"{nombre}.joblib")

    print("\n--- Resultados de modelos ---")
    mejor_modelo = None
    mejor_mae = float('inf')
    for nombre, mae, rmse, r2 in resultados:
        print(f"{nombre:16s} | MAE={mae:8.2f} | RMSE={rmse:8.2f} | R2={r2:6.3f}")
        if mae < mejor_mae:
            mejor_mae = mae
            mejor_modelo = nombre
    print(f"\nModelos guardados en: {MODELS_DIR}")
    
    # Cargar el mejor modelo y calcular MAE por hora
    logger.info(f"Calculando métricas segmentadas para el mejor modelo: {mejor_modelo}")
    pipe_mejor = joblib.load(MODELS_DIR / f"{mejor_modelo}.joblib")
    pred_test = pipe_mejor.predict(X_test)
    test_con_pred = test.copy()
    test_con_pred["prediccion"] = pred_test
    test_con_pred["error_abs"] = np.abs(test_con_pred["trip_duration"] - pred_test)
    
    # MAE por hora
    mae_por_hora = test_con_pred.groupby("hora_recogida")["error_abs"].mean().sort_values(ascending=False)
    print("\n--- MAE por hora (peores 5) ---")
    for hora, mae_h in mae_por_hora.head(5).items():
        print(f"  {int(hora):02d}:00 - MAE: {mae_h:.2f} segundos ({mae_h/60:.1f} min)")
    
    return test_con_pred, {"mejor_modelo": mejor_modelo, "mae_por_hora": mae_por_hora}


def main():
    logger.info("Iniciando entrenamiento de modelo")
    print("--- Entrenamiento de modelo ---")
    df = cargar_dataset()
    
    # Insights sobre el dataset completo
    resumen_insights(df)
    
    train, test = split_temporal(df)
    print(f"\nTamaño train={len(train)}, test={len(test)}")
    evaluar_distribuciones(train, test)
    test_con_pred, metricas = entrenar_y_evaluar(train, test)
    logger.info("Entrenamiento completado exitosamente")


if __name__ == "__main__":
    main()
