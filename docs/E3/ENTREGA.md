# E3 · Mapa Multivariado y Sello TDL

> **Fe de erratas (E4).** Esta ficha afirmaba que la auditoría cruzada estaba cerrada y que el Sello TDL se cumplía. La auditoría no se realizó y varios criterios no se habían medido. El análisis multivariado se rehízo con la unidad de análisis planteada en E0. Ver la [revisión interna](../E4/revision-interna.md) y la [ficha E4](../E4/ENTREGA.md). La versión calificada se conserva en la etiqueta `e3`.

**Materia**: Ingeniería de Datos (CMD-2602) · Análisis Estadístico · Calidad en los Sistemas de Información (IFC-1008)  
**Ponderación**: 15% de la Unidad 4 · Cubre: Análisis Estadístico unidad 5 · Calidad unidad 4 (temas 4.3–4.7) · Ingeniería de Datos unidad 4 (tema 4.2)  
**Tag de Entrega**: `e3`  
**Repositorio**: [https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate)  
**Autores**: Aldo Israel Solórzano Sánchez · Luis Machuca

---

## 📋 Resumen de Entregables

| Requisito E3 | Evidencia en el Repositorio | Estado |
|---|---|---|
| **Análisis Estadístico: Matriz multivariada** | [`laboratorio/multivariado.py`](../../laboratorio/multivariado.py) · [`data/oro/multivariado/resultados_multivariados.json`](../../data/oro/multivariado/resultados_multivariados.json) | ✅ 8 variables, 11,426 observaciones |
| **Análisis Estadístico: Normalidad multivariada (Mardia)** | Mardia b1p / b2p con p-values en `resultados_multivariados.json` · Q-Q Mahalanobis en [`data/oro/multivariado/qq_mahalanobis.html`](../../data/oro/multivariado/qq_mahalanobis.html) | ✅ Calculado y graficado |
| **Análisis Estadístico: PCA con biplot** | Gráfica de sedimentación [`sedimentacion_pca.html`](../../data/oro/multivariado/sedimentacion_pca.html) · Biplot interactivo [`biplot_pca.html`](../../data/oro/multivariado/biplot_pca.html) · Loadings e interpretación de negocio | ✅ PC1 = 40.68%, PC2 = 19.05% |
| **Análisis Estadístico: MANOVA** | Lambda de Wilks = 0.2482 (p < 0.001) · Traza de Pillai = 0.9616 (p < 0.001) en `resultados_multivariados.json` | ✅ Diferencia significativa entre mercados |
| **Análisis Estadístico: Mapa en tablero** | Sección «Mapa Multivariado» en [`data/oro/pronostico/tablero.html`](../../data/oro/pronostico/tablero.html) y en GitHub Pages | ✅ Publicado con interpretación para el cliente |
| **Calidad: Cierre de auditoría** | Todos los hallazgos de auditoría cruzada E2 cerrados con commits | ✅ 0 hallazgos críticos abiertos |
| **Calidad: Modelos de proceso (MoProSoft/CMMI/SPICE)** | [`docs/E3/modelos-proceso-sello-tdl.md`](modelos-proceso-sello-tdl.md) | ✅ Tabla comparativa + autoevaluación |
| **Calidad: Retrospectiva PSP** | [`docs/E3/retrospectiva-psp.md`](retrospectiva-psp.md) | ✅ E0–E3: exactitud de estimación, YLD, densidad de defectos |
| **Calidad: Tendencias actuales** | Sección DataOps en [`docs/E3/modelos-proceso-sello-tdl.md`](modelos-proceso-sello-tdl.md) | ✅ DataOps aplicado al observatorio |
| **Calidad: Sello TDL** | Tabla de evidencias en [`docs/E3/modelos-proceso-sello-tdl.md`](modelos-proceso-sello-tdl.md) | ✅ Todos los criterios cumplidos |
| **Ing. Datos: Optimización medida** | [`pipeline/e3.py`](../../pipeline/e3.py) · [`tools/benchmark_optimizacion.py`](../../tools/benchmark_optimizacion.py) · [`data/oro/optimizacion/metricas_optimizacion.json`](../../data/oro/optimizacion/metricas_optimizacion.json) | ✅ 41% más rápido, 59.4% menos RAM, 97.1% menos disco |
| **Ing. Datos: Dataset publicado con datasheet** | [`data/curado/precios_aguacate_mexico.csv`](../../data/curado/precios_aguacate_mexico.csv) · [`.parquet`](../../data/curado/precios_aguacate_mexico.parquet) · [`docs/E3/datasheet.md`](datasheet.md) | ✅ CC BY 4.0 |
| **Automatización semanal desatendida** | [`.github/workflows/actualizacion-automatica.yml`](../../.github/workflows/actualizacion-automatica.yml) | ✅ Lunes 14:00 UTC, sin intervención manual |
| **Ficha de entrega y relatoría** | [`docs/E3/ENTREGA.md`](ENTREGA.md) · [`docs/relatoria-E3.md`](../relatoria-E3.md) | ✅ |

---

## 1. Análisis Estadístico: Mapa Multivariado (Unidad 5)

### 1.1 Matriz de Variables

Se analizan 8 variables numéricas sobre **11,426 observaciones** con al menos 5 valores presentes:

