## Ética, privacidad y sesgos en datos de transporte

Este proyecto trabaja con datos de viajes (coordenadas GPS, tiempos, proveedores). A continuación, se resumen riesgos y mitigaciones aplicadas/propuestas.

### Privacidad

- Riesgo: Reidentificación de trayectorias (inicio/fin de viaje pueden revelar domicilio o trabajo).
- Medidas:
  - Se filtran outliers y se evita publicar coordenadas exactas en productos finales; las visualizaciones son agregadas (bins/hexbin, mincnt).
  - Propuesta: k-anonymity espacial (agrupar puntos hasta que haya ≥k viajes por celda), jitter espacial controlado y redondeo de coordenadas a 3-4 decimales.
  - Enriquecimiento con APIs: no se almacenan identificadores personales ni se reenvían datos sensibles; se usa caché local.

### Sesgos de datos

- Riesgo: Cobertura sesgada hacia zonas urbanas con mayor densidad de taxis; estacionalidad/horas pico.
- Medidas:
  - Evaluación de distribuciones train/test (Mann-Whitney, KS) para detectar drift.
  - Estratificación temporal en el split para preservar estructura temporal.
  - Métricas por segmento (hora, día, zona) para detectar performance desigual.

### Uso responsable y cumplimiento

- Licencias y términos de uso del dataset (Kaggle) y APIs (OpenWeather): respetar limitaciones y atribución.
- Propuesta cloud: si se suben datos a S3/Drive, aplicar políticas de acceso mínimo y cifrado en reposo.

### Recomendaciones

1. Aplicar anonimización espacial (k-anonymity) antes de compartir datasets derivados.
2. Reportar métricas de equidad por zona/periodo cuando el modelo afecte decisiones operativas.
3. Documentar versión del dataset, rango temporal y supuestos del modelo.