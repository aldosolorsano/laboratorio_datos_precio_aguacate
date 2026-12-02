# Experimento factorial: ¿qué configuración del extractor procesa más rápido sin errores?

**Ruta:** ingeniería (Análisis Estadístico, unidad 4) · **Código:** [`laboratorio/experimento.py`](../../laboratorio/experimento.py) · **Datos:** [`data/oro/experimento/`](../../data/oro/experimento/) (`corridas.csv` con cada corrida, su bloque y su orden)

> **Nota de honestidad.** Este experimento correspondía a E2 y no se entregó entonces (hallazgo H-04 de la [revisión interna](revision-interna.md)). Se diseñó, corrió y analizó en E4.

## 1. Planteamiento

- **Pregunta:** ¿qué combinación de factores minimiza el tiempo de procesamiento de la capa bronce del SNIIM sin introducir errores de lectura?
- **Unidad experimental:** una corrida completa que lee 44 páginas HTML reales del SNIIM (21,334 filas), arma la tabla y la escribe. Las páginas son una **copia local congelada** (`data/bronce/sniim/2026-11-09/`): nunca se consulta el sitio del SNIIM.
- **Respuestas:** tiempo total en segundos y tasa de error (páginas cuyo número de filas difiere de la referencia).
- **Equipo:** 12 núcleos, Python 3.14, semilla 4434.

| Factor | Nivel bajo (−1) | Nivel alto (+1) |
|---|---|---|
| A · procesos | 1 | 4 en paralelo |
| B · parser HTML | lxml | html.parser (BeautifulSoup) |
| C · formato de escritura | CSV | Parquet |
| D · tipos (solo en el 2⁴⁻¹) | float64 / object | float32 / category |

## 2. Principios del diseño

- **Aleatorización:** el orden de los 8 tratamientos se sortea dentro de cada réplica (`numpy.random.default_rng(4434)`).
- **Replicación:** 3 réplicas por tratamiento (24 corridas).
- **Bloqueo:** cada réplica es un bloque, para controlar la variación que no controlamos (calentamiento de caché, carga de la máquina, temperatura). El bloque no fue significativo (p = 0.79): las condiciones fueron estables.

## 3. Factorial 2³ completo

**Tiempos medios (s):**

| Procesos | Parser | CSV | Parquet |
|---|---|---|---|
| 1 | lxml | 0.81 | **0.77** |
| 1 | html.parser | 7.60 | 6.36 |
| 4 | lxml | 1.57 | 1.40 |
| 4 | html.parser | 3.28 | 3.10 |

**ANOVA de efectos fijos** (escala log; R² = 0.992). El log se eligió porque es la escala que mejor cumple los supuestos: Shapiro-Wilk p = 0.009 contra 0.0002 en la escala original, y Levene p = 0.60.

| Término | F | p | Lectura |
|---|---|---|---|
| A · procesos | 3.3 | 0.093 | Sin efecto principal claro… |
| **B · parser** | **1349.6** | **< 0.001** | El factor dominante: html.parser es ~8× más lento con 1 proceso |
| C · formato | 5.9 | 0.029 | Parquet ahorra poco (≈ 5–10 %), apenas significativo |
| **A × B** | **308.8** | **< 0.001** | …porque el efecto de los procesos **depende** del parser |
| A × C, B × C, A × B × C | 0.1 · 0.1 · 1.1 | > 0.3 | No significativas |
| Bloque | 0.2 | 0.79 | Condiciones estables entre réplicas |

**Interpretación de la interacción** (gráfica en el tablero, sección *Experimento*): con html.parser, pasar de 1 a 4 procesos reduce el tiempo de 7 s a 3.2 s. Con lxml lo **aumenta** de 0.79 s a 1.5 s, porque arrancar procesos y pasar resultados entre ellos cuesta más que leer 44 páginas con un parser rápido. Analizar el factor "procesos" por separado habría llevado a concluir que no importa (p = 0.09). La interacción muestra que sí importa, y en direcciones opuestas.

