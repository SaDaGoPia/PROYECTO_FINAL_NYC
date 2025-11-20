"""
upload_gcs.py
Sube artefactos finales del pipeline a Google Cloud Storage.

Requisitos previos:
1. Instalar: pip install google-cloud-storage
2. Configurar credenciales: 
   - Descargar JSON de service account desde GCP
   - export GOOGLE_APPLICATION_CREDENTIALS="/path/to/key.json"
   O en Windows PowerShell:
   - $env:GOOGLE_APPLICATION_CREDENTIALS="C:\path\to\key.json"
"""
from pathlib import Path
import logging
from typing import List, Optional
import os

# CONFIGURACIÓN HARDCODEADA
BUCKET_NAME = "nyc-taxis-dataset-project"  # <-- Cambia aquí el nombre de tu bucket
CREDENTIALS_PATH = str(Path(__file__).parent.parent / "docs" / "gcs-credentials.json")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

try:
    from google.cloud import storage
    GCS_AVAILABLE = True
except ImportError:
    GCS_AVAILABLE = False
    logger.warning("google-cloud-storage no instalado. Instala con: pip install google-cloud-storage")

from .config import ROOT, DATA_PROCESSED, MODELS_DIR, DOCS_DIR


class GCSUploader:
    """Gestor de subida a Google Cloud Storage."""
    
    def __init__(self, bucket_name: str, project_id: Optional[str] = None):
        """
        Args:
            bucket_name: Nombre del bucket GCS (ej: 'mi-proyecto-nyc-taxi')
            project_id: ID del proyecto GCP (opcional si está en credenciales)
        """
        if not GCS_AVAILABLE:
            raise ImportError("Instala google-cloud-storage: pip install google-cloud-storage")
        
        self.bucket_name = bucket_name
        self.project_id = project_id
        self.client = None
        self.bucket = None
        
    def conectar(self):
        """Establece conexión con GCS."""
        try:
            if self.project_id:
                self.client = storage.Client(project=self.project_id)
            else:
                self.client = storage.Client()
            
            self.bucket = self.client.bucket(self.bucket_name)
            logger.info(f"✓ Conectado a bucket: gs://{self.bucket_name}")
            return True
        except Exception as e:
            logger.error(f"✗ Error al conectar con GCS: {e}")
            logger.info("Verifica que GOOGLE_APPLICATION_CREDENTIALS esté configurado correctamente")
            return False
    
    def subir_archivo(self, local_path: Path, gcs_path: str) -> bool:
        """
        Sube un archivo a GCS, sobrescribiendo si ya existe.
        
        Args:
            local_path: Ruta local del archivo
            gcs_path: Ruta destino en GCS (sin gs://)
        """
        if not local_path.exists():
            logger.warning(f"Archivo no existe: {local_path}")
            return False
        try:
            blob = self.bucket.blob(gcs_path)
            # upload_from_filename siempre sobreescribe si el archivo ya existe en GCS
            blob.upload_from_filename(str(local_path))
            logger.info(f"✓ Subido (overwrite): {local_path.name} → gs://{self.bucket_name}/{gcs_path}")
            return True
        except Exception as e:
            logger.error(f"✗ Error subiendo {local_path.name}: {e}")
            return False
    
    def subir_directorio(self, local_dir: Path, gcs_prefix: str, extensiones: Optional[List[str]] = None) -> int:
        """
        Sube todos los archivos de un directorio.
        
        Args:
            local_dir: Directorio local
            gcs_prefix: Prefijo en GCS (carpeta virtual)
            extensiones: Lista de extensiones a subir (ej: ['.csv', '.png']). Si None, sube todo.
        
        Returns:
            Número de archivos subidos exitosamente
        """
        if not local_dir.exists():
            logger.warning(f"Directorio no existe: {local_dir}")
            return 0
        
        archivos = []
        if extensiones:
            for ext in extensiones:
                archivos.extend(local_dir.glob(f"*{ext}"))
        else:
            archivos = [f for f in local_dir.iterdir() if f.is_file()]
        
        exitosos = 0
        for archivo in archivos:
            gcs_path = f"{gcs_prefix}/{archivo.name}"
            if self.subir_archivo(archivo, gcs_path):
                exitosos += 1
        
        return exitosos


