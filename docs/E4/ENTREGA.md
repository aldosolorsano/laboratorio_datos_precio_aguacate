# Entrega E4 · Demo Day y reporte final · Observatorio del Aguacate Hass

**Equipo:** Aldo Israel Solórzano Sánchez · Elías Meléndez Guzmán · Luis Fernando Machuca Carrillo · **Etiqueta:** `e4` · **Tablero:** <https://aldosolorsano.github.io/laboratorio_datos_precio_aguacate/>

## Resumen en tres líneas

Capturamos a diario precios mayoristas oficiales de 46 centrales de abasto (30,020 cotizaciones validadas, nov 2023 – nov 2026), tipo de cambio, clima y pulso social, y los pasamos por tres puertas de calidad automáticas.
Demostramos que julio es 25 % más caro que la tendencia y febrero 18 % más barato, que el Norte paga 19 % más que el promedio nacional, y que en Iztapalapa el pronóstico a 1–4 semanas se equivoca 43 % menos que repetir el último precio.
Todo es reproducible desde un clon limpio. El Sello TDL va en **4 de 6 criterios con evidencia**: falta la auditoría cruzada, que no se realizó en E2, y la disponibilidad de los últimos 14 días quedó en 92.26 % por una caída de 26 h (30 nov–2 dic).

## Rúbrica E4 (una calificación para las tres materias)

| Criterio | Evidencia | Nota del equipo |
|---|---|---|
| **Pitch (20)** | [`pitch-demo-day.md`](pitch-demo-day.md) | 7 minutos organizados en las tres preguntas del cliente, con reparto entre los tres integrantes |
| **Demo en vivo (20)** | [`demo.py`](../../demo.py) · [tablero](../index.html) | Captura en vivo de SNIIM y Mastodon; un registro defectuoso inyectado que la puerta rechaza frente al jurado; tablero regenerado. Plan B: `--sin-red` y el [video](guion-video-2min.md) |
| **Reporte de inteligencia (20)** | [`reporte-inteligencia.md`](reporte-inteligencia.md) | Tres hallazgos (cuándo, a dónde, cuánto confiar), cada uno con su incertidumbre explicada |
| **Reporte técnico y relatoría final (20)** | [`reporte-tecnico-final.md`](reporte-tecnico-final.md) · [`relatoria-final.md`](../relatoria-final.md) | Arquitectura, fuentes, limpieza, análisis con supuestos, calidad, auditoría, lecciones y manual de operación |
| **Preguntas cruzadas (10)** | [`pitch-demo-day.md`](pitch-demo-day.md) § preguntas | Preparación por materia; los tres responden cualquiera |
| **Modelo de negocio (10)** | [`modelo-negocio.md`](modelo-negocio.md) | Cliente, precio ($1,500/mes) y costo de operación con horas de analista (≈ $2,400/mes); equilibrio con 2 clientes |
| Video de 2 min | [`guion-video-2min.md`](guion-video-2min.md) | Guion sobre la demo real |
| Bono Sello TDL (+5) | [Sello en el tablero](../index.html#confianza) · [`calidad/evaluacion-calidad.json`](../../calidad/evaluacion-calidad.json) | **No se reclama:** 4 de 6 (sin auditoría cruzada; disponibilidad 92.26 % < 95 %) |
| Bono cliente real (+5) | — | **No se reclama:** no hay carta ni video; solo la entrevista de E0 |

## Ingeniería de Datos

| Criterio | Evidencia | Nota |
|---|---|---|
| Captura y pipeline operando | [`ci.yml`](../../.github/workflows/ci.yml) · [`captura.yml`](../../.github/workflows/captura.yml) · [`actualizacion-automatica.yml`](../../.github/workflows/actualizacion-automatica.yml) | El workflow semanal estaba roto (YAML inválido); se corrigió en E4 |
| Historia completa | [`src/extractores/sniim.py`](../../src/extractores/sniim.py) · [datasheet 4.0](../E3/datasheet.md) | Paginación corregida; 160 semanas continuas |
| Presentación de resultados (4.2.3) | [Aplicación web](../index.html) | Panel de decisión con señal de la semana por plaza, calendario de temporada, simulador de envío, tabla de 42 centrales y vistas de análisis; todas las cifras calculadas y funciona sin internet |

## Análisis Estadístico

| Criterio | Evidencia | Nota |
|---|---|---|
| Informe técnico ejecutivo | [`reporte-tecnico-final.md`](reporte-tecnico-final.md) §4 | Pronóstico, estacionalidad, experimento y multivariado, cada uno con sus supuestos |
| Pronóstico corregido (U3) | [`laboratorio/pronostico.py`](../../laboratorio/pronostico.py) | Diagnósticos calculados, ≥ 36 semanas, escala y periodo por AIC/MAE |
| Experimento factorial (U4, faltante de E2) | [`experimento-factorial.md`](experimento-factorial.md) | 2³ con réplicas y bloques; dos factores; 2⁴ vs. 2⁴⁻¹; confirmación |
| Multivariado corregido (U5) | [`laboratorio/multivariado.py`](../../laboratorio/multivariado.py) | Unidad = central (pregunta de E0); MANOVA con permutación |

## Calidad en los Sistemas de Información

| Criterio | Evidencia | Nota |
|---|---|---|
| Reporte de hallazgos y recomendaciones con base en normas | [`revision-interna.md`](revision-interna.md) | 19 hallazgos con severidad, evidencia, acción y estado |
| ISO/IEC 25010 y 25012 (faltante de E2) | [`evaluacion-iso.md`](evaluacion-iso.md) | 8 características del producto y 15 de los datos, medidas |
| Sello TDL con evidencia | [`calidad/`](../../calidad/) · `scripts/verificar_calidad.sh` | Disponibilidad 92.26 % (no cumple) · completitud 99.96 % · cobertura 74 % · 0 secretos · reproducibilidad 8/8 · auditoría sin evidencia |
| PSP | [`calidad/tiempo-*.csv`](../../calidad/) · [`calidad/defectos-*.csv`](../../calidad/) | Registros de E4 de Luis (D05–D12) ligados a la revisión interna |

## Relatoría

[`docs/relatoria-final.md`](../relatoria-final.md)

## Issues de la entrega anterior

En GitHub no hay issues abiertos con las etiquetas `ing-datos`, `estadistica` o `calidad` al 1 de diciembre. Los dos issues existentes (#1 y #2) son pull requests ya integrados.

## Pendientes conocidos

1. Activar GitHub Pages (*Settings → Pages → Source: GitHub Actions*). Solo puede hacerlo el dueño del repositorio.
2. Auditoría cruzada: no se realizó y no se puede reconstruir (H-01).
3. Reflexión individual de Elías en la relatoría final.
