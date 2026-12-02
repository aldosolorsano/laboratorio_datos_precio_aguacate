# Relatoría final · Observatorio del Aguacate Hass (E0–E4)

**Equipo:** Aldo Israel Solórzano Sánchez · Elías Meléndez Guzmán · Luis Fernando Machuca Carrillo (equipo de tres, autorizado por los docentes)
**Periodo:** 2 de noviembre – 4 de diciembre de 2026 · **Repositorio:** <https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate>

## 1. ¿Qué nos propusimos?

Construir un observatorio que responda, con evidencia, **cuándo y a dónde conviene vender o comprar aguacate Hass** en las centrales de abasto de México, y certificar que sus cifras son confiables. Metas medibles: captura automática con disponibilidad ≥ 95 %, serie de ≥ 36 periodos, pronóstico elegido por su error, mapa multivariado y los seis criterios del Sello TDL.

## 2. ¿Qué hicimos? (cronología)

| Etapa | Fechas | Qué se hizo | Responsable principal | Evidencia |
|---|---|---|---|---|
| E0 · Arranque | 2–9 nov | Entrevista con el Ing. Salvador Mendoza (empacadora, Cd. Guzmán y Tancítaro); tres preguntas analíticas; plan de recopilación con análisis de robots.txt; extractores de SNIIM, Banxico y Open-Meteo; captura diaria en Actions desde el 9 de noviembre | Luis (propuesta, entrevista, marco legal) · Aldo (extractores) | [`docs/E0/`](E0/), etiqueta `e0` |
| E1 · Datos de confianza | 9–13 nov | Pipeline bronce → plata → oro con la puerta pandera y cuarentena; perfil de atípicos; cuatro modelos de pronóstico; plan SQA | Aldo (pipeline, con apoyo de Codex) | [`docs/E1/`](E1/), [relatoría E1](relatoria-E1.md) |
| E2 · Experimento y auditoría | 17–23 nov | Reddit con OAuth 2.0 (sin captura verificable) y sustitución por Mastodon; linaje SHA-256; declaración de ética. **No se hicieron** el experimento factorial, las evaluaciones ISO ni la auditoría cruzada | Aldo · Elías (corrección de la validación de Reddit, PR #2) | [`docs/E2/`](E2/), [relatoría E2](relatoria-E2.md) |
| E3 · Mapa y sello | 23–30 nov | PCA, MANOVA y Mardia; optimización y dataset CC BY 4.0; MoProSoft, CMMI y PSP; automatización semanal | Aldo (código) · Luis (modelos de proceso y PSP) | [`docs/E3/`](E3/), [relatoría E3](relatoria-E3.md) |
| E4 · Revisión y cierre | 1–4 dic | Revisión interna contra el documento del proyecto (19 hallazgos); recaptura de la historia del SNIIM (de 28 a 160 semanas); corrección de pronóstico, multivariado y puerta E3; experimento factorial; estacionalidad; ISO 25010/25012; 53 pruebas (74 %); tablero rehecho; demo en vivo; reportes finales | Luis (Quality Lead de E4) | [`docs/E4/`](E4/), [revisión interna](E4/revision-interna.md) |

Tiempo registrado en PSP: ver [`calidad/`](../calidad/) y la [retrospectiva PSP](E3/retrospectiva-psp.md).

## 3. ¿Qué decidimos y por qué?

1. **SNIIM como fuente principal en lugar de INEGI** (E0). El INPC de INEGI es mensual y al consumidor; el SNIIM es diario, mayorista y por central. Alternativa descartada: usar INEGI para el pronóstico.
2. **Solo se admiten consultas del SNIIM con todas sus páginas verificadas** (E1). Una respuesta truncada contaminaría la serie. Esta decisión hizo visibles los huecos que en E4 se cerraron con la recaptura.
3. **Mastodon en lugar de Reddit** (E2). Reddit no produjo una captura verificable y Mastodon ofrece una API pública oficial. Se conservan solo conteos.
4. **En E4, publicar el Sello en 4 de 6 en vez de 6 de 6.** Al medir descubrimos que el 6 de 6 declarado en E3 no tenía evidencia. Alternativa descartada: dejar las cifras declaradas.
5. **Unidad de análisis multivariada = central de abasto** (E4), como planteaba la pregunta de E0. Alternativa descartada: PCA por cotización con clima y redes imputados con la mediana.

## 4. ¿Qué salió mal y cómo lo corregimos?

| Defecto | Registro | Corrección |
|---|---|---|
| Ventanas del SNIIM incompletas de noviembre a abril: la serie continua era de 28 semanas (< 36) | Luis D06 · H-07 | Espera de paginación tolerante a la recarga y recaptura con ventanas de 10 días: 160 semanas |
| Diagnóstico de residuos fijo en `True` y p-valores de 0.50 inventados | Luis D05 · H-06 | Ljung-Box calculado; `null` si no se puede calcular |
| Tablero y Sello con cifras escritas a mano (cobertura, completitud, auditoría) | Luis D11 · H-01/02/03 | Tablero y Sello calculados por `tools/calidad.py` |
| Workflow semanal con YAML inválido: nunca corrió y Pages daba 404 | Luis D12 · H-08 | Workflow reescrito y validado |
| Experimento, ISO y auditoría de E2 no entregados | H-04, H-05, H-01 | Experimento e ISO hechos en E4; la auditoría no se puede reconstruir y se declara |
| Bootstrap no reproducible | Luis D09 · H-15 | Semilla global; 8/8 artefactos idénticos en un clon limpio |
| Defectos de E0–E3 | Registros de Aldo y Luis | Ver [`calidad/`](../calidad/) y las relatorías de etapa |

## 5. ¿Qué aprendimos de cada materia? (reflexiones individuales)

### Aldo Israel Solórzano Sánchez (Data Engineer)
- **Ingeniería de Datos:** construir un pipeline real implica enfrentar sitios con *ViewState* dinámico (SNIIM), límites de APIs (Reddit respondió HTTP 403 y migramos a Mastodon) y optimizar la memoria con `float32`, `category` y Parquet.
- **Análisis Estadístico:** integrar los modelos econométricos y multivariados en código reproducible permite que el tablero se actualice cada semana sin cálculos manuales.
- **Calidad en SI:** GitHub Actions, pandera y las pruebas automáticas no son burocracia: son la red de seguridad que evita publicar datos corruptos cuando una fuente externa cambia.

### Elías Meléndez Guzmán
> *Pendiente: la redacta Elías con sus propias palabras.* Una reflexión por materia (Ingeniería de Datos, Análisis Estadístico y Calidad), cada una con un ejemplo concreto de su trabajo en el proyecto (por ejemplo, la corrección de la validación de Reddit en el PR #2).

### Luis Fernando Machuca Carrillo (Data Statistician · Quality Lead de E4)
> *Borrador para que Luis lo revise y ajuste con sus palabras.*
- **Ingeniería de Datos:** pensé que los huecos de la serie eran un problema del SNIIM. Al revisar el extractor encontré que el botón "Siguiente" recarga la página completa y que nuestro código perdía la página 2. Corregirlo convirtió 28 semanas en 160, y eso cambió todo lo demás: con datos completos el pronóstico cumple la regla de 36 periodos y apareció el ciclo anual. Aprendí que antes de culpar a la fuente hay que verificar el extractor.
- **Análisis Estadístico:** el resultado que más me enseñó fue uno negativo. En Felipe Ángeles ningún modelo supera a "repetir el último precio", y en el experimento paralelizar empeoró el tiempo con lxml. También entendí por qué no basta un MANOVA cuando Mardia rechaza la normalidad: lo confirmamos con permutaciones de mercados completos, que no dependen de ese supuesto.
- **Calidad en SI:** como Quality Lead de E4 medí lo que se había declarado. La cobertura era 19 %, no ≥ 60 %, y la auditoría cruzada no existía. Aprendí que un control que no puede fallar (`diagnostico = True`) no controla nada, y que publicar un Sello de 4 de 6 con evidencia vale más que un 6 de 6 sin ella.

## 6. Evidencias

- Revisión interna y acciones correctivas: [`docs/E4/revision-interna.md`](E4/revision-interna.md)
- Reporte técnico final: [`docs/E4/reporte-tecnico-final.md`](E4/reporte-tecnico-final.md) · reporte de inteligencia: [`docs/E4/reporte-inteligencia.md`](E4/reporte-inteligencia.md)
- Evidencia medida: [`calidad/evaluacion-calidad.json`](../calidad/evaluacion-calidad.json), [`calidad/cobertura.json`](../calidad/cobertura.json), [`calidad/disponibilidad.json`](../calidad/disponibilidad.json), [`calidad/reproducibilidad.json`](../calidad/reproducibilidad.json), [`calidad/gitleaks.json`](../calidad/gitleaks.json)
- Historial: etiquetas `e0`–`e4` y los commits de la rama `e4/mejoras-luis`

## Uso de IA generativa

- **E1:** Codex apoyó la revisión del repositorio, el pipeline, las pruebas y la redacción (aparece como autor de 5 commits).
- **E3:** Antigravity apoyó extracción, vectorización, visualizaciones, pruebas y redacción técnica.
- **E4:** Claude (Anthropic) apoyó la revisión contra el documento del proyecto, la corrección del extractor, del pronóstico y del multivariado, el experimento, las pruebas, las herramientas de calidad, el tablero y la redacción de los documentos.

En todos los casos el equipo ejecutó, verificó y es responsable de cada resultado. Lo que no podamos explicar en la defensa no cuenta.
