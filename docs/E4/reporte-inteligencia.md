# Reporte de inteligencia · Aguacate Hass en las centrales de abasto de México

**Para:** empacadoras, comercializadoras y compradores mayoristas · **Fecha:** 1 de diciembre de 2026
**Elaboró:** Trusted Data Lab: Aldo Israel Solórzano Sánchez, Elías Meléndez Guzmán y Luis Fernando Machuca Carrillo
**Datos:** 30,020 cotizaciones oficiales del SNIIM validadas automáticamente en 46 centrales (nov 2023 – nov 2026), con tipo de cambio de Banxico y clima de Uruapan, Tancítaro y Ciudad Guzmán · Tablero: <https://aldosolorsano.github.io/laboratorio_datos_precio_aguacate/>

## Resumen

El precio mayorista del aguacate Hass sigue un **ciclo anual marcado**, **cambia según la región** de destino y es **muy volátil** semana a semana. Los tres hallazgos ayudan a decidir *cuándo* cortar o comprar, *a dónde* enviar y *cuánto* confiar en un pronóstico.

## Hallazgo 1 · Julio es el mes más caro y febrero el más barato

**Qué encontramos.** Comparamos el precio de cada mes contra su tendencia de 12 meses. En los tres años observados el precio sube de mayo a julio y baja de octubre a febrero:

| Mes | Ene | Feb | Mar | Abr | May | **Jun** | **Jul** | Ago | Sep | Oct | Nov | Dic |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Precio vs. su tendencia | −16 % | **−18 %** | −12 % | −4 % | +7 % | **+23 %** | **+25 %** | +16 % | +6 % | −10 % | −12 % | −12 % |

**Qué tan seguros estamos.** La diferencia entre meses es estadísticamente significativa (prueba de Kruskal-Wallis, p = 0.008). Pero solo hay **tres años** de datos por mes: es un patrón consistente, no una ley. Un año con heladas o con exportaciones atípicas puede romperlo.

**Qué hacer.** Si la fruta puede esperar en el árbol (la entrevista de E0 habla de 2 a 3 semanas), aguantar el corte de mayo hacia junio–julio ha pagado en los tres años. Comprar para inventario conviene en enero–febrero.

## Hallazgo 2 · El Norte paga 19 % más que el promedio nacional; el Occidente, 3 % menos

**Qué encontramos.** Comparamos cada central con la mediana nacional *del mismo día*. Así la diferencia no se confunde con la temporada:

| Región de destino | Prima sobre el precio nacional del día | Abasto que viene de Michoacán |
|---|---|---|
| Norte (Monterrey, Tijuana, Hermosillo, Cd. Juárez…) | **+19 %** | 56 % |
| Sur-Sureste (Mérida, Villahermosa, Tuxtla…) | **+10 %** | 11 % |
| Centro (Iztapalapa, Toluca, Puebla…) | +2 % | 67 % |
| Occidente-Bajío (Guadalajara, León, Querétaro…) | **−3 %** | 55 % |

**Qué tan seguros estamos.** Analizamos 42 centrales con seis indicadores a la vez: prima, volatilidad, margen, origen, diversidad de proveedores y actividad. La región explica diferencias reales entre centrales (MANOVA, p < 0.001). Lo confirmamos con una prueba de permutación (p = 0.003) que no depende de supuestos de normalidad. La volatilidad, en cambio, es parecida en todas las regiones. La prima no incluye el flete: hay que restárselo antes de decidir el envío.

**Qué hacer.** Si el flete al norte cuesta menos que el 19 % del precio de la carga, conviene enviar allá. El Sur-Sureste paga más y casi no recibe fruta michoacana: es un mercado poco atendido por los empaques de Michoacán y Jalisco.

## Hallazgo 3 · Se puede pronosticar a 1–4 semanas; a 8 semanas solo la tendencia

**Qué encontramos.** Para cada plaza probamos cuatro modelos estadísticos con 8 semanas que no vieron y los comparamos con la regla de "la próxima semana costará lo mismo que esta":

| Central | Mejor modelo | Error medio en 8 semanas no vistas | ¿Mejor que repetir el último precio? | Pronóstico a 4 semanas (95 % de confianza) |
|---|---|---|---|---|
| Iztapalapa (CDMX) | ARIMA | $0.83/kg (2.4 %) | **Sí: 43 % menos error** | $34.3 ($16.5–$52.2) |
| Abasto de Guadalajara | Holt-Winters | $3.27/kg (11.9 %) | **Sí: 26 % menos error** | $26.7 ($2.5–$47.7) |
| Felipe Ángeles (Guadalajara) | ARIMA | $1.00/kg (3.0 %) | No: empata | $34.0 ($10.4–$57.5) |
| Estrella (Monterrey) | — | — | El SNIIM no la reporta todas las semanas; no se pronostica | — |

**Qué tan seguros estamos.** Los rangos son anchos porque el aguacate es muy volátil. En 2024 Iztapalapa pasó de $39 a $100/kg y volvió a $36. El intervalo del 95 % refleja esa historia y contuvo las 8 semanas de prueba en las tres plazas. Una semana adelante el rango es más estrecho (Iztapalapa: $27.7–$43.9).

**Qué hacer.** Usar el pronóstico para planear compras y cortes de las **próximas 1 a 4 semanas** y revisarlo cada lunes, cuando el tablero se actualiza solo. En Felipe Ángeles, el precio de la semana pasada es tan buena guía como el modelo.

## Recomendaciones

1. **Calendario de corte y compra:** aguantar fruta de mayo a junio–julio cuando sea posible; reforzar compras en enero–febrero.
2. **Destino:** antes de cada envío, comparar la prima regional del tablero contra el costo del flete. Explorar el Sur-Sureste.
3. **Planeación semanal:** usar el pronóstico a 1–4 semanas con su rango. Ante señales de choque (heladas, bloqueos), dar más peso al rango que al punto central.
4. **Qué no hacer con estos datos:** tomarlos como precio al consumidor final o usar el pronóstico a 8 semanas como cifra exacta.

*Cómo garantizamos las cifras:* cada cotización pasa por reglas automáticas antes de entrar al análisis. Los 8 registros que no las cumplieron quedaron apartados con su motivo. Cada cifra se puede rastrear hasta la página original del SNIIM, y un tercero puede reproducir todo el análisis desde el repositorio público.