def subir_artefactos_completos(bucket_name: str, project_id: Optional[str] = None):
    """
    Sube todos los artefactos finales del pipeline a GCS.
    
    Estructura en GCS:
    ├── data/
    │   ├── train_processed_sample.csv.gz
    │   ├── datos_enriquecidos.json
    │   └── train_anonymized.csv.gz (si existe)
    ├── models/
    │   ├── baseline_lineal.joblib
    │   └── random_forest.joblib
    ├── visualizations/
    │   ├── fig_trips_por_hora.png
    │   └── fig_heatmap_pickups.png
    └── reports/
        ├── README.md
        └── ethics.md
    """
    logger.info("=" * 60)
    logger.info("SUBIDA DE ARTEFACTOS A GOOGLE CLOUD STORAGE".center(60))
    logger.info("=" * 60)
    
    uploader = GCSUploader(bucket_name, project_id)
    if not uploader.conectar():
        logger.error("No se pudo conectar a GCS. Abortando.")
        return False
    
    total_subidos = 0
    
    # 1. Datos procesados
    logger.info("\n[1/4] Subiendo datos procesados...")
    archivos_data = [
        (DATA_PROCESSED / "train_processed_sample.csv.gz", "data/train_processed_sample.csv.gz"),
        (DATA_PROCESSED / "datos_enriquecidos.json", "data/datos_enriquecidos.json"),
        (DATA_PROCESSED / "train_anonymized.csv.gz", "data/train_anonymized.csv.gz"),
    ]
    for local, gcs in archivos_data:
        if uploader.subir_archivo(local, gcs):
            total_subidos += 1
    
    # 2. Modelos entrenados
    logger.info("\n[2/4] Subiendo modelos entrenados...")
    if MODELS_DIR.exists():
        total_subidos += uploader.subir_directorio(MODELS_DIR, "models", extensiones=[".joblib"])
    
    # 3. Visualizaciones
    logger.info("\n[3/4] Subiendo visualizaciones...")
    if DOCS_DIR.exists():
        total_subidos += uploader.subir_directorio(DOCS_DIR, "visualizations", extensiones=[".png", ".jpg", ".svg"])
    
    # 4. Documentación
    logger.info("\n[4/4] Subiendo documentación...")
    archivos_docs = [
        (ROOT / "README.md", "reports/README.md"),
        (DOCS_DIR / "ethics.md", "reports/ethics.md"),
        (ROOT / "COMANDOS.md", "reports/COMANDOS.md"),
        (ROOT / "RESUMEN_MEJORAS.md", "reports/RESUMEN_MEJORAS.md"),
    ]
    for local, gcs in archivos_docs:
        if uploader.subir_archivo(local, gcs):
            total_subidos += 1
    
    # Resumen final
    logger.info("\n" + "=" * 60)
    logger.info(f"✓ Subida completada: {total_subidos} archivos a gs://{bucket_name}")
    logger.info("=" * 60)
    
    # URLs de acceso
    logger.info("\nAcceso a los archivos:")
    logger.info(f"  Console: https://console.cloud.google.com/storage/browser/{bucket_name}")
    logger.info(f"  gsutil:  gsutil ls -r gs://{bucket_name}")
    
    return True


def main():
    """
    Ejecuta la subida con parámetros desde variables de entorno o valores por defecto.
    
    Variables de entorno opcionales:
    - GCS_BUCKET_NAME: nombre del bucket
    - GCP_PROJECT_ID: ID del proyecto (opcional)
    """
    # Forzar uso de credenciales hardcodeadas
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = CREDENTIALS_PATH
    bucket = BUCKET_NAME
    project = None  # Si quieres hardcodear un project_id, ponlo aquí

    logger.info(f"\nUsando bucket: {bucket}")
    logger.info(f"Credenciales: {CREDENTIALS_PATH}")

    exito = subir_artefactos_completos(bucket, project)
    return 0 if exito else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
