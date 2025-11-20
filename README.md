# nyc_bigdata_operation

Pipeline de análisis y predicción de tendencias en datos de transporte (NYC Taxi).

## Descripción de los datos

Se usa el dataset "NYC Taxi Trip Duration" (Kaggle). Columnas principales:

- id (string): identificador único del viaje
- vendor_id (int): ID del proveedor
- pickup_datetime (datetime): fecha/hora de recogida
- dropoff_datetime (datetime): fecha/hora de llegada
- passenger_count (int): número de pasajeros
- pickup_longitude/latitude, dropoff_longitude/latitude (float): coordenadas
- trip_duration (int): duración en segundos

## Estructura del proyecto

```
data/
	raw/train.csv
	processed/
docs/
notebooks/
scripts/
  app.py                 # carga + enriquecimiento opcional (clima) + procesado rápido
  train_model.py         # entrenamiento ML + pruebas no paramétricas + insights
  visualize.py           # figuras (heatmap y demanda por hora)
  run_all.py             # orquestador: ejecuta pipeline completo con tiempos
  anonymize.py           # anonimización con k-anonymity espacial
  data_cleaning.py       # módulo reutilizable de limpieza
  enrich_weather.py      # enriquecimiento batch con Open-Meteo
  preprocess.py          # preprocesamiento por chunks y Spark opcional
  aggregation_spark.py   # agregación por hora con Spark/pandas
  config.py              # rutas y configuración centralizada
requirements.txt
```

## Configuración rápida

1) Crear entorno e instalar dependencias (Windows PowerShell):

```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2) Variables de entorno (opcional).

- Ya no necesitas API key para clima (se usa Open-Meteo por defecto, gratuita y rápida).
- Si quieres probar OpenWeather, puedes crear `.env` con `OPENWEATHER_API_KEY` y adaptar el código.

## Cómo ejecutar

1) Preprocesar y enriquecer muestra (usa Open-Meteo por lotes y caché interno; crea `data/processed/train_processed_sample.csv.gz` y `datos_enriquecidos.json`):

```
python -m scripts.app
```

2) Entrenar modelos y evaluar con pruebas no paramétricas (MAE/RMSE/R2):

```
python -m scripts.train_model
```

3) Generar visualizaciones (guardadas en `docs/`):

```
python -m scripts.visualize
```

4) Agregación escalable por hora (intenta Spark; si no, pandas):

```
python -m scripts.aggregation_spark
```

## Ética y privacidad

Consulta `docs/ethics.md` para el análisis de privacidad (anonimización GPS, k-anonymity), sesgos (cobertura urbana), y mitigaciones.

## Scripts adicionales

### Pipeline completo automatizado

Ejecuta todo el flujo (preprocesamiento → ML → visualizaciones) con tiempos medidos:

```powershell
python -m scripts.run_all
```

### Anonimización de datos

Aplica k-anonymity espacial y redondeo de coordenadas para proteger privacidad:

```powershell
python -m scripts.anonymize
```

Genera `data/processed/train_anonymized.csv.gz` con:
- Coordenadas redondeadas a 3 decimales (~111m)
- Eliminación de celdas con < 5 registros
- IDs directos removidos

### Subida a Google Cloud Storage

Exporta todos los artefactos finales a un bucket GCS:

```powershell
# Configurar credenciales y bucket (ver docs/gcs_setup.md)
$env:GOOGLE_APPLICATION_CREDENTIALS = "C:\ruta\a\credenciales.json"
$env:GCS_BUCKET_NAME = "tu-bucket-name"

# Subir artefactos
python -m scripts.upload_gcs
```

Consulta la guía completa en [`docs/gcs_setup.md`](docs/gcs_setup.md).

### Módulos reutilizables

- `scripts/data_cleaning.py`: funciones centralizadas de limpieza y featurización
- `scripts/enrich_weather.py`: enriquecimiento batch con Open-Meteo y caché
- `scripts/upload_gcs.py`: exportación automática a Google Cloud Storage

## Troubleshooting

### Error: "No existe data/raw/train.csv"
**Solución**: Descarga el dataset de Kaggle y colócalo en `data/raw/train.csv`.

### Error: imports no resueltos (sklearn, scipy, etc.)
**Solución**: Activa el entorno virtual y reinstala dependencias:
```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Error: "cannot import name 'data_cleaning'"
**Solución**: Asegúrate de ejecutar scripts como módulos: `python -m scripts.app` (no `python scripts/app.py`).

### PySpark no funciona
**Solución**: Los scripts caen automáticamente a pandas. Si quieres Spark, instala Java 8+ y verifica:
```powershell
spark-submit --version
```

### Visualizaciones no se generan
**Solución**: Verifica que matplotlib no esté en modo headless. Si usas WSL/servidor remoto, configura backend:
```python
import matplotlib
matplotlib.use('Agg')
```

### Enriquecimiento de clima muy lento
**Solución**: Reduce `N_DATOS_A_ENRIQUECER` o usa el caché existente (`datos_enriquecidos.json` se reutiliza automáticamente).

## Extensiones futuras

### Big Data avanzado
- Pipeline Spark completo con limpieza y feature engineering en PySpark
- Integración con Databricks para procesamiento distribuido
- Particionado de datos por fecha en formato Parquet

### Cloud e integración
- Script de subida automática a AWS S3 (`scripts/upload_s3.py`)
- Guía detallada para despliegue en Google Cloud Dataproc
- CI/CD con GitHub Actions para reproducibilidad

### Modelos y análisis
- Hiperparámetros optimizados con GridSearchCV/RandomizedSearch
- Modelos de series temporales (ARIMA, Prophet) para predicción de demanda
- Detección de anomalías en duraciones de viaje

### Visualización y despliegue
- Dashboard interactivo con Streamlit o Dash
- API REST con FastAPI para predicciones en tiempo real
- Notebook de storytelling para presentación ejecutiva

### Ética y fairness
- Implementación de métricas de equidad por zona geográfica
- Auditoría automatizada de sesgo en predicciones
- Generación de reportes de impacto ético

## Notas

- El enriquecimiento con clima utiliza caché (`data/processed/datos_enriquecidos.json`) para evitar llamadas repetidas a la API.
- Si PySpark no está instalado, el flujo sigue funcionando con pandas por chunks.
- Resultados y modelos se guardan en `data/processed/` y `models/` respectivamente.
- Todos los scripts principales incluyen logging para facilitar debugging.
