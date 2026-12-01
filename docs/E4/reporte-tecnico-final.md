# Reporte Técnico Final · Observatorio del Aguacate Hass (E0–E4)

**Proyecto Integrador:** Trusted Data Lab · Tecnológico Nacional de México  
**Equipo:** Aldo Israel Solórzano Sánchez · Luis Machuca  
**Repositorio:** [https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate)  
**Tablero Público:** [https://aldosolorsano.github.io/laboratorio_datos_precio_aguacate/](https://aldosolorsano.github.io/laboratorio_datos_precio_aguacate/)

---

## 1. Arquitectura del Sistema (Medallion + Tres Puertas de Calidad)

El observatorio implementa una arquitectura por capas totalmente automatizada:

1. **Capa Bronce (`data/bronce/`)**: Datos crudos inmutables particionados por fuente y fecha con metadatos de captura (`_meta`, `capturado_utc`).
   - **SNIIM** ([`src/extractores/sniim.py`](../../src/extractores/sniim.py)): Scraping ético con Playwright respetando `robots.txt` y pausas de 3 segundos entre peticiones.
   - **Banxico SIE** ([`src/extractores/banxico.py`](../../src/extractores/banxico.py)): Tipo de cambio FIX USD/MXN (serie `SF43718`).
   - **Open-Meteo** ([`src/extractores/openmeteo.py`](../../src/extractores/openmeteo.py)): Temperatura media y precipitación diaria en Uruapan, Tancítaro y Ciudad Guzmán.
   - **Mastodon API** ([`src/extractores/redes_sociales.py`](../../src/extractores/redes_sociales.py)): Publicaciones e interacciones reales públicas sin datos personales (0 PII).
2. **Capa Plata (`data/plata/`) y Cuarentena (`data/cuarentena/`)**:
   - **Puerta de Calidad 1 (Pandera)**: Validación de esquema, tipos, unicidad y reglas de negocio (`precio_min <= precio_frec <= precio_max`). Los 4 registros anómalos detectados fueron aislados en cuarentena con motivo explícito (nunca borrados en silencio).
3. **Capa Oro (`data/oro/`)**:
   - Tablas integradas con trazabilidad 100% auditable mediante hashes SHA-256 en [`data/oro/linaje.json`](../../data/oro/linaje.json).
   - Resultados de pronósticos ([`data/oro/pronostico/evaluacion.json`](../../data/oro/pronostico/evaluacion.json)), benchmark ([`metricas_optimizacion.json`](../../data/oro/optimizacion/metricas_optimizacion.json)) y análisis multivariado ([`resultados_multivariados.json`](../../data/oro/multivariado/resultados_multivariados.json)).
4. **Capa Curada (`data/curado/`)**:
   - Dataset abierto bajo licencia **CC BY 4.0** publicado en formato dual: [`precios_aguacate_mexico.csv`](../../data/curado/precios_aguacate_mexico.csv) (15,338 cotizaciones) y [`precios_aguacate_mexico.parquet`](../../data/curado/precios_aguacate_mexico.parquet) (110 KB, compresión Snappy), documentado en [`docs/E3/datasheet.md`](../E3/datasheet.md).

---

## 2. Optimización Medida del Pipeline (E2 → E3)

Evaluado formalmente con [`tools/benchmark_optimizacion.py`](../../tools/benchmark_optimizacion.py) sobre 15,338 cotizaciones:

| Métrica | Pipeline Base (E2) | Pipeline Optimizado (E3) | Mejora |
|---|---|---|---|
| Tiempo de limpieza y transformación | 4.563 s | 2.689 s | **41.1% más rápido (1.70x)** |
| Memoria RAM del DataFrame | 6.94 MB | 2.82 MB | **59.4% menos RAM** (`float32` + `category`) |
| Almacenamiento en disco | 2.47 MB (CSV) | 0.07 MB (Parquet) | **97.1% ahorro en disco** |
| Throughput | 3,361 filas/s | 5,703 filas/s | **+69.7%** |

---

## 3. Análisis Estadístico y Supuestos (E1–E3)

### 3.1 Series de Tiempo y Pronósticos (`laboratorio/pronostico.py`)
- Se evaluaron **4 modelos** (Suavizamiento Exponencial Simple, Holt, Holt-Winters y ARIMA) sobre bloques continuos de entrenamiento/prueba con selección estricta por **MAE**, **RMSE** y **MAPE** frente a la línea base ingenua.
- **Puerta de Calidad 3 (Supuestos):** Se aplicó Dickey-Fuller Aumentada (ADF), inspección ACF/PACF y prueba de Ljung-Box sobre residuos. Donde la serie diferenciada mantiene $p \ge 0.05$ (Iztapalapa), el tablero despliega explícitamente una nota de carácter exploratorio junto al intervalo del 95%.

### 3.2 Análisis Multivariado (`laboratorio/multivariado.py`)
- **Matriz multivariada:** 8 variables numéricas sobre 11,426 observaciones.
- **Normalidad multivariada (Mardia + Q-Q Mahalanobis):** $p < 0.001$ en sesgo y curtosis; se concluye no normalidad multivariada y se advierte en el tablero.
- **PCA:** Estandarización Z-score; **PC1** (*Índice de Precio Mayorista*, 40.68%), **PC2** (*Índice de Clima y Tipo de Cambio*, 19.05%), **PC3** (*Índice de Actividad en Redes*, 16.93%).
- **MANOVA:** Comparación simultánea de 4 mercados centrales; **Lambda de Wilks = 0.2482** ($p < 0.001$) y **Traza de Pillai = 0.9616** ($p < 0.001$), evitando la inflación del error Tipo I de múltiples ANOVAs separados.

---

## 4. Sistema de Calidad, Auditoría y Sello TDL

- **Plan SQA (IEEE 730)** en [`docs/E1/sqa.md`](../E1/sqa.md) y **Ética/Legalidad** en [`docs/etica-datos.md`](../etica-datos.md).
- **Puerta de Calidad 2 (Integración Continua):** Workflows en `.github/workflows/` ejecutan pruebas unitarias (19/19 OK en `tests/test_e1.py`, `test_e2.py`, `test_e3.py`, `test_e4.py`), linter y actualización semanal desatendida ([`actualizacion-automatica.yml`](../../.github/workflows/actualizacion-automatica.yml)).
- **Modelos de proceso y PSP:** Autoevaluación Nivel 2 en **MoProSoft** y **CMMI**, retrospectiva PSP E0–E3 (21.25 horas registradas, reducción de error de estimación de +35% a +15%) y cumplimiento de los **6 criterios del Sello TDL** en [`docs/E3/modelos-proceso-sello-tdl.md`](../E3/modelos-proceso-sello-tdl.md).

---

## 5. Reproducción por Terceros

```bash
git clone https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate.git
cd laboratorio_datos_precio_aguacate
pip install -r requirements-e3.txt
python -m pipeline.e3
python -m laboratorio.pronostico
python -m laboratorio.multivariado
python -m laboratorio.tablero
python -m unittest discover -s tests -v
python demo.py
```
