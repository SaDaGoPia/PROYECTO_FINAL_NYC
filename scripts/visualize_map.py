"""
visualize_map.py
Genera mapa de calor interactivo de pickups sobre Google Maps usando Folium.
"""
import pandas as pd
import folium
from folium.plugins import HeatMap
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

from .config import DATA_PROCESSED, DOCS_DIR


def generar_mapa_calor():
    """
    Genera un mapa interactivo de calor de pickups en NYC usando Folium.
    
    Returns:
        Path al archivo HTML generado
    """
    logger.info("Iniciando generación de mapa de calor interactivo")
    
    # Cargar datos procesados
    archivo_datos = DATA_PROCESSED / "train_processed_sample.csv.gz"
    if not archivo_datos.exists():
        logger.error(f"Archivo no encontrado: {archivo_datos}")
        return None
    
    logger.info(f"Cargando datos desde: {archivo_datos}")
    df = pd.read_csv(archivo_datos, compression='gzip')
    
    # Tomar una muestra para el mapa (folium puede ser lento con muchos puntos)
    # Usar ~10,000 puntos para balance entre detalle y rendimiento
    sample_size = min(10000, len(df))
    df_sample = df.sample(n=sample_size, random_state=42)
    
    logger.info(f"Usando muestra de {sample_size} puntos para el mapa de calor")
    
    # Verificar que existan las columnas necesarias
    if 'pickup_latitude' not in df_sample.columns or 'pickup_longitude' not in df_sample.columns:
        logger.error("Columnas de coordenadas no encontradas en el dataset")
        return None
    
    # Preparar datos para heatmap (lat, lon)
    heat_data = df_sample[['pickup_latitude', 'pickup_longitude']].values.tolist()
    
    # Crear mapa base centrado en NYC
    nyc_center = [40.7589, -73.9851]  # Times Square
    mapa = folium.Map(
        location=nyc_center,
        zoom_start=11,
        tiles='OpenStreetMap'
    )
    
    # Añadir capa de calor
    HeatMap(
        heat_data,
        min_opacity=0.3,
        max_zoom=13,
        radius=10,
        blur=15,
        gradient={
            0.0: 'blue',
            0.3: 'cyan',
            0.5: 'lime',
            0.7: 'yellow',
            1.0: 'red'
        }
    ).add_to(mapa)
    
    # Añadir título con HTML personalizado
    titulo = """
    <div style="position: fixed; 
                top: 10px; left: 50px; width: 400px; height: 60px; 
                background-color: white; border:2px solid grey; z-index:9999; 
                font-size:16px; padding: 10px; opacity: 0.9;">
        <b>NYC Taxi Pickups - Mapa de Calor</b><br>
        Muestra: {:,} viajes
    </div>
    """.format(sample_size)
    mapa.get_root().html.add_child(folium.Element(titulo))
    
    # Guardar mapa
    output_path = DOCS_DIR / "mapa_calor_pickups.html"
    mapa.save(str(output_path))
    
    logger.info(f"✓ Mapa interactivo guardado en: {output_path}")
    logger.info("  Abre el archivo HTML en tu navegador para visualizarlo")
    
    return output_path


def main():
    """Ejecuta la generación del mapa de calor."""
    print("=" * 60)
    print("GENERACIÓN DE MAPA DE CALOR INTERACTIVO".center(60))
    print("=" * 60)
    
    try:
        output = generar_mapa_calor()
        if output:
            print(f"\n✓ Mapa generado exitosamente:")
            print(f"  {output}")
            print(f"\n  Abre el archivo en tu navegador para verlo interactivo.")
        else:
            print("\n✗ Error al generar el mapa")
            return 1
    except ImportError as e:
        logger.error(f"Dependencia faltante: {e}")
        print("\n✗ Instala folium: pip install folium")
        return 1
    except Exception as e:
        logger.error(f"Error inesperado: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