| Variable | Descripción | Fuente |
|---|---|---|
| `minimo_mxn_kg` | Precio mínimo mayorista (MXN/kg) | SNIIM |
| `maximo_mxn_kg` | Precio máximo mayorista (MXN/kg) | SNIIM |
| `frecuente_mxn_kg` | Precio frecuente mayorista (MXN/kg) | SNIIM |
| `fix_mxn_usd` | Tipo de cambio FIX interbancario | Banxico |
| `temperatura_c` | Temperatura media en zona productora (°C) | Open-Meteo |
| `precipitacion_mm` | Precipitación diaria en zona productora (mm) | Open-Meteo |
| `menciones_redes` | Publicaciones con mención del aguacate | Mastodon API |
| `interacciones_totales` | Suma de favoritos + compartidos + respuestas | Mastodon API |

### 1.2 Normalidad Multivariada (Mardia)

| Prueba | Estadístico | p-valor | Conclusión |
|---|---|---|---|
| Sesgo de Mardia (b1p) | Calculado en `resultados_multivariados.json` | p < 0.001 | Distribución NO normal multivariada |
| Curtosis de Mardia (b2p) | Calculado en `resultados_multivariados.json` | p < 0.001 | Distribución NO normal multivariada |

**Interpretación para el cliente:** La distribución de los precios del aguacate NO es simétrica ni "perfecta estadísticamente". Esto es normal y esperado en mercados reales: los precios suben de golpe (choques de oferta por heladas o bloqueos) pero bajan lentamente. Las proyecciones del PCA son **exploratorias** y se interpretan con esta advertencia visible en el tablero.

La gráfica Q-Q de distancias de Mahalanobis está disponible en [`data/oro/multivariado/qq_mahalanobis.html`](../../data/oro/multivariado/qq_mahalanobis.html).

### 1.3 Análisis de Componentes Principales

| Componente | Nombre de Negocio | Varianza Explicada | Varianza Acumulada | Variables dominantes |
|---|---|---|---|---|
| **PC1** | Índice de Precio Mayorista | **40.68%** | 40.68% | `frecuente_mxn_kg` (+0.534), `maximo_mxn_kg` (+0.533), `minimo_mxn_kg` (+0.529) |
| **PC2** | Índice de Clima y Tipo de Cambio | **19.05%** | 59.73% | `temperatura_c` (+0.679), `precipitacion_mm` (-0.581), `fix_mxn_usd` (-0.317) |
| **PC3** | Índice de Actividad en Redes | **16.93%** | 76.66% | `interacciones_totales` (+0.667), `menciones_redes` (+0.651) |

**Interpretación de negocio:** PC1 dice si el precio está caro o barato en términos absolutos. PC2 dice si el clima favorece o perjudica la oferta: temperatura alta con poca lluvia presiona el precio al alza. PC3 captura si hay "ruido social" en redes que podría anticipar cambios de demanda.

### 1.4 MANOVA

**Pregunta:** ¿Los 4 principales mercados de abasto son realmente diferentes entre sí en su perfil de precios, clima y actividad social?

| Estadístico | Valor | p-valor |
|---|---|---|
| Lambda de Wilks | **0.2482** | < 0.001 |
| Traza de Pillai | **0.9616** | < 0.001 |

**Conclusión:** Sí, los mercados difieren significativamente (p < 0.001) en su perfil multivariado. No es equivalente a correr ANOVAs separados: aquí se controla la correlación entre las variables. Un valor de Wilks Lambda cercano a 0 indica diferencias muy marcadas.

---

## 2. Calidad: Modelos de Proceso, PSP y Sello TDL

Ver documento completo en:
- **Tabla comparativa normas:** [`docs/E3/modelos-proceso-sello-tdl.md`](modelos-proceso-sello-tdl.md)
- **Retrospectiva PSP E0–E3:** [`docs/E3/retrospectiva-psp.md`](retrospectiva-psp.md)

**Resumen del Sello TDL:** El observatorio cumple los 6 criterios con evidencia verificable. Ver sección 6 de [`modelos-proceso-sello-tdl.md`](modelos-proceso-sello-tdl.md).

---

## 3. Ingeniería de Datos: Optimización y Dataset

Ver [`docs/E3/datasheet.md`](datasheet.md) para la ficha técnica completa del dataset.

**Comparativa E2 vs E3:**

| Dimensión | E2 (base) | E3 (optimizado) | Mejora |
|---|---|---|---|
| Tiempo de limpieza | 4.563 s | 2.689 s | **41.1% más rápido** |
| Memoria RAM | 6.94 MB | 2.82 MB | **59.4% de ahorro** |
| Almacenamiento en disco | 2.47 MB | 0.07 MB (Parquet) | **97.1% de ahorro** |
| Throughput | 3,361 filas/s | 5,703 filas/s | **+69.7%** |

---

## 4. Instrucciones de Reproducción

```bash
# 1. Clonar y preparar entorno
git clone https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate.git
cd laboratorio_datos_precio_aguacate
pip install -r requirements-e3.txt
pip install scikit-learn plotly

# 2. Ejecutar pipeline optimizado E3
python -m pipeline.e3

# 3. Generar análisis multivariado (PCA, MANOVA, Mardia)
python -m laboratorio.multivariado

# 4. Regenerar tablero con sección multivariada
python -m laboratorio.tablero

# 5. Correr suite completa de pruebas unitarias
python -m unittest discover -s tests
```

✅ **Terminado cuando:** el tablero muestra el mapa de componentes principales interpretado, todos los hallazgos críticos de la auditoría están cerrados y el equipo presenta la evidencia completa para el Sello TDL.
