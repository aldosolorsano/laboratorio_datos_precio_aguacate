# Reporte técnico final · Observatorio del Aguacate Hass

**Trusted Data Lab** · Tecnológico Nacional de México, campus Colima · 4 de diciembre de 2026
**Equipo:** Aldo Israel Solórzano Sánchez · Elías Meléndez Guzmán · Luis Fernando Machuca Carrillo
**Repositorio:** <https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate> · **Tablero:** <https://aldosolorsano.github.io/laboratorio_datos_precio_aguacate/>

**Pregunta central (E0):** ¿cuándo y a dónde conviene vender o comprar aguacate Hass, y cuánto se puede anticipar su precio mayorista a 4–8 semanas?

## 1. Arquitectura

```
Fuentes                 Bronce (crudo, git + SHA-256)      Plata (validado)          Oro (analítico)                 Publicación
SNIIM ─ Playwright ──┐  data/bronce/sniim/<fecha>/*.html   data/plata/               data/oro/cotizaciones.csv       data/curado/*.csv|.parquet
Banxico ─ API ───────┼─► data/bronce/banxico/*.json  ──►   precios_sniim.csv   ──►   data/oro/precios_semanales.csv ─► docs/index.html (GitHub Pages)
Open-Meteo ─ API ────┤  data/bronce/openmeteo/*.json       ▲                          data/oro/linaje.json
Mastodon ─ API ──────┘  data/bronce/redes/*.json           │ PUERTA 1 (pandera)       data/oro/pronostico/ · multivariado/ · experimento/
                                                           └─► data/cuarentena/ (con motivo)        ▲ PUERTA 3 (supuestos estadísticos)
                        PUERTA 2: CI en cada push (ruff · pytest ≥ 60 % · pip-audit · gitleaks)
```

| Componente | Código | Se ejecuta |
|---|---|---|
| Extractores | `src/extractores/{sniim,banxico,openmeteo,redes_sociales,inegi}.py` | `captura.yml` diario (APIs); `actualizacion-automatica.yml` cada lunes (SNIIM + todo el flujo + Pages) |
| Pipeline | `pipeline/e1.py` (plata, oro semanal, perfil) · `pipeline/e3.py` (curado optimizado, linaje) | Cada lunes y en cada push (CI) |
| Laboratorio | `laboratorio/{pronostico,estacionalidad,multivariado,experimento}.py` | Cada lunes; el experimento se corre a mano porque mide tiempos |
| Tablero | `laboratorio/tablero.py` → `docs/index.html` | Cada lunes |
| Calidad | `tools/{calidad,disponibilidad,reproducibilidad}.py` · `scripts/verificar_calidad.sh` | En CI y antes de cada entrega |

## 2. Fuentes

| Fuente | Datos | Acceso y frecuencia | Volumen en bronce | Licencia y ética |
|---|---|---|---|---|
| SNIIM (Secretaría de Economía) | Precio mínimo, máximo y frecuente del aguacate Hass de primera por origen, destino y presentación | Formulario ASP.NET automatizado con Playwright; semanal | 89 páginas HTML, nov 2023 – nov 2026 | Información pública. Se lee `robots.txt` antes de cada ejecución; User-Agent identificado; 3 s entre acciones |
| Banxico SIE | Tipo de cambio FIX (SF43718) | API REST con token (GitHub Secret); diaria | Una serie completa por captura | Términos de uso del SIE |
| Open-Meteo Archive | Temperatura media y precipitación diaria en Uruapan, Tancítaro y Ciudad Guzmán | API sin llave; diaria (~7 días de retraso) | 3 series diarias desde 2023 | CC BY 4.0 |
| Mastodon (fuente especializada, E2) | Publicaciones e interacciones con #aguacate, #palta y #avocado | API pública oficial; diaria | 297 publicaciones (solo id, fecha y contadores) | Solo agregados; 1.5 s entre peticiones; cero datos personales |

Reddit se planteó en E2 con OAuth 2.0 y se descartó: no hubo una captura verificable (ver `docs/E2/ENTREGA.md` §5). La declaración de ética por fuente está en [`docs/etica-datos.md`](../etica-datos.md).

## 3. Limpieza, integración y puerta de calidad

