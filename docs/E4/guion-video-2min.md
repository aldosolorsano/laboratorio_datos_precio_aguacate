# Guion de Video (2 minutos) · Portafolio y Plan B (Demo Day)

**Duración objetivo:** 120 segundos exactos.

---

| Tiempo | Escena en pantalla | Narración |
|---|---|---|
| **0:00 – 0:20** | Portada del tablero público (`docs/index.html`) con el **Sello TDL** visible | *"En México, los precios del aguacate Hass cambian cada semana y muchos mayoristas compran a ciegas. Creamos el Observatorio del Aguacate Hass: datos reales, demostración estadística y calidad certificada."* |
| **0:20 – 0:45** | Código de `src/extractores/` + `pipeline/e3.py` y terminal corriendo | *"Capturamos automáticamente cotizaciones del SNIIM, tipo de cambio de Banxico, clima de Open-Meteo y publicaciones reales de Mastodon sin datos personales. Nuestro pipeline optimizado E3 procesa más de 15,000 registros en 2.6 segundos, ahorrando 59% de RAM y 97% de disco con Apache Parquet."* |
| **0:45 – 1:15** | Tablero: pronósticos de 4 mercados y Biplot interactivo PCA | *"Evaluamos cuatro modelos estadísticos por su error real fuera de muestra, logrando pronósticos a 8 semanas con intervalos del 95%. Con MANOVA y Componentes Principales demostramos que las centrales de abasto difieren significativamente y resumimos 8 variables en un mapa visual comprensible."* |
| **1:15 – 1:45** | Terminal ejecutando `python -m unittest discover -s tests -v` (19 OK) y `python demo.py` | *"Cada cambio pasa por puertas automáticas con Pandera y 19 pruebas unitarias en GitHub Actions. Además, el flujo semanal automático actualiza datos, modelos y tablero cada lunes sin intervención humana."* |
| **1:45 – 2:00** | Cierre con URL de GitHub Pages y ficha del Sello TDL | *"Todo el código y el dataset curado bajo licencia CC BY 4.0 están listos para reproducirse en cualquier equipo. Esto es Trusted Data Lab."* |
