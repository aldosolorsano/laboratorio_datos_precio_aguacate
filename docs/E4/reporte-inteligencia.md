# Reporte de Inteligencia de Mercado · Observatorio del Aguacate Hass

**Para:** Empacadoras, distribuidores mayoristas y compradores de centrales de abasto en México  
**Elaborado por:** Trusted Data Lab (Aldo Israel Solórzano Sánchez · Luis Machuca)  
**Cobertura de datos:** 15,338 cotizaciones mayoristas verificadas (SNIIM, Banxico, Open-Meteo y Mastodon)  
**Certificación:** Sello TDL (99.97% completitud en capa oro · 100% trazabilidad auditable)

---

## Resumen Ejecutivo

En México, gran parte de las decisiones de compra y empaque de aguacate Hass se toman con base en rumores diarios de mercado. Este reporte resume los **tres hallazgos principales** demostrados estadísticamente por el Observatorio del Aguacate Hass para reducir la incertidumbre al negociar precios mayoristas en las principales centrales de abasto del país.

---

## Hallazgo 1 · Los precios mayoristas presentan una fuerte diferenciación regional, pero responden a un factor común de mercado

* **Evidencia estadística (MANOVA y PCA):** Al analizar simultáneamente **8 variables** (precios mínimo, frecuente y máximo, tipo de cambio FIX, temperatura, lluvia y actividad en redes sociales) sobre **11,426 observaciones**, la prueba **MANOVA** confirma que las centrales de abasto tienen perfiles significativamente distintos entre sí ($\Lambda$ de Wilks = **0.2482**, $p < 0.001$; Traza de Pillai = **0.9616**, $p < 0.001$).
* **Qué significa en el negocio:** No basta con comparar el precio de una sola plaza. El Análisis de Componentes Principales (**PCA**) demuestra que el **40.68%** de toda la variación del mercado responde a un solo eje (**PC1: Índice de Precio Mayorista**), mientras que el **19.05%** responde al clima y al tipo de cambio (**PC2: Índice de Clima y Tipo de Cambio**).
* **Incertidumbre comunicada:** La prueba de Mardia ($p < 0.001$) muestra que los precios no siguen una distribución normal simétrica: suben rápidamente ante choques de oferta (heladas o bloqueos) y bajan de forma gradual. Por ello, los mapas y proyecciones deben leerse como rangos probabilísticos y no como valores exactos.

---

## Hallazgo 2 · Los modelos estadísticos seleccionados por error superan a la regla empírica de repetir el último precio

* **Evidencia estadística (Series de Tiempo E1–E3):** Se evaluaron cuatro familias de modelos (Suavizamiento Exponencial Simple, Holt, Holt-Winters y ARIMA) sobre las cuatro plazas principales, eligiendo el modelo ganador según su error real (**MAE**, **RMSE** y **MAPE**) en semanas fuera de muestra:
  * **CDMX · Central de Abasto de Iztapalapa:** ARIMA logra un MAE de **$2.13 MXN/kg** frente a $2.85 MXN/kg de repetir el último precio (**25.3% menos error**).
  * **Jalisco · Mercado Felipe Ángeles:** Holt logra un MAE de **$1.63 MXN/kg** frente a $4.38 MXN/kg de la referencia ingenua (**62.8% menos error**).
  * **Jalisco · Mercado de Abasto de Guadalajara:** ARIMA iguala la referencia con **$1.91 MXN/kg** (mercado más estable por cercanía con huertos).
  * **Nuevo León · Mercado Estrella (San Nicolás de los Garza):** Suavizamiento Exponencial Adaptativo genera proyecciones de 8 semanas con banda de confianza del 95%.
* **Qué significa en el negocio:** En plazas con alta volatilidad logística (como Iztapalapa o Felipe Ángeles), planear compras a 4–8 semanas con el pronóstico del observatorio reduce sustancialmente el error frente a asumir que "el precio de la próxima semana será igual al de hoy".
* **Incertidumbre comunicada:** Todos los pronósticos se entregan con un **Intervalo de Confianza del 95%** (bandas mínima y máxima esperadas). En Iztapalapa, la serie diferenciada mantiene variabilidad residual ($p \ge 0.05$ en ADF), por lo que el intervalo amplio advierte que pueden ocurrir movimientos bruscos.

---

## Hallazgo 3 · La temperatura y las lluvias en zonas productoras actúan de forma ortogonal al ruido de corto plazo en redes sociales

* **Evidencia estadística (PCA):** En el espacio multivariado, **PC2** (clima en Uruapan, Tancítaro y Ciudad Guzmán + tipo de cambio FIX, 19.05% de varianza) y **PC3** (actividad e interacciones en redes sociales reales, 16.93% de varianza) son ortogonales entre sí. En PC2, temperaturas altas con baja precipitación se asocian con presiones en la oferta.
* **Qué significa en el negocio:** El monitoreo simultáneo de clima en zonas productoras y pulso público de consumidores permite distinguir entre **presiones reales de cosecha** (que duran semanas) y **picos temporales de conversación** en redes sociales (que no siempre se traducen en escasez mayorista).

---

## Recomendaciones Accionables para el Cliente

1. **Planificación de inventarios por plaza:** Utilizar las bandas del **IC 95%** del tablero semanal para fijar contratos o coberturas de compra en Iztapalapa y Guadalajara antes de ventanas de alta dispersión térmica en Michoacán.
2. **Monitoreo semanal automatizado:** Consultar el tablero público actualizado automáticamente cada lunes a las 8:00 AM (sin ejecutar código ni hojas de cálculo manuales).
3. **Uso del dataset curado para sistemas propios:** Integrar el archivo columnar `precios_aguacate_mexico.parquet` (110 KB, licencia abierta CC BY 4.0) directamente en tableros internos de compras o ERP.