1. **Lectura verificada:** solo se aceptan consultas del SNIIM cuyas páginas están completas (marcadores "Página n de N" superior e inferior y la tabla presente).
2. **Normalización:** precio ÷ peso de la presentación → MXN/kg (Kilogramo o "Caja de N kg."). Una presentación sin peso se rechaza.
3. **Duplicados:** se descartan 1,298 filas idénticas de ventanas traslapadas. Las claves repetidas con precios distintos van a cuarentena; no se elige una arbitrariamente.
4. **Puerta 1 (pandera):** `pipeline.e1.ESQUEMA`, compartido por E1 y E3. Valida tipos, cadenas no vacías, precios > 0, clave única `fecha+presentacion+origen+mercado` y mínimo ≤ frecuente ≤ máximo. Resultado: **30,020 aceptadas y 8 en cuarentena**, todas por violar el orden de precios, con su motivo en `data/cuarentena/precios_sniim.csv`.
5. **Faltantes:** el mecanismo se documenta por variable. Clima: no aplica a orígenes sin estación (estructural, no se imputa). FIX: días sin publicación de Banxico (MAR por calendario bancario). Redes: fuera de la ventana observada (desconocido); dentro de ella, un día sin publicaciones vale 0. Serie semanal: interpolación temporal solo si falta una semana dentro de un bloque continuo (0 casos en las series pronosticadas).
6. **Atípicos:** 111 precios marcados por IQR por mercado en `perfil_precios.csv` y conservados. El pico de 2024 a $100/kg es real y es información.
7. **Normalización, discretización y reducción (E1):** min-max y z-score por mercado, bandas de precio de $25 y agregación diaria → semanal (mediana de medianas diarias; reduce 86.5 % las filas de los mercados objetivo). Detalle en [`docs/E1/diccionario-oro.md`](../E1/diccionario-oro.md).
8. **Integración:** FIX por fecha; clima por fecha y origen (promedio de las localidades del estado); redes por fecha. Las uniones usan `validate="many_to_one"` para impedir duplicados por la integración.
9. **Linaje:** cada fila de oro conserva `archivo_sniim`, `archivo_banxico`, `archivo_clima`, `archivo_redes` e `ingesta_bronce_fecha`. `data/oro/linaje.json` guarda el SHA-256 de cada archivo de bronce. Trazabilidad medida: 100 %.

## 4. Análisis estadísticos y sus supuestos

### 4.1 Pronóstico (U3) · `laboratorio/pronostico.py`

- **Serie:** precio frecuente semanal (mediana de medianas diarias), 160 semanas continuas (nov 2023 – nov 2026) en Iztapalapa y los dos mercados de Guadalajara. Monterrey tiene 29 semanas continuas: **no se pronostica** porque el mínimo del proyecto es 36.
- **Caracterización:** tendencia con un pico en 2024 ($100/kg en Iztapalapa) y un ciclo anual (sección 4.2). La descomposición es **aditiva** porque la correlación nivel–dispersión es < 0.5 (0.47, −0.01 y −0.13).
- **Estacionariedad:** ADF en nivel con p = 0.32, 0.21 y 0.11, así que se diferencia (d = 1). Tras diferenciar, p < 0.05 en los tres. ACF y PACF de la serie diferenciada se guardan con su banda ±1.96/√n.
- **Modelos:** suavizamiento simple, Holt, Holt-Winters (periodo estacional por AIC entre 4, 13, 26 y 52 semanas) y ARIMA (p, q ∈ {0, 1, 2} por AIC). La escala (precio o log-precio) también se elige por error fuera de muestra.
- **Selección:** se separan las últimas 8 semanas (5 oct – 23 nov 2026) como prueba y gana el menor MAE. También se reportan RMSE y MAPE, y la comparación con repetir el último precio.

| Mercado | Ganador | MAE | RMSE | MAPE | Último precio (MAE) | Ljung-Box p | ARCH p |
|---|---|---|---|---|---|---|---|
| Iztapalapa | ARIMA(2,1,2) | 0.83 | 0.97 | 2.4 % | 1.46 (−43 %) | 0.47 ✓ | 0.99 ✓ |
| Abasto Guadalajara | Holt-Winters (4) | 3.27 | 3.51 | 11.9 % | 4.44 (−26 %) | 0.80 ✓ | 0.36 ✓ |
| Felipe Ángeles | ARIMA(1,1,0) | 1.00 | 2.03 | 3.0 % | 1.00 (empate) | 0.79 ✓ | **0.002 ✗** |

- **Puerta 3:** los residuos de los tres ganadores no tienen autocorrelación (Ljung-Box p ≥ 0.05). Felipe Ángeles tiene **varianza condicional cambiante** (ARCH p = 0.002) y el tablero lo advierte: el intervalo puede subestimar las rachas volátiles. Una prueba que no se puede calcular queda en `null`. Sin intervalo válido no se publica pronóstico.
- **Intervalos:** ARIMA usa el intervalo analítico; los suavizamientos usan 2,000 simulaciones bootstrap con semilla fija. Contuvieron 8 de 8 semanas de prueba. Son anchos (Iztapalapa a 4 semanas: $16.5–$52.2) porque la volatilidad semanal es alta: desviación de ±$4–7 entre semanas consecutivas.
- **Correlación cruzada con el FIX:** máxima de 0.24 con 2 semanas de rezago en Iztapalapa; descriptiva, no causal.

