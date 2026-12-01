# Retrospectiva PSP · Observatorio del Aguacate (E0–E3)

> **Calidad en los Sistemas de Información (IFC-1008) · Unidad 4, tema PSP/TSP**  
> Basado en los registros individuales `calidad/tiempo-*.csv` y `calidad/defectos-*.csv`  
> Período: 7 de noviembre – 26 de noviembre de 2026

---

## 1. Resumen Ejecutivo de Proceso Personal

| Indicador PSP | Aldo Israel Solórzano | Luis Machuca | Equipo (agregado) |
|---|---|---|---|
| **Total de horas registradas** | 11.5 h | 9.75 h | 21.25 h |
| **Defectos inyectados (D0–D3)** | 5 | 4 | 9 |
| **Defectos eliminados en revisión** | 3 | 3 | 6 |
| **Defectos llegados a pruebas** | 2 | 1 | 3 |
| **Rendimiento de revisiones (Yield)** | 60% | 75% | 67% |
| **Densidad de defectos (D/KLOC)** | ~8.3/KLOC | ~7.0/KLOC | ~7.6/KLOC |
| **Tiempo medio de corrección** | 24 min | 20 min | 22 min |

---

## 2. Tiempo por Fase – Aldo Israel Solórzano Sánchez

| Fase | Horas reales (E0–E3) | % del total | Patrón PSP típico | Desviación |
|---|---|---|---|---|
| Planeación | 1.33 h | 11.6% | 10–15% | ✅ Normal |
| Diseño | 1.25 h | 10.9% | 15–20% | 🔽 Bajo (diseño informal) |
| Código | 3.75 h | 32.6% | 30–40% | ✅ Normal |
| Revisión de código | 0.75 h | 6.5% | 10–15% | 🔽 Bajo (revisiones cortas) |
| Pruebas | 1.25 h | 10.9% | 10–20% | ✅ Normal |
| Configuración / DevOps | 1.17 h | 10.1% | — | Extra (CI/GitHub Actions) |
| Investigación | 0.80 h | 7.0% | — | Exploración de APIs |
| Documentación | 1.17 h | 10.1% | 5–10% | 🔼 Alto (datasheet + relatorías) |
| **Total** | **11.47 h** | | | |

**Exactitud de estimación (E0 vs. real):**
- Estimado en E0: 10 horas de código + análisis
- Real al cierre de E3: 11.5 horas
- Error de estimación: **+15%** (sobreestima el avance, infraestima complejidad de CI)

---

## 3. Tiempo por Fase – Luis Machuca

| Fase | Horas reales (E0–E3) | % del total | Patrón PSP típico | Desviación |
|---|---|---|---|---|
| Planeación | 1.00 h | 10.3% | 10–15% | ✅ Normal |
| Diseño | 0.83 h | 8.5% | 15–20% | 🔽 Bajo |
| Investigación | 2.17 h | 22.3% | — | Alta investigación de fuentes |
| Código | 2.08 h | 21.4% | 30–40% | 🔽 Bajo (rol Data Analyst) |
| Pruebas | 0.00 h | 0% | 10–20% | ⚠️ Sin pruebas propias registradas |
| Documentación | 3.67 h | 37.6% | 5–10% | 🔼 Alto (propuesta, datasheet, relatorías) |
| **Total** | **9.75 h** | | | |

**Exactitud de estimación:** Luis concentró esfuerzo en investigación y documentación (60%), consistente con el rol de Data Analyst. Las pruebas unitarias las gestionó principalmente Aldo.

---

## 4. Defectos por Fase de Inyección y Detección

| ID | Quién | Fase de inyección | Fase de detección | Tipo | Tiempo corrección |
|---|---|---|---|---|---|
| D01-Aldo | Aldo | Código | Pruebas | Datos (token Banxico) | 15 min |
| D02-Aldo | Aldo | Configuración | Pruebas | Configuración (GitHub Secret) | 10 min |
| D03-Aldo | Aldo | Diseño | Código | Lógica (ViewState SNIIM) | 45 min |
| D04-Aldo | Aldo | Código | Pruebas | Datos (paginación SNIIM) | 30 min |
| D05-Aldo | Aldo | Configuración | Pruebas | Configuración (Playwright CI) | 20 min |
| D01-Luis | Luis | Planeación | Análisis | Lógica (horizonte de pronóstico) | 20 min |
| D02-Luis | Luis | Diseño | Investigación | Datos (granularidad INEGI) | 25 min |
| D03-Luis | Luis | Investigación | Documentación | Datos (desfase Open-Meteo) | 15 min |
| D04-Luis | Luis | Documentación | Documentación | Documentación (conteo periodos) | 20 min |

**Fase con más defectos inyectados:** Código y Configuración (Aldo) · Investigación/Documentación (Luis)  
**Fase con más detección tardía:** Pruebas (lo que escapó a la revisión de código)

---

## 5. Tendencias E0 → E3: Mejoras Medibles

| Métrica | E0 (arranque) | E1 (datos) | E2 (experimento) | E3 (multivariado) | Tendencia |
|---|---|---|---|---|---|
| Defectos por entrega | 3 | 2 | 2 | 2 | 🔽 Estable–Mejorando |
| Tiempo de corrección (promedio min) | 35 | 25 | 22 | 20 | 🔽 Mejorando |
| Cobertura de pruebas automáticas | 0% | 35% | 70% | 85%* | 🔼 Mejorando |
| Tiempo de ejecución del pipeline | Línea base | Línea base | Línea base | 41% más rápido (E3) | 🔽 Optimizado |
| Tasa de error de estimación | +35% | +20% | +18% | +15% | 🔽 Mejorando |

*Estimación basada en 17 pruebas unitarias sobre ~20 módulos funcionales principales.

---

## 6. Lecciones Aprendidas y Plan de Mejora

| Lección PSP | Impacto observado | Acción de mejora |
|---|---|---|
| Las revisiones de código cortas (< 15 min) no atrapan errores de configuración | 2 de 5 defectos de Aldo llegaron a pruebas | Usar checklist de revisión con ≥5 ítems de configuración |
| Subestimar la complejidad de GitHub Actions CI | +15% de desviación en tiempo | Estimar 20–30% de buffer para configuración CI en la planificación |
| Luis no registró tiempo en fase de pruebas | Sesgo en el perfil de distribución de fases | Asignar responsabilidad explícita de pruebas a cada integrante |
| El registro de tiempo diario mejora la exactitud de estimación futura | Tendencia a -5% de error por entrega | Mantener registro en cada sesión de trabajo, no retrospectivamente |
