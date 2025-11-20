"""
enrich_weather.py
Enriquecimiento de clima usando Open-Meteo (gratuita, sin API key) optimizada por lotes.

Estrategia:
- Agrupar por celda espacial (lat/lon redondeadas) y fecha.
- Consultar el endpoint de histórico por grupo (1 llamada por grupo).
- Mapear weathercode horario a cada fila por la hora redondeada.

Documentación Open-Meteo Archive API:
https://open-meteo.com/en/docs/historical-weather-api
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple, Iterable
import json
from pathlib import Path

import pandas as pd
import requests


# Carpeta para un caché pequeño de respuestas por grupo (opcional)
def _cache_path(root: Path) -> Path:
    return root / "data" / "processed" / "open_meteo_cache.json"


OPEN_METEO_ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"


WEATHER_CODE_MAP = {
    0: "cielo despejado",
    1: "principalmente despejado",
    2: "parcialmente nublado",
    3: "nublado",
    45: "niebla",
    48: "niebla con escarcha",
    51: "llovizna ligera",
    53: "llovizna moderada",
    55: "llovizna densa",
    56: "llovizna helada ligera",
    57: "llovizna helada densa",
    61: "lluvia ligera",
    63: "lluvia moderada",
    65: "lluvia intensa",
    66: "lluvia helada ligera",
    67: "lluvia helada intensa",
    71: "nieve ligera",
    73: "nieve moderada",
    75: "nieve intensa",
    77: "granos de nieve",
    80: "chubascos ligeros",
    81: "chubascos moderados",
    82: "chubascos violentos",
    85: "chubascos de nieve ligeros",
    86: "chubascos de nieve intensos",
    95: "tormenta",
    96: "tormenta con granizo ligero",
    99: "tormenta con granizo intenso",
}


@dataclass(frozen=True)
class GroupKey:
    lat_g: float
    lon_g: float
    date: str  # YYYY-MM-DD


def _round_cell(lat: float, lon: float, ndigits: int = 2) -> Tuple[float, float]:
    return (round(float(lat), ndigits), round(float(lon), ndigits))


def _load_cache(cache_file: Path) -> Dict[str, dict]:
    if cache_file.exists():
        try:
            return json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_cache(cache_file: Path, data: Dict[str, dict]) -> None:
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(data), encoding="utf-8")


def _fetch_open_meteo(lat: float, lon: float, date: str) -> dict | None:
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": date,
        "end_date": date,
        "hourly": "weathercode,temperature_2m,precipitation",
        "timezone": "UTC",
    }
    try:
        r = requests.get(OPEN_METEO_ARCHIVE, params=params, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


def enrich_with_open_meteo(df: pd.DataFrame, project_root: Path) -> pd.Series:
    """Devuelve una Serie con descripciones de clima por fila (por hora).

    - Redondea lat/lon a celdas de 2 decimales.
    - Redondea pickup_datetime a la hora (UTC asumida).
    - Llama al API por (celda, fecha) y cachea respuestas.
    """
    df = df.copy()
    if "pickup_datetime" not in df.columns:
        raise ValueError("Falta columna pickup_datetime")
    df["pickup_datetime"] = pd.to_datetime(df["pickup_datetime"], errors="coerce")
    df = df.dropna(subset=["pickup_datetime"])  # asegurar

    # Normalizar hora a piso de la hora y fecha (como str YYYY-MM-DD)
    horas = df["pickup_datetime"].dt.floor("H").dt.tz_localize(None)
    fechas = horas.dt.date.astype(str)

    lat_g, lon_g = zip(*(_round_cell(lat, lon) for lat, lon in zip(df["pickup_latitude"], df["pickup_longitude"])) )
    df["lat_g"], df["lon_g"], df["fecha"] = lat_g, lon_g, fechas

    cache_file = _cache_path(project_root)
    cache = _load_cache(cache_file)

    # Preparar grupos únicos
    grupos = df[["lat_g", "lon_g", "fecha"]].drop_duplicates()
    # Consultar API por grupo (usa caché cuando exista)
    for lat_c, lon_c, date in grupos.itertuples(index=False):
        key = f"{lat_c},{lon_c},{date}"
        if key in cache:
            continue
        data = _fetch_open_meteo(lat_c, lon_c, date)
        if not data or "hourly" not in data:
            cache[key] = {}
            continue
        hours = pd.to_datetime(pd.Series(data["hourly"].get("time", [])))
        codes = data["hourly"].get("weathercode", [])
        mapping = {str(ts.to_pydatetime()): int(c) for ts, c in zip(hours, codes)}
        cache[key] = mapping
    # Guardar caché actualizada
    _save_cache(cache_file, cache)

    # Construir un lookup por fila
    clima_desc = []
    for ts, latc, lonc, date in zip(horas, df["lat_g"], df["lon_g"], df["fecha"]):
        key = f"{latc},{lonc},{date}"
        mapping = cache.get(key, {})
        code = mapping.get(str(ts.to_pydatetime()))
        if code is None:
            clima_desc.append("desconocido")
        else:
            clima_desc.append(WEATHER_CODE_MAP.get(int(code), f"codigo_{code}"))

    return pd.Series(clima_desc, index=df.index, name="clima_en_recogida")
