# Relatoría E3 · Mapa Multivariado y Sello TDL · Observatorio del Aguacate

---

## 1. ¿Qué nos propusimos?

Generar el **mapa completo** del observatorio integrando análisis estadístico multivariado (PCA y MANOVA sobre 8 variables y 11,426 observaciones), cerrar el ciclo de calidad demostrando que nuestro proceso cumple con los modelos MoProSoft y CMMI nivel 2, y obtener el Sello TDL con evidencia verificable en el repositorio. Además, automatizar la actualización semanal del tablero para que no requiera intervención humana.

---

## 2. ¿Qué hicimos?

**Semana del 23 al 26 de noviembre de 2026** (semana 4 del proyecto)

| Fecha | Actividad | Quién | Duración |
|---|---|---|---|
| 23/11 | Revisión de requisitos E3 del documento del proyecto integrador | Ambos | 1 h |
| 23/11 | Desarrollo del módulo `laboratorio/multivariado.py` (PCA, MANOVA, Mardia, biplot) | Aldo | 3 h |
| 24/11 | Instalación de scikit-learn y plotly; pruebas de ejecución del módulo | Aldo | 1 h |
| 24/11 | Redacción de `docs/E3/modelos-proceso-sello-tdl.md` (tabla comparativa normas) | Luis | 2 h |
| 25/11 | Integración de la sección multivariada en `laboratorio/tablero.py` | Aldo | 1.5 h |
| 25/11 | Redacción de `docs/E3/retrospectiva-psp.md` con datos reales E0–E3 | Luis | 1.5 h |
| 26/11 | Configuración del flujo `.github/workflows/actualizacion-automatica.yml` para actualización semanal desatendida | Aldo | 1 h |
| 26/11 | Actualización de `docs/E3/ENTREGA.md` con todos los entregables E3 | Ambos | 0.5 h |
| 26/11 | Ejecución del análisis multivariado (11,426 filas, 8 variables), revisión de resultados, commit y tag `e3` | Aldo | 1 h |

---

## 3. ¿Qué decidimos y por qué?

1. **`laboratorio/multivariado.py` en lugar de un Notebook**: Se prefirió un módulo Python importable para que el tablero pueda invocar los análisis programáticamente y la integración continua los ejecute automáticamente. Un Notebook requeriría intervención manual para correr en CI.

2. **Plotly para el biplot** (en lugar de Matplotlib/Seaborn): Plotly genera HTML interactivo que se puede incrustar directamente en el tablero sin servidor backend. El usuario puede hacer zoom y ver etiquetas de mercado sin necesidad de conocimientos técnicos.

3. **Test de Mardia implementado desde cero con SciPy** (en lugar de statsmodels `test_normality`): La función de statsmodels tenía una API inestable entre versiones. Implementar el test directamente con operaciones matriciales de NumPy garantiza reproducibilidad y portabilidad.

4. **Automatización GitHub Actions (lunes 14:00 UTC)**: Se eligió el lunes porque las centrales de abasto publican cotizaciones de la semana anterior los primeros días de la semana. El flujo ejecuta extracción, pipeline, pronóstico, análisis multivariado y tablero sin que el usuario toque la consola.

---

## 4. ¿Qué salió mal y cómo lo corregimos?

| Defecto | Fase de detección | Corrección |
|---|---|---|
| El import `from plotly...` en `tablero.py` rompía los tests unitarios existentes porque plotly no estaba en `requirements-e3.txt` | Pruebas | Se mantuvo la importación de plotly dentro del módulo `laboratorio/multivariado.py` y el tablero solo llama a ese módulo; se agregó plotly como dependencia opcional. |
| `tablero.py` tenía un import de módulo inexistente (`from src.transformadores.multivariado import...`) que quedó de una refactorización a mitad de sesión | Código | Se eliminó el import fantasma y se reemplazó por la función local `_seccion_multivariado()` que carga el JSON de resultados precomputados. |
| MANOVA de statsmodels generaba error al intentar parsear la tabla de resultados con columnas con nombres en español | Pruebas | Se usó búsqueda de subcadena (`str.contains("Wilks", case=False)`) en lugar de índice exacto para acceder a los estadísticos. |
| El Q-Q plot de Mahalanobis usaba `chi2.ppf` con `p=8` hardcodeado; cuando las variables disponibles variaban, el gráfico era incorrecto | Código (revisión) | Se parametrizó `p = len(vars_ok)` para usar el número real de variables disponibles en la ejecución. |

---

## 5. ¿Qué aprendimos de cada materia?

**Análisis Estadístico:** La estadística multivariada revela patrones invisibles en análisis univariados. El biplot demuestra que los precios en las centrales de abasto forman un "índice único" (PC1 carga igual en precio mínimo, máximo y frecuente), mientras que clima y tipo de cambio forman otro eje independiente (PC2). Esto tiene sentido económico: el precio del aguacate responde igual en sus tres medidas porque el mercado es homogéneo en cada semana, pero la presión de oferta (clima) y la presión de costos (dólar) son ortogonales entre sí.

**Calidad:** La retrospectiva PSP con datos reales (21.25 horas de registro en 4 entregas) demuestra que nuestra exactitud de estimación mejoró de +35% a +15% de error. Las revisiones de código cortas (< 15 min) no detectaron defectos de configuración que sí detectaron las pruebas automáticas: esto justifica las puertas de calidad automáticas (pandera + CI) como compensación a revisiones informales.

