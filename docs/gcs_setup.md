# Guía de configuración de Google Cloud Storage

## 1. Preparación en Google Cloud Console

### Crear bucket (si no existe)
1. Ve a: https://console.cloud.google.com/storage
2. Clic en "CREATE BUCKET"
3. Configuración recomendada:
   - **Name**: `nyc-taxi-bigdata-[tu-nombre]` (debe ser único globalmente)
   - **Location type**: Region
   - **Location**: us-central1 (o la más cercana)
   - **Storage class**: Standard
   - **Access control**: Uniform (recomendado)
4. Clic en "CREATE"

### Crear Service Account y credenciales
1. Ve a: https://console.cloud.google.com/iam-admin/serviceaccounts
2. Clic en "CREATE SERVICE ACCOUNT"
3. Configura:
   - **Name**: `nyc-taxi-uploader`
   - **Description**: "Upload pipeline artifacts to GCS"
4. Clic en "CREATE AND CONTINUE"
5. Asigna rol: **Storage Object Admin**
6. Clic en "DONE"
7. En la lista, clic en el service account creado
8. Pestaña "KEYS" → "ADD KEY" → "Create new key"
9. Selecciona **JSON** → "CREATE"
10. **Guarda el archivo JSON descargado** (ej: `gcs-credentials.json`)

---

## 2. Configuración local

### Instalar dependencias
```powershell
pip install google-cloud-storage
```

### Configurar credenciales (PowerShell)
```powershell
# Ruta a tu archivo de credenciales JSON
$env:GOOGLE_APPLICATION_CREDENTIALS = "C:\ruta\a\gcs-credentials.json"

# Nombre de tu bucket
$env:GCS_BUCKET_NAME = "nyc-taxi-bigdata-tunombre"

# (Opcional) Project ID
$env:GCP_PROJECT_ID = "tu-proyecto-id"
```

**Nota**: Estas variables duran solo la sesión actual. Para hacerlas permanentes:
```powershell
[System.Environment]::SetEnvironmentVariable('GOOGLE_APPLICATION_CREDENTIALS', 'C:\ruta\a\gcs-credentials.json', 'User')
[System.Environment]::SetEnvironmentVariable('GCS_BUCKET_NAME', 'nyc-taxi-bigdata-tunombre', 'User')
```

---

## 3. Subir artefactos

### Subida automática
```powershell
python -m scripts.upload_gcs
```

Esto sube:
- **data/**: datasets procesados (CSV, JSON)
- **models/**: modelos entrenados (.joblib)
- **visualizations/**: gráficos (.png)
- **reports/**: documentación (README, ethics)

### Verificar en GCS
```powershell
# Listar archivos (requiere gcloud CLI)
gsutil ls -r gs://tu-bucket-name

# O ve al navegador:
# https://console.cloud.google.com/storage/browser/tu-bucket-name
```

---

## 4. Estructura en GCS

Después de la subida:
```
gs://tu-bucket-name/
├── data/
│   ├── train_processed_sample.csv.gz
│   ├── datos_enriquecidos.json
│   └── train_anonymized.csv.gz
├── models/
│   ├── baseline_lineal.joblib
│   └── random_forest.joblib
├── visualizations/
│   ├── fig_trips_por_hora.png
│   └── fig_heatmap_pickups.png
└── reports/
    ├── README.md
    ├── ethics.md
    ├── COMANDOS.md
    └── RESUMEN_MEJORAS.md
```

---

## 5. Troubleshooting

### Error: "DefaultCredentialsError"
**Problema**: Credenciales no configuradas.

**Solución**:
```powershell
# Verifica que la variable esté definida
echo $env:GOOGLE_APPLICATION_CREDENTIALS

# Verifica que el archivo exista
Test-Path $env:GOOGLE_APPLICATION_CREDENTIALS
```

### Error: "403 Forbidden"
**Problema**: Service account sin permisos.

**Solución**:
1. Ve a IAM: https://console.cloud.google.com/iam-admin/iam
2. Busca tu service account
3. Asegúrate de que tenga rol **Storage Object Admin**

### Error: "Bucket does not exist"
**Problema**: Nombre de bucket incorrecto o no existe.

**Solución**:
```powershell
# Lista tus buckets
gsutil ls

# O verifica en consola:
# https://console.cloud.google.com/storage/browser
```

### Error: "google-cloud-storage not found"
**Problema**: Paquete no instalado.

**Solución**:
```powershell
pip install google-cloud-storage
```

---

## 6. Integración con el pipeline

### Opción A: Subida manual después del pipeline
```powershell
python -m scripts.run_all
python -m scripts.upload_gcs
```

### Opción B: Modificar run_all.py para subir automáticamente
Añadir al final de `scripts/run_all.py`:
```python
# Subida opcional a GCS
if os.getenv("GCS_BUCKET_NAME"):
    logger.info("Subiendo artefactos a GCS...")
    from scripts import upload_gcs
    upload_gcs.main()
```

---

## 7. Descargar desde GCS (para replicación)

```powershell
# Descargar todo el bucket
gsutil -m cp -r gs://tu-bucket-name/* ./data_desde_gcs/

# O descargar carpetas específicas
gsutil -m cp -r gs://tu-bucket-name/models/* ./models/
gsutil -m cp -r gs://tu-bucket-name/visualizations/* ./docs/
```

---

## 8. Limpieza de recursos

### Eliminar contenido del bucket
```powershell
gsutil -m rm -r gs://tu-bucket-name/**
```

### Eliminar bucket
```powershell
gsutil rb gs://tu-bucket-name
```

### Revocar credenciales
1. Ve a: https://console.cloud.google.com/iam-admin/serviceaccounts
2. Selecciona el service account
3. "DELETE" → Confirmar

---

## 9. Costos estimados

**Storage Standard (us-central1)**:
- Primeros 5 TB/mes: ~$0.020/GB
- Nuestro proyecto (~500 MB): **< $0.01/mes**

**Operaciones**:
- Subida (Class A): $0.05 por 10,000 ops → prácticamente **gratis**

**Nota**: Con Free Tier de GCP (primeros 90 días):
- $300 USD de créditos
- 5 GB-mes de storage gratis

---

## 10. Enlaces útiles

- **GCS Console**: https://console.cloud.google.com/storage
- **IAM Console**: https://console.cloud.google.com/iam-admin
- **Documentación GCS**: https://cloud.google.com/storage/docs
- **gsutil CLI**: https://cloud.google.com/storage/docs/gsutil
