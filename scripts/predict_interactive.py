"""
predict_interactive.py
Script interactivo para predecir duración de viajes usando modelos ML entrenados.
Permite ingresar escenarios personalizados y obtener predicciones.
"""
import joblib
import pandas as pd
import numpy as np
import logging
from pathlib import Path
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

from .config import MODELS_DIR


def calcular_distancia_haversine(lat1, lon1, lat2, lon2):
    """Calcula distancia entre dos puntos en km usando fórmula Haversine."""
    R = 6371  # Radio de la Tierra en km
    
    lat1_rad = np.radians(lat1)
    lat2_rad = np.radians(lat2)
    delta_lat = np.radians(lat2 - lat1)
    delta_lon = np.radians(lon2 - lon1)
    
    a = np.sin(delta_lat/2)**2 + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(delta_lon/2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
    
    return R * c


def cargar_modelos():
    """Carga los modelos entrenados desde disco."""
    modelos = {}
    
    baseline_path = MODELS_DIR / "baseline_lineal.joblib"
    rf_path = MODELS_DIR / "random_forest.joblib"
    
    if baseline_path.exists():
        modelos['baseline_lineal'] = joblib.load(baseline_path)
        logger.info("✓ Modelo baseline_lineal cargado")
    else:
        logger.warning(f"Modelo no encontrado: {baseline_path}")
    
    if rf_path.exists():
        modelos['random_forest'] = joblib.load(rf_path)
        logger.info("✓ Modelo random_forest cargado")
    else:
        logger.warning(f"Modelo no encontrado: {rf_path}")
    
    return modelos


def obtener_input_usuario():
    """Solicita datos del usuario para hacer predicción."""
    print("\n" + "="*60)
    print("INGRESA LOS DATOS DEL VIAJE".center(60))
    print("="*60)
    
    # Coordenadas de pickup
    print("\n📍 COORDENADAS DE RECOGIDA (Pickup)")
    print("Ejemplos: Times Square (40.7589, -73.9851), JFK Airport (40.6413, -73.7781)")
    
    while True:
        try:
            pickup_lat = float(input("  Latitud pickup (ej: 40.7589): "))
            if not (40.5 <= pickup_lat <= 41.0):
                print("  ⚠️  Latitud fuera del rango de NYC (40.5 - 41.0)")
                continue
            break
        except ValueError:
            print("  ❌ Ingresa un número válido")
    
    while True:
        try:
            pickup_lon = float(input("  Longitud pickup (ej: -73.9851): "))
            if not (-74.3 <= pickup_lon <= -73.7):
                print("  ⚠️  Longitud fuera del rango de NYC (-74.3 - -73.7)")
                continue
            break
        except ValueError:
            print("  ❌ Ingresa un número válido")
    
    # Coordenadas de dropoff
    print("\n📍 COORDENADAS DE DESTINO (Dropoff)")
    
    while True:
        try:
            dropoff_lat = float(input("  Latitud dropoff (ej: 40.6413): "))
            if not (40.5 <= dropoff_lat <= 41.0):
                print("  ⚠️  Latitud fuera del rango de NYC (40.5 - 41.0)")
                continue
            break
        except ValueError:
            print("  ❌ Ingresa un número válido")
    
    while True:
        try:
            dropoff_lon = float(input("  Longitud dropoff (ej: -73.7781): "))
            if not (-74.3 <= dropoff_lon <= -73.7):
                print("  ⚠️  Longitud fuera del rango de NYC (-74.3 - -73.7)")
                continue
            break
        except ValueError:
            print("  ❌ Ingresa un número válido")
    
    # Hora del día
    print("\n🕐 HORA DEL DÍA (0-23)")
    while True:
        try:
            hora = int(input("  Hora de recogida (ej: 18 para 6 PM): "))
            if not (0 <= hora <= 23):
                print("  ⚠️  Hora debe estar entre 0 y 23")
                continue
            break
        except ValueError:
            print("  ❌ Ingresa un número entero válido")
    
    # Día de la semana
    print("\n📅 DÍA DE LA SEMANA")
    print("  0=Lunes, 1=Martes, 2=Miércoles, 3=Jueves, 4=Viernes, 5=Sábado, 6=Domingo")
    while True:
        try:
            dia = int(input("  Día de la semana (0-6): "))
            if not (0 <= dia <= 6):
                print("  ⚠️  Día debe estar entre 0 y 6")
                continue
            break
        except ValueError:
            print("  ❌ Ingresa un número entero válido")
    
    # Calcular distancia
    distancia = calcular_distancia_haversine(pickup_lat, pickup_lon, dropoff_lat, dropoff_lon)
    
    return {
        'pickup_latitude': pickup_lat,
        'pickup_longitude': pickup_lon,
        'dropoff_latitude': dropoff_lat,
        'dropoff_longitude': dropoff_lon,
        'hora_recogida': hora,
        'dia_semana': dia,
        'distancia_km': distancia
    }


def predecir_duracion(modelos, datos):
    """Realiza predicciones con los modelos cargados."""
    # Crear DataFrame con TODAS las features necesarias (igual que en train_model.py)
    df_input = pd.DataFrame([{
        'distancia_km': datos['distancia_km'],
        'passenger_count': 1,  # Valor por defecto
        'hora_recogida': datos['hora_recogida'],
        'dia_semana': datos['dia_semana'],
        'mes': 6,  # Valor por defecto (junio)
        'vendor_id': 2,  # Valor por defecto
        'store_and_fwd_flag': 'N'  # Valor por defecto
    }])
    
    # Orden de columnas debe coincidir con train_model.py
    features_num = ["distancia_km", "passenger_count", "hora_recogida", "dia_semana", "mes"]
    features_cat = ["vendor_id", "store_and_fwd_flag"]
    X = df_input[features_num + features_cat]
    
    print("\n" + "="*60)
    print("DATOS DEL ESCENARIO".center(60))
    print("="*60)
    print(f"📍 Origen: ({datos['pickup_latitude']:.4f}, {datos['pickup_longitude']:.4f})")
    print(f"📍 Destino: ({datos['dropoff_latitude']:.4f}, {datos['dropoff_longitude']:.4f})")
    print(f"📏 Distancia: {datos['distancia_km']:.2f} km")
    print(f"🕐 Hora: {datos['hora_recogida']}:00")
    dias = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
    print(f"📅 Día: {dias[datos['dia_semana']]}")
    
    print("\n" + "="*60)
    print("PREDICCIONES DE DURACIÓN".center(60))
    print("="*60)
    
    resultados = {}
    
    for nombre, modelo in modelos.items():
        try:
            # Hacer predicción
            pred_segundos = modelo.predict(X)[0]
            pred_minutos = pred_segundos / 60
            
            resultados[nombre] = {
                'segundos': pred_segundos,
                'minutos': pred_minutos
            }
            
            # Mostrar resultado
            nombre_display = "Regresión Lineal (Baseline)" if nombre == "baseline_lineal" else "Random Forest"
            print(f"\n🤖 {nombre_display}")
            print(f"   ⏱️  {pred_segundos:.0f} segundos ({pred_minutos:.1f} minutos)")
            
            # Estimación de rango con intervalo de confianza aproximado (±20%)
            min_tiempo = pred_minutos * 0.8
            max_tiempo = pred_minutos * 1.2
            print(f"   📊 Rango estimado: {min_tiempo:.1f} - {max_tiempo:.1f} minutos")
            
        except Exception as e:
            logger.error(f"Error al predecir con {nombre}: {e}")
    
    return resultados


def mostrar_comparacion(resultados):
    """Muestra comparación entre modelos si hay más de uno."""
    if len(resultados) < 2:
        return
    
    print("\n" + "="*60)
    print("COMPARACIÓN DE MODELOS".center(60))
    print("="*60)
    
    modelos_list = list(resultados.keys())
    if 'baseline_lineal' in resultados and 'random_forest' in resultados:
        diff = abs(resultados['baseline_lineal']['minutos'] - resultados['random_forest']['minutos'])
        print(f"\n📈 Diferencia entre modelos: {diff:.1f} minutos")
        
        if diff < 2:
            print("   ✅ Predicciones muy consistentes (diferencia < 2 min)")
        elif diff < 5:
            print("   ⚠️  Predicciones moderadamente diferentes (2-5 min)")
        else:
            print("   ❌ Predicciones muy diferentes (>5 min) - revisar datos")


def casos_ejemplo():
    """Muestra casos de ejemplo para el usuario."""
    print("\n" + "="*60)
    print("CASOS DE EJEMPLO".center(60))
    print("="*60)
    
    casos = [
        {
            'nombre': 'Times Square → JFK Airport (Viernes tarde)',
            'pickup_lat': 40.7589, 'pickup_lon': -73.9851,
            'dropoff_lat': 40.6413, 'dropoff_lon': -73.7781,
            'hora': 18, 'dia': 4
        },
        {
            'nombre': 'Central Park → Brooklyn (Domingo mañana)',
            'pickup_lat': 40.7829, 'pickup_lon': -73.9654,
            'dropoff_lat': 40.6782, 'dropoff_lon': -73.9442,
            'hora': 10, 'dia': 6
        },
        {
            'nombre': 'Financial District → Upper East Side (Lunes AM)',
            'pickup_lat': 40.7074, 'pickup_lon': -74.0113,
            'dropoff_lat': 40.7736, 'dropoff_lon': -73.9566,
            'hora': 8, 'dia': 0
        }
    ]
    
    for i, caso in enumerate(casos, 1):
        dist = calcular_distancia_haversine(
            caso['pickup_lat'], caso['pickup_lon'],
            caso['dropoff_lat'], caso['dropoff_lon']
        )
        print(f"\n{i}. {caso['nombre']}")
        print(f"   Coordenadas: ({caso['pickup_lat']}, {caso['pickup_lon']}) → ({caso['dropoff_lat']}, {caso['dropoff_lon']})")
        print(f"   Distancia: {dist:.2f} km | Hora: {caso['hora']}:00 | Día: {caso['dia']}")


def main():
    """Ejecuta el predictor interactivo."""
    print("\n" + "="*60)
    print("PREDICTOR INTERACTIVO DE DURACIÓN DE VIAJES NYC".center(60))
    print("="*60)
    print("\nCarga los modelos ML entrenados y predice la duración")
    print("de viajes en base a coordenadas, hora y día de la semana.")
    
    # Cargar modelos
    modelos = cargar_modelos()
    
    if not modelos:
        print("\n❌ No se encontraron modelos entrenados.")
        print("   Ejecuta primero: python -m scripts.train_model")
        return 1
    
    while True:
        print("\n" + "="*60)
        print("MENÚ PRINCIPAL".center(60))
        print("="*60)
        print("\n1. Ingresar escenario personalizado")
        print("2. Ver casos de ejemplo")
        print("3. Salir")
        
        opcion = input("\nSelecciona una opción (1-3): ").strip()
        
        if opcion == '1':
            # Obtener datos del usuario
            datos = obtener_input_usuario()
            
            # Hacer predicción
            resultados = predecir_duracion(modelos, datos)
            
            # Mostrar comparación
            mostrar_comparacion(resultados)
            
            # Preguntar si quiere otro
            continuar = input("\n¿Realizar otra predicción? (s/n): ").strip().lower()
            if continuar != 's':
                break
        
        elif opcion == '2':
            casos_ejemplo()
        
        elif opcion == '3':
            print("\n👋 ¡Hasta luego!")
            break
        
        else:
            print("\n❌ Opción inválida. Selecciona 1, 2 o 3.")
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
