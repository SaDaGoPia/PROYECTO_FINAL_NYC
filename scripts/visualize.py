"""
visualize.py
Genera visualizaciones: heatmap de densidad de pickups y demanda por hora.
Guarda figuras en docs/.
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import logging

from .config import DATA_PROCESSED, DOCS_DIR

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


def fig_trips_por_hora(df: pd.DataFrame, out_path: Path):
    serie = df.groupby(df["pickup_datetime"].dt.hour).size()
    plt.figure(figsize=(8, 4))
    sns.barplot(x=serie.index, y=serie.values, color="#1f77b4")
    plt.title("Cantidad de viajes por hora del día")
    plt.xlabel("Hora")
    plt.ylabel("Viajes")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()


def fig_heatmap_densidad(df: pd.DataFrame, out_path: Path):
    plt.figure(figsize=(6, 6))
    hb = plt.hexbin(
        df["pickup_longitude"], df["pickup_latitude"], gridsize=60, cmap="inferno", mincnt=5
    )
    plt.colorbar(hb, label="Nº de pickups")
    plt.title("Densidad de pickups (NYC)")
    plt.xlabel("Longitud")
    plt.ylabel("Latitud")
    plt.tight_layout()
    plt.savefig(out_path, dpi=160)
    plt.close()


def main():
    logger.info("Iniciando generación de visualizaciones")
    print("--- Generando visualizaciones ---")
    df = cargar_dataset()
    out1 = DOCS_DIR / "fig_trips_por_hora.png"
    out2 = DOCS_DIR / "fig_heatmap_pickups.png"
    fig_trips_por_hora(df, out1)
    logger.info(f"Figura guardada: {out1}")
    fig_heatmap_densidad(df, out2)
    logger.info(f"Figura guardada: {out2}")
    print(f"-> Figuras guardadas en: {out1.name}, {out2.name}")


if __name__ == "__main__":
    main()