# Evidencia de optimización medida (antes vs. después)

**Medición:** 2 de diciembre de 2026 (Sesiones #54–#55) · Linux x86_64, 16 núcleos, Python 3.14, pandas/pyarrow de `requirements-e3.txt`.
**Datos:** misma capa bronce versionada para ambas versiones (30,020 cotizaciones válidas).
**Cómo reproducir:** `python tools/benchmark_optimizacion.py` → [`data/oro/optimizacion/metricas_optimizacion.json`](../../data/oro/optimizacion/metricas_optimizacion.json).

El "antes" es código que sigue en el repositorio (`pipeline/e1.py::limpiar`, bucles con `Decimal`, tipos `object`/`float64`, salida CSV). El "después" es `pipeline/e3.py::limpiar_optimizado` (vectorizado, `category`/`float32`, Parquet Snappy), introducido en [`a2f14ef`](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate/commit/a2f14ef). Las dos se ejecutan sobre los mismos datos y en la misma máquina, así que la comparación es directa.

## 1. Tiempo de ejecución y recursos

Mediana de 4 corridas consecutivas (dispersión < 2 %).

| Métrica | Antes | Después | Mejora | Técnica |
|---|---:|---:|---:|---|
| Limpieza y transformación bronce → plata | 4.15 s | 1.45 s | **2.85× (−64.9 %)** | Vectorización NumPy/pandas en lugar de bucles `Decimal` |
| Memoria del DataFrame | 13.57 MB | 5.51 MB | **−59.4 %** | `float64`→`float32`, `object`→`category` |
| Tamaño en disco (capa plata) | 4.80 MB (CSV) | 0.13 MB (Parquet) | **−97.2 %** | Parquet con compresión Snappy |
| Escritura | 0.090 s | 0.024 s | **3.8×** | Parquet columnar |
| Lectura | 0.031 s | 0.011 s | **2.8×** | Parquet columnar |
| Dataset curado publicado | 9.17 MB (CSV) | 0.18 MB (Parquet) | **−98.0 %** | Se publican ambos formatos |

Corrida completa del pipeline hoy (`scripts/actualizar.sh --sin-captura`: E1, E3, 4 modelos, estacionalidad, multivariado y tablero): **17.0 s** de reloj. Demo del Demo Day (`python demo.py --sin-red`): **19 s**.

## 2. Tasa de errores

| Métrica | Antes | Después | Cambio | Corrección (commit) |
|---|---:|---:|---:|---|
| Corridas fallidas de GitHub Actions | 42 de 75 (**56.0 %**) · 9 nov – 1 dic | 2 de 9 (**22.2 %**) · 1 – 2 dic | **−33.8 pp** | Workflows corregidos y `captura-e2` (Reddit sin credenciales) retirado: [`d364510`](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate/commit/d364510) |
| Fallas de CI aún abiertas | `captura-e2` fallaba 8 de 8 veces y `Validación E1 y E2` 21 de 32 | **0**: las 6 últimas corridas de CI están en verde | — | La única falla de CI posterior (`b3ea248`, faltaba playwright) se corrigió en [`a2b9b54`](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate/commit/a2b9b54) |
| Ventanas SNIIM incompletas (paginación) | Se perdía la página 2 de las ventanas de 180 días | El extractor verifica cada página y falla en voz alta; ventanas de 10 días | — | [`2b107a9`](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate/commit/2b107a9) |
| Registros en cuarentena | 4 de 15,342 (0.026 %) | 8 de 30,028 (0.027 %) | estable | Mismas reglas pandera sobre el doble de datos |

Fuente: `gh run list` (84 corridas, 9 nov – 2 dic 2026) y `calidad/bitacora-captura.json`.

## 3. Calidad de datos

| Métrica | Antes (E2, 22 nov) | Después (2 dic) | Cambio |
|---|---:|---:|---:|
| Cotizaciones válidas | 15,338 | 30,020 | **+95.7 %** |
| Días de cotización | 391 | 768 | **+96.4 %** |
| Semanas continuas (Iztapalapa) | 28 | 160 | **5.7×** |
| Observaciones de la fuente especializada | 0 (Reddit sin captura) | 23.02 % de filas con conteo Mastodon | de 0 a operativa |
| Completitud de valores esperados (ISO/IEC 25012) | — | 99.96 % | — |
| Trazabilidad bronce → oro (SHA-256) | 100 % | 100 % | se mantiene |
| Duplicados exactos removidos | — | 1,298 detectados y descartados; 0 claves duplicadas | — |

Fuentes: `git show e2:data/oro/calidad_e2.json`, `data/oro/calidad_e3.json`, `docs/E3/datasheet.md`.

## Lectura honesta

- La tasa de cuarentena **no mejoró**: se mantuvo en ≈ 0.03 % con el doble de datos. Lo que mejoró fue la cobertura (paginación) y la estabilidad del CI.
- La medición de "después" en Actions abarca solo 9 corridas (1–2 dic). Hay que volver a medirla con la ventana de 14 días de `tools/disponibilidad.py` antes del Demo Day.
- El benchmark anterior (26 nov, 15,338 filas) reportaba 1.97×. Con el doble de datos la ventaja de la vectorización sube a 2.85×, como se espera de un algoritmo con menor costo por fila.