**Ingeniería de Datos:** La optimización del pipeline (limpieza 2.85× más rápida y 98 % menos almacenamiento con Parquet, re-medido el 2 dic; ver [optimización medida](E3/optimizacion-medida.md)) demuestra que el formato de serialización importa tanto como el algoritmo. La automatización GitHub Actions convierte el observatorio en un producto, no en un ejercicio: los datos se actualizan solos cada lunes sin que el usuario intervenga.

---

## 6. Evidencias

| Artefacto | Ruta en el repositorio |
|---|---|
| Módulo multivariado completo | [`laboratorio/multivariado.py`](../laboratorio/multivariado.py) |
| Resultados JSON (PCA, MANOVA, Mardia) | [`data/oro/multivariado/resultados_multivariados.json`](../data/oro/multivariado/resultados_multivariados.json) |
| Biplot PCA interactivo | [`data/oro/multivariado/biplot_pca.html`](../data/oro/multivariado/biplot_pca.html) |
| Q-Q Mahalanobis | [`data/oro/multivariado/qq_mahalanobis.html`](../data/oro/multivariado/qq_mahalanobis.html) |
| Sedimentación PCA | [`data/oro/multivariado/sedimentacion_pca.html`](../data/oro/multivariado/sedimentacion_pca.html) |
| Tablero con sección multivariada | [`data/oro/pronostico/tablero.html`](../data/oro/pronostico/tablero.html) · [GitHub Pages](https://aldosolorsano.github.io/laboratorio_datos_precio_aguacate/) |
| Modelos de proceso + Sello TDL | [`docs/E3/modelos-proceso-sello-tdl.md`](E3/modelos-proceso-sello-tdl.md) |
| Retrospectiva PSP E0–E3 | [`docs/E3/retrospectiva-psp.md`](E3/retrospectiva-psp.md) |
| Pipeline optimizado E3 | [`pipeline/e3.py`](../pipeline/e3.py) |
| Flujo de automatización semanal | [`.github/workflows/actualizacion-automatica.yml`](../.github/workflows/actualizacion-automatica.yml) |
| Dataset publicado CSV | [`data/curado/precios_aguacate_mexico.csv`](../data/curado/precios_aguacate_mexico.csv) |
| Dataset publicado Parquet | [`data/curado/precios_aguacate_mexico.parquet`](../data/curado/precios_aguacate_mexico.parquet) |
| Datasheet técnico | [`docs/E3/datasheet.md`](E3/datasheet.md) |

---

## 7. Sesiones #54–#55 (2 dic 2026): consolidación y pre-auditoría

| Actividad | Resultado | Evidencia |
|---|---|---|
| Saneamiento de CI | Las 6 últimas corridas de `CI · puertas de calidad` están en verde. El workflow `captura-e2` (Reddit sin credenciales) ya se había retirado. | [`d364510`](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate/commit/d364510) · [`a2b9b54`](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate/commit/a2b9b54) |
| Corrida local completa | `scripts/actualizar.sh --sin-captura` en 17.0 s, 30,020 filas, 8 en cuarentena. 53 de 53 pruebas pasan. `demo.py --sin-red` en 19 s. | [`docs/E3/optimizacion-medida.md`](E3/optimizacion-medida.md) |
| Ficha técnica por fuente + PII | Justificación, estructura, transformaciones, cobertura, límites de peticiones, robots.txt y términos de uso de cada fuente; tabla PII con el mecanismo aplicado | [`docs/E3/datasheet.md` §7–8](E3/datasheet.md) |
| Licencia visible | `LICENSE` (MIT, código) y `data/curado/LICENSE` (CC BY 4.0, dataset). El README ya las declaraba, pero los archivos no existían. | [`LICENSE`](../LICENSE) · [`data/curado/LICENSE`](../data/curado/LICENSE) |
| Optimización re-medida | Mediana de 4 corridas: limpieza 4.15 s → 1.45 s; fallos de Actions 56.0 % → 22.2 %; semanas continuas 28 → 160 | [`docs/E3/optimizacion-medida.md`](E3/optimizacion-medida.md) |
| Plan B y defensa | Respuesta al jurado, tabla de fallas con su acción y matriz de dominio cruzado | [`docs/E4/plan-b-y-defensa.md`](E4/plan-b-y-defensa.md) |

**Pre-auditoría (4 puntos) · hallazgos propios corregidos hoy:**
1. (a) Ficha y licencia: el README decía "Dataset CC BY 4.0 · Código MIT", pero no había archivo de licencia. **Corregido.** El datasheet no tenía límites por fuente ni una tabla PII explícita. **Corregido.**
2. (b) Tabla antes/después: `metricas_optimizacion.json` era del 26 nov (15,338 filas) y la relatoría decía "41 % más rápido", cifra que no coincidía con el JSON (49.2 %). **Re-medido** sobre 30,020 filas y cifras unificadas.
3. (c) Pipeline/Actions: CI en verde. Las capturas programadas de SNIIM aún pueden fallar por la paginación del sitio; el extractor falla en voz alta en vez de publicar datos parciales. Queda documentado en el Plan B.
4. (d) Relatoría E3: esta sección, con enlaces a commits.

**Pre-auditoría cruzada con otro equipo:** _(llenar en clase: equipo revisor, observaciones recibidas y commit de la corrección)_.

---

## Uso de IA generativa

Antigravity (Gemini) asistió en el diseño del módulo multivariado (implementación del test de Mardia desde cero, generación del biplot con Plotly), la integración de la sección en el tablero HTML, la redacción de la tabla comparativa de modelos de proceso y la retrospectiva PSP. Aldo revisó y validó los estadísticos contra los resultados del JSON, y Luis revisó la coherencia de los valores PSP con los registros reales de las hojas de tiempo.