### 4.2 Estacionalidad · `laboratorio/estacionalidad.py`

Razón a la media móvil centrada de 12 meses sobre el precio nacional mensual (37 meses). Índice máximo en julio (124.6) y mínimo en febrero (82.4). Kruskal-Wallis entre meses: H significativo, p = 0.008. Es una prueba no paramétrica porque solo hay 3 observaciones por mes.

### 4.3 Experimento factorial (U4) · `laboratorio/experimento.py`

Detalle completo en [`experimento-factorial.md`](experimento-factorial.md). Diseño 2³ sobre nuestro extractor (procesos × parser × formato) con 3 réplicas aleatorizadas y la réplica como bloque; ANOVA en escala log (R² = 0.99). El parser domina (F = 1350) y su interacción con el número de procesos es significativa (F = 309). Se incluyen el diseño de dos factores (procesos 1/2/4/8 × parser) con interacción, el 2⁴ frente al 2⁴⁻¹ (D = ABC, resolución IV, 50 % de ahorro) con su tabla de alias, y una corrida de confirmación dentro del intervalo de predicción.

### 4.4 Análisis multivariado (U5) · `laboratorio/multivariado.py`

- **Unidad y matriz:** 42 centrales con ≥ 100 cotizaciones × 6 variables: prima vs. mediana nacional del día, CV del precio semanal, margen mín–máx relativo, % de abasto michoacano, entropía de orígenes y días cotizados por semana. No se imputa nada.
- **Normalidad multivariada:** Mardia rechaza en sesgo (p < 0.001) y en curtosis (p = 0.012); la Q-Q de Mahalanobis lo confirma. Consecuencia: el PCA se usa como herramienta descriptiva y la significancia del MANOVA se confirma por permutación.
- **PCA (estandarizado):** PC1 *precio inestable y abasto michoacano* (29.9 %), PC2 *margen amplio y cotización frecuente* (19.1 %), PC3 *cotización frecuente y muchos orígenes* (18.1 %). Kaiser retiene 4 componentes. Los nombres se derivan de las dos cargas mayores.
- **Perfiles:** Ward con k = 5 por silueta (0.38) y al menos 3 centrales por perfil. Destaca el perfil *abasto diversificado, plazas caras* (13 centrales, prima +25 %, 8 % de fruta michoacana).
- **MANOVA por región** (Norte, Occidente-Bajío, Centro, Sur-Sureste) sobre 501 observaciones mercado × trimestre: Λ de Wilks = 0.525, traza de Pillai = 0.577 (p < 0.001). Con 999 permutaciones de región entre mercados completos, p = 0.003; la permutación respeta que los trimestres de una central no son independientes. En los ANOVAs separados con Bonferroni, la volatilidad **no** difiere entre regiones; la prima, el margen y el origen sí.

## 5. Sistema de calidad

| Elemento | Evidencia |
|---|---|
| Plan SQA (IEEE 730) | [`docs/E1/sqa.md`](../E1/sqa.md) |
| Registros PSP de defectos y tiempo (individuales) | [`calidad/`](../../calidad/) · retrospectiva en [`docs/E3/retrospectiva-psp.md`](../E3/retrospectiva-psp.md) |
| Puerta 1 · datos | pandera en `pipeline/e1.py` (usada también por E3) |
| Puerta 2 · integración continua | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml): ruff, 53 pruebas con cobertura ≥ 60 % (medida: 74 %), pipeline, laboratorio, pip-audit y gitleaks |
| Puerta 3 · supuestos | ADF, Ljung-Box y ARCH (pronóstico); Shapiro-Wilk y Levene (experimento); Mardia (multivariado) |
| Fiabilidad | `tools/disponibilidad.py` sobre la bitácora pública de Actions. 14 días (al 2 dic): 92.26 %, MTBF 310 h, MTTR 26 h, por una caída real del 30 nov al 2 dic: el cron de GitHub no se disparó el 30 y Open-Meteo falló el 1; 26 h sin captura fresca |
| ISO/IEC 25010 y 25012 | [`evaluacion-iso.md`](evaluacion-iso.md) |
| Modelos de proceso (MoProSoft, CMMI, SPICE, PSP/TSP) | [`docs/E3/modelos-proceso-sello-tdl.md`](../E3/modelos-proceso-sello-tdl.md) |

