"""
aggregation_spark.py
Ejemplo de agregación escalable: viajes por hora.
Usa PySpark si está instalado; si no, cae a pandas.
"""
from pathlib import Path
import pandas as pd
from .config import DATA_RAW, DATA_PROCESSED


def agg_pandas(path_csv: Path) -> Path:
    df = pd.read_csv(path_csv, usecols=["pickup_datetime"], parse_dates=["pickup_datetime"])
    serie = df.groupby(df["pickup_datetime"].dt.hour).size().reset_index(name="count")
    out = DATA_PROCESSED / "agg_viajes_por_hora.csv"
    serie.to_csv(out, index=False)
    print(f"-> Guardado (pandas): {out}")
    return out


def agg_spark(path_csv: Path) -> Path:
    try:
        from pyspark.sql import SparkSession
        from pyspark.sql.functions import hour, count as f_count
    except Exception:
        print("PySpark no disponible; usando pandas.")
        return agg_pandas(path_csv)

    spark = SparkSession.builder.appName("nyc-agg").getOrCreate()
    df = spark.read.csv(str(path_csv), header=True, inferSchema=True)
    agg = df.groupBy(hour(df.pickup_datetime).alias("hora")).agg(f_count("*").alias("count")).orderBy("hora")
    out = DATA_PROCESSED / "agg_viajes_por_hora.parquet"
    agg.write.mode("overwrite").parquet(str(out))
    spark.stop()
    print(f"-> Guardado (spark): {out}")
    return out


def main():
    if not DATA_RAW.exists():
        raise FileNotFoundError(f"No existe: {DATA_RAW}")
    agg_spark(DATA_RAW)


if __name__ == "__main__":
    main()