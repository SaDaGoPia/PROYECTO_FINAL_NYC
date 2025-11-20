# Guía completa de comandos para el proyecto NYC BigData

## Setup inicial (una sola vez)

```powershell
# Navegar a la carpeta del proyecto
cd "C:\Users\USUARIO\Documents\UNIVERSIDAD UNIMINUTO\5-SEM\BIG_DATA\PROYECTO_FINAL_NYC"

# Crear entorno virtual
python -m venv .venv

# Activar (si hay error de permisos, ejecutar primero):
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1

# Actualizar pip e instalar dependencias
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## Ejecución del pipeline completo

### Opción 1: Pipeline automatizado (RECOMENDADO)
Ejecuta preprocesamiento → ML → visualizaciones con tiempos medidos:

```powershell
python -m scripts.run_all
```

### Opción 2: Paso a paso manual

#### 1. Preprocesamiento y enriquecimiento
```powershell
python -m scripts.app
```
**Salidas**:
- `data/processed/datos_enriquecidos.json` (muestra con clima)
- `data/processed/train_processed_sample.csv.gz` (dataset procesado)

#### 2. Entrenamiento de modelos
```powershell
python -m scripts.train_model
```
**Salidas**:
- `models/baseline_lineal.joblib`
- `models/random_forest.joblib`
- Insights accionables en consola (top horas, duración por día, MAE por hora)

#### 3. Visualizaciones
```powershell
python -m scripts.visualize
```
**Salidas**:
- `docs/fig_trips_por_hora.png`
- `docs/fig_heatmap_pickups.png`

---

## Scripts adicionales

### Anonimización de datos
Aplica k-anonymity espacial para proteger privacidad:

```powershell
python -m scripts.anonymize
```
**Salida**: `data/processed/train_anonymized.csv.gz`

### Agregación escalable
Usa Spark si está disponible; si no, cae a pandas:

```powershell
python -m scripts.aggregation_spark
```

### Preprocesamiento por chunks
Para datasets muy grandes:

```powershell
python -m scripts.preprocess
```

---

## Personalización

### Cambiar tamaño de muestra para enriquecimiento
```powershell
$env:N_DATOS_A_ENRIQUECER = "500"
python -m scripts.app
```

### Limpiar caché de clima
```powershell
Remove-Item ".\data\processed\open_meteo_cache.json" -ErrorAction SilentlyContinue
Remove-Item ".\data\processed\datos_enriquecidos.json" -ErrorAction SilentlyContinue
```

### Eliminar modelos entrenados
```powershell
Remove-Item -Recurse -Force .\models\ -ErrorAction SilentlyContinue
```

---

## Verificación y debugging

### Ver logs de ejecución
Todos los scripts principales generan logs automáticamente en consola.

### Verificar instalación de dependencias
```powershell
pip list
```

### Verificar errores en archivos Python
```powershell
python -m py_compile scripts\app.py
python -m py_compile scripts\train_model.py
python -m py_compile scripts\visualize.py
```

### Test rápido de imports
```powershell
python -c "import pandas, numpy, sklearn, scipy, matplotlib; print('OK')"
```

---

## Desactivar entorno

Al terminar tu sesión:

```powershell
deactivate
```

---

## Comandos resumidos (copiar y pegar)

```powershell
# Setup inicial
cd "C:\Users\USUARIO\Documents\UNIVERSIDAD UNIMINUTO\5-SEM\BIG_DATA\PROYECTO_FINAL_NYC"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Pipeline completo
python -m scripts.run_all

# O paso a paso
python -m scripts.app
python -m scripts.train_model
python -m scripts.visualize

# Anonimización
python -m scripts.anonymize

# Al terminar
deactivate
```
