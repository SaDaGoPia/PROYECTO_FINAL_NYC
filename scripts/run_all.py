"""
run_all.py
Orquestador que ejecuta el pipeline completo: preprocesamiento → entrenamiento → visualización.
Captura tiempos y maneja errores de forma robusta.
"""
import time
import logging
from pathlib import Path
import sys
import os

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def medir_tiempo(func, nombre_fase):
    """Wrapper para medir tiempo de ejecución."""
    logger.info(f"Iniciando: {nombre_fase}")
    inicio = time.time()
    try:
        func()
        duracion = time.time() - inicio
        logger.info(f"✓ {nombre_fase} completada en {duracion:.1f}s")
        return True, duracion
    except Exception as e:
        duracion = time.time() - inicio
        logger.error(f"✗ {nombre_fase} falló después de {duracion:.1f}s: {e}")
        return False, duracion


def ejecutar_app():
    """Ejecuta preprocesamiento y enriquecimiento."""
    from scripts import app
    app.main()


def ejecutar_train():
    """Ejecuta entrenamiento de modelos."""
    from scripts import train_model
    train_model.main()


def ejecutar_visualize():
    """Ejecuta generación de visualizaciones."""
    from scripts import visualize
    visualize.main()


def main():
    print("=" * 60)
    print("PIPELINE COMPLETO DE ANÁLISIS NYC TAXI".center(60))
    print("=" * 60)
    
    fases = [
        (ejecutar_app, "Preprocesamiento y enriquecimiento"),
        (ejecutar_train, "Entrenamiento de modelos ML"),
        (ejecutar_visualize, "Generación de visualizaciones"),
    ]
    
    resultados = []
    tiempo_total_inicio = time.time()
    
    for func, nombre in fases:
        exito, duracion = medir_tiempo(func, nombre)
        resultados.append((nombre, exito, duracion))
        if not exito:
            logger.warning(f"Deteniendo pipeline debido a error en: {nombre}")
            break
        print()  # salto de línea entre fases
    
    tiempo_total = time.time() - tiempo_total_inicio
    
    # Resumen final
    print("\n" + "=" * 60)
    print("RESUMEN DE EJECUCIÓN".center(60))
    print("=" * 60)
    for nombre, exito, duracion in resultados:
        estado = "✓ EXITOSA" if exito else "✗ FALLIDA"
        print(f"{nombre:40s} {estado:12s} {duracion:6.1f}s")
    print("-" * 60)
    print(f"{'Tiempo total':40s} {tiempo_total:18.1f}s")
    print("=" * 60)
    
    # Subida automática a GCS
    subir_gcs = False
    try:
        logger.info("Subiendo artefactos finales a Google Cloud Storage...")
        from scripts import upload_gcs
        upload_gcs.main()
        subir_gcs = True
    except Exception as e:
        logger.error(f"Error al subir a GCS: {e}")
        logger.info("Continuando sin subida a GCS.")

    # Código de salida
    if all(exito for _, exito, _ in resultados):
        logger.info("Pipeline completado exitosamente")
        if subir_gcs:
            logger.info("Artefactos subidos a GCS correctamente.")
        return 0
    else:
        logger.error("Pipeline completado con errores")
        return 1


if __name__ == "__main__":
    sys.exit(main())
