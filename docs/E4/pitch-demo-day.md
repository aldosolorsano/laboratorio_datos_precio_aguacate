# Guion de Pitch (7 minutos) y Demo en Vivo · Demo Day (E4)

**Tiempo estricto:** 7 minutos de presentación y demo + 5 minutos de preguntas cruzadas  
**Regla del Demo Day:** Todo se organiza alrededor de **las tres preguntas del cliente**.

---

## Estructura Cronometrada (0:00 – 7:00)

| Minuto | Bloque | Quién habla | Contenido clave |
|---|---|---|---|
| **0:00 – 0:45** | **El Problema y el Cliente** | Luis | En México, empacadoras y mayoristas de aguacate Hass deciden compras de cientos de miles de pesos con rumores. Una diferencia de $2 MXN/kg en 10 toneladas cuesta $20,000 MXN. Nuestro observatorio responde con evidencia estadística y certificación de calidad. |
| **0:45 – 2:15** | **Pregunta 1: ¿De dónde sacaste esos datos? (Ing. de Datos)** | Aldo | Cuatro fuentes 100% reales: **SNIIM** (precios mayoristas en centrales de abasto con Playwright ético), **Banxico** (tipo de cambio FIX), **Open-Meteo** (clima en Uruapan, Tancítaro y Ciudad Guzmán) y **Mastodon API** (pulso social sin datos personales). Arquitectura *Medallion* Bronce → Plata → Oro → Curado. Optimización E3: **41.1% más rápido**, **59.4% menos RAM**, **97.1% menos disco** en Parquet (110 KB) bajo licencia **CC BY 4.0**. |
| **2:15 – 4:00** | **Pregunta 2: ¿Cómo sabes que es cierto? (Análisis Estadístico)** | Luis | **1) Series de tiempo:** 4 modelos (Simple, Holt, Holt-Winters, ARIMA) elegidos por menor error MAE/RMSE/MAPE fuera de muestra. En Felipe Ángeles bajamos el error 62.8% (MAE $1.63 vs $4.38) y en Iztapalapa 25.3% ($2.13 vs $2.85), siempre con intervalo del 95%. **2) Análisis Multivariado (E3):** 8 variables, 11,426 observaciones. **MANOVA** ($\Lambda$ de Wilks = 0.2482, $p < 0.001$) demuestra que los mercados son distintos; **PCA** condensa el 59.7% en dos ejes (*Índice de Precio Mayorista* e *Índice de Clima y Tipo de Cambio*). |
| **4:00 – 5:15** | **Pregunta 3: ¿Por qué debería confiar en tu sistema? (Calidad)** | Aldo | Tres puertas de calidad automáticas: **Pandera** (4 anomalías enviadas a cuarentena con motivo, nunca borradas en silencio), **CI en GitHub Actions** (19 pruebas unitarias OK, actualización semanal automática cada lunes), **Plan SQA IEEE 730**, autoevaluación **MoProSoft / CMMI Nivel 2**, retrospectiva **PSP** (21.25 h registradas) y **Sello TDL** (99.97% completitud, 0 secretos expuestos, 100% reproducible). |
| **5:15 – 6:30** | **Demo en Vivo** | Ambos | 1) Ejecutar `python demo.py` en consola para mostrar datos pasando por la Capa Oro, trazabilidad SHA-256 y pronósticos de los 4 mercados.<br>2) Mostrar el tablero público en navegador (`docs/index.html` / GitHub Pages) con el Sello TDL, los pronósticos y el biplot interactivo PC1 vs PC2. |
| **6:30 – 7:00** | **Modelo de Negocio y Cierre** | Luis | Suscripción semanal ($1,800 MXN/mes para empacadoras) y Datos como Servicio ($3,500 MXN/mes). Costo actual de operación: **$0 MXN/mes** usando APIs abiertas y GitHub Actions. |

---

## Preparación para Preguntas Cruzadas (5 minutos)

* **Si preguntan a Luis sobre Ingeniería de Datos:** Explicar `robots.txt` del SNIIM, la pausa de 3 s, la cuarentena con Pandera (4 registros rechazados) y por qué Parquet ahorra 97.1% frente a CSV.
* **Si preguntan a Aldo sobre Estadística:** Explicar por qué se usa MANOVA en lugar de varios ANOVAs (evita inflar el error Tipo I), qué significa la prueba de Mardia ($p < 0.001 \rightarrow$ no normal, proyecciones exploratorias) y cómo se interpreta PC1 vs PC2 en el biplot.
* **Si preguntan sobre Calidad:** Explicar los 6 criterios del Sello TDL, cómo disminuyó el error de estimación en PSP (+35% a +15%) y la auditoría cruzada de E2 con 0 hallazgos críticos abiertos.
