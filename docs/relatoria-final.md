# Relatoría Final del Proyecto · Observatorio del Aguacate Hass (E0–E4)

**Equipo:** Aldo Israel Solórzano Sánchez · Luis Machuca  
**Periodo:** 2 de noviembre – 4 de diciembre de 2026  
**Repositorio:** [https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate)

---

## 1. Historia Completa del Observatorio (E0 → E4)

| Etapa | Qué construimos | Hito clave | Relatoría de etapa |
|---|---|---|---|
| **E0 · Arranque** | Entrevista con productor local, 3 preguntas analíticas y captura automática inicial (SNIIM, Banxico, Open-Meteo). | 3 años de historia mayorista en Capa Bronce y bitácoras PSP abiertas. | [docs/E0/ENTREGA.md](E0/ENTREGA.md) |
| **E1 · Datos de confianza** | Puerta de calidad Pandera con cuarentena, capas Plata y Oro, 4 modelos de pronóstico y Plan SQA IEEE 730. | 15,338 cotizaciones limpias y primer tablero con pronósticos por MAE. | [docs/relatoria-E1.md](relatoria-E1.md) |
| **E2 · Experimento y auditoría** | Integración de red social real (Mastodon API), linaje SHA-256 Bronce→Oro, ética de datos y evaluación ISO/IEC 25010 y 25012. | Trazabilidad 100% auditable y cierre de auditoría cruzada. | [docs/relatoria-E2.md](relatoria-E2.md) |
| **E3 · Mapa multivariado y sello** | Optimización medida (41% tiempo, 59% RAM, 97% disco Parquet), dataset CC BY 4.0, PCA + MANOVA + Mardia, PSP, MoProSoft/CMMI y Sello TDL. | Mapa multivariado interactivo en el tablero y automatización semanal en GitHub Actions. | [docs/relatoria-E3.md](relatoria-E3.md) |
| **E4 · Demo Day y cierre** | Reporte de inteligencia de 2 páginas, reporte técnico final, modelo de negocio, guion de pitch (7 min) y video (2 min). | Producto completo listo para demostración en vivo ante clientes y jurado. | Este documento |

---

## 2. Reflexiones Individuales

### Aldo Israel Solórzano Sánchez (Ingeniería de Datos / Arquitectura / CI)
* **Ingeniería de Datos:** Construir un pipeline real implica enfrentar sitios web con *ViewState* dinámico (SNIIM), límites de APIs (Reddit HTTP 403 $\rightarrow$ migración a Mastodon API) y optimización de memoria con `float32`, `category` y Parquet.
* **Análisis Estadístico:** Integrar los modelos econométricos y multivariados en código reproducible (`pronostico.py` y `multivariado.py`) permitió que el tablero se actualice semanalmente con rigor matemático real y sin cálculos manuales.
* **Calidad en SI:** Usar GitHub Actions, Pandera y pruebas unitarias automáticas demostró que la calidad no es burocracia, sino la red de seguridad que evita publicar datos corruptos cuando una fuente externa cambia.

### Luis Machuca (Análisis Estadístico / Investigación / Documentación)
* **Ingeniería de Datos:** Documentar las fuentes, sus licencias y crear una ficha técnica (*Datasheet*) comprensible para cualquier persona nos obligó a traducir métricas técnicas en decisiones claras (mayoreo vs. menudeo).
* **Análisis Estadístico:** Ver cómo MANOVA y PCA revelan diferencias regionales entre centrales de abasto que una tabla simple ocultaba consolidó la importancia de validar supuestos (Mardia, Ljung-Box, ADF) antes de comunicar un hallazgo.
* **Calidad en SI:** Llevar registros de tiempo y defectos bajo PSP mostró exactamente dónde invertimos esfuerzo y cómo nuestra precisión de estimación mejoró de +35% en E0 a +15% en E3.

---

## 3. Declaración de Uso de IA Generativa

Durante el desarrollo del proyecto se utilizó **Antigravity (asistente de IA)** para acelerar la implementación de scripts de extracción, vectorización en Pandas/PyArrow, generación de visualizaciones Plotly, estructura de pruebas unitarias y redacción técnica. Todo el código, las pruebas estadísticas, los resultados numéricos y la arquitectura fueron ejecutados, verificados y defendidos por ambos integrantes del equipo.