### Sello TDL (estado real al 2 de diciembre de 2026)

| Criterio | Umbral | Medido | Estado |
|---|---|---|---|
| Disponibilidad de la captura (14 días) | ≥ 95 % | 92.26 % (caída de 26 h, 30 nov–2 dic) | **No cumple** |
| Completitud de la capa oro (ISO/IEC 25012) | ≥ 95 % | 99.96 % | Cumple |
| Cobertura de pruebas | ≥ 60 % | 74 % | Cumple |
| Secretos expuestos | 0 | 0 (gitleaks, historial completo) | Cumple |
| Hallazgos críticos de auditoría abiertos | 0 | Sin auditoría cruzada | **Sin evidencia** |
| Reproducibilidad | Un clon limpio produce los mismos resultados | 8/8 artefactos idénticos (`tools/reproducibilidad.py`) | Cumple |

**4 de 6 criterios con evidencia (medición del 2 dic 2026). El Sello no se declara obtenido.**

## 6. Resultados de auditoría

- **Auditoría cruzada (E2):** no se realizó ni la del otro equipo a este observatorio ni la nuestra a otro. Los documentos de E3 que la daban por cerrada se corrigieron.
- **Revisión interna de E4:** [`revision-interna.md`](revision-interna.md), 19 hallazgos (7 críticos, 8 mayores, 4 menores). Quedan abiertos dos: la auditoría cruzada (H-01) y la activación de GitHub Pages por el dueño del repositorio (H-08).

## 7. Lecciones aprendidas

1. **Una cifra escrita a mano es una cifra no verificada.** El tablero de E3 declaraba 99.97 % de completitud y un Sello cumplido sin medirlos. Ahora toda cifra publicada sale de un cálculo con su evidencia enlazada.
2. **Las pruebas deben poder fallar.** `diagnostico = True` y los `except: p = 0.50` hacían imposible que la puerta 3 rechazara algo. Un control que no puede fallar no controla nada.
3. **Medir la cobertura cambia lo que se prueba.** Con 21 pruebas sentíamos que estábamos cubiertos; al medir salió 19 %. Las pruebas nuevas generan sus propios datos y simulan la red, y encontraron un error real (el bootstrap no reproducible).
4. **Los datos faltantes eran un defecto del extractor, no del mundo.** Los huecos de noviembre a abril venían de la paginación del SNIIM. Corregirlo dio 160 semanas y volvió defendibles el pronóstico y la estacionalidad.
5. **Un resultado negativo también es un hallazgo.** El modelo no supera al último precio en Felipe Ángeles, y el experimento mostró que paralelizar empeora con lxml. Publicarlo da más credibilidad que esconderlo.
6. **La unidad de análisis define la pregunta.** El PCA por cotización con clima y redes imputados no respondía nada. Por central de abasto responde la pregunta de E0: qué perfiles de plaza existen.

## 8. Cómo reproducir y operar el observatorio

```bash
git clone https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate.git
cd laboratorio_datos_precio_aguacate
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt -r requirements-sniim.txt
playwright install chromium                            # solo para capturar SNIIM

scripts/actualizar.sh --sin-captura     # reconstruye todo desde bronce (≈ 1 min)
python -m pytest --cov                   # 53 pruebas
scripts/verificar_calidad.sh             # evidencia ISO y Sello en calidad/
python demo.py                           # demo en vivo (o --sin-red)
python -m laboratorio.experimento        # experimento factorial (≈ 6 min)
```

**Operación diaria (sin intervención):** `captura.yml` (12:00 UTC) guarda Open-Meteo, Banxico y Mastodon en bronce. `actualizacion-automatica.yml` (lunes 14:00 UTC) captura SNIIM, reconstruye todo, corre las pruebas y publica el tablero.

**Secretos requeridos:** `BANXICO_TOKEN` (y opcionalmente `INEGI_TOKEN`) en *Settings → Secrets and variables → Actions*.

**Si algo falla:**

| Síntoma | Qué revisar |
|---|---|
| Baja la disponibilidad | Pestaña *Actions* → `captura-bronce`: el paso que falló muestra la fuente |
| SNIIM incompleto | Correrlo local con `SNIIM_VENTANA_DIAS=10 SNIIM_DESDE=AAAA-MM-DD python src/extractores/sniim.py` |
| Crece la cuarentena | `data/cuarentena/precios_sniim.csv`, columna `motivo` |
| Falla el CI | Correr local `ruff check .` y `pytest` |