**Supuestos:** la homocedasticidad se cumple (Levene p = 0.60). La normalidad de los residuos se rechaza levemente (p = 0.009). El diseño es balanceado y en ese caso la prueba F es robusta a desviaciones moderadas de la normalidad. Además, las conclusiones dependen de efectos con F > 300, que no cambian por esa desviación. La corrida de confirmación (sección 6) valida el modelo de forma independiente.

## 4. Dos factores con interacción (A con cuatro niveles)

Procesos {1, 2, 4, 8} × parser {lxml, html.parser}, 3 réplicas aleatorizadas por bloque, ANOVA de dos vías en escala log (supuestos: Shapiro p = 0.47 y Levene p = 0.45, ambos cumplen).

| Procesos | lxml (s) | html.parser (s) |
|---|---|---|
| 1 | **0.82** | 6.39 |
| 2 | 1.48 | 4.46 |
| 4 | 1.55 | 3.40 |
| 8 | 2.15 | 3.51 |

Interacción procesos × parser: F = 2228.7, p < 0.001. Con html.parser el beneficio de paralelizar se agota en 4 procesos (de 4 a 8 ya no mejora). Con lxml, cada proceso adicional empeora el tiempo.

## 5. 2⁴ completo frente a 2⁴⁻¹ fraccionado

- **2⁴ completo:** 16 tratamientos (matriz en `resultados_experimento.json → completo_vs_fraccionado.matriz_2_4`).
- **2⁴⁻¹:** generador **D = ABC**, relación de definición **I = ABCD**, **resolución IV**. Usa 8 tratamientos: **50 % menos corridas**.

| Efecto | Confundido con |
|---|---|
| A | BCD |
| B | ACD |
| C | ABD |
| D | ABC |
| AB | CD |
| AC | BD |
| AD | BC |

Los efectos principales solo se confunden con interacciones triples, y las dobles se confunden por pares. Se corrió el 2⁴⁻¹ con 2 réplicas y se compararon sus efectos principales con los del 2³ completo, en segundos:

| Efecto | 2³ completo | 2⁴⁻¹ |
|---|---|---|
| Procesos | −1.55 s | −1.18 s |
| Parser | +3.95 s | +3.79 s |
| Formato | −0.41 s | 0.00 s |

El fraccionado reproduce los dos efectos grandes. Pierde el efecto pequeño del formato, que en el fraccionado queda confundido con ABD (procesos × parser × tipos). Esa es la contraparte del ahorro: un 2⁴⁻¹ sirve para cribar factores con efectos grandes, no para medir efectos finos.

## 6. Combinación óptima y corrida de confirmación

- **Óptimo según el modelo:** 1 proceso · lxml · Parquet, con predicción de **0.77 s** (intervalo de predicción del 95 %: 0.60–0.99 s).
- **Confirmación:** 5 corridas nuevas a esa configuración. Media de **0.77 s**, **dentro del intervalo**.
- **Mejora:** 90 % menos tiempo que la peor configuración (1 proceso · html.parser · CSV, 7.6 s) y 6 % menos que la configuración original del pipeline (1 proceso · lxml · CSV).
- **Errores:** 0 % de páginas con error en las 69 corridas. Ambos parsers producen exactamente las mismas 21,334 filas; lo verifica la prueba `test_parsers_coinciden`.

## 7. Conclusión para el observatorio

El pipeline ya usaba el parser y el número de procesos óptimos, y ahora hay evidencia que lo respalda. La única mejora disponible, escribir en Parquet, ya está aplicada en el dataset curado. **No se debe paralelizar la lectura del SNIIM:** con lxml empeora el tiempo hasta ×2.6 con 8 procesos. Este experimento es la evidencia de *eficiencia de desempeño* de la [evaluación ISO/IEC 25010](evaluacion-iso.md).
