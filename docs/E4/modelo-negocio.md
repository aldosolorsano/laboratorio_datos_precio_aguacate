# Modelo de negocio · Observatorio del Aguacate Hass

## 1. Problema y cliente

**Cliente principal:** empacadoras y comercializadoras medianas de Michoacán y Jalisco, y compradores mayoristas en las centrales de abasto.
**Decisión que les cuesta dinero:** cuándo cortar o comprar y a qué plaza enviar. Según la entrevista de E0 (Ing. Salvador Mendoza, empacadora de Ciudad Guzmán y Tancítaro), hoy deciden con grupos de WhatsApp y con el SNIIM consultado a mano, que no ofrece pronóstico ni comparación entre plazas.

**Qué entrega el observatorio, y con qué evidencia:**

| Necesidad del cliente | Respuesta del observatorio | Evidencia |
|---|---|---|
| ¿A cuánto estará el kilo en 1–4 semanas? | Pronóstico semanal por plaza con intervalo del 95 % | En Iztapalapa, error medio de $0.83/kg en 8 semanas no vistas, 43 % menos que repetir el último precio |
| ¿Conviene aguantar la fruta en el árbol? | Índice estacional mensual | Julio, +25 % sobre la tendencia; febrero, −18 % (Kruskal-Wallis p = 0.008, 3 años) |
| ¿A qué plaza enviar? | Mapa y prima de precio por región | El Norte paga +19 % sobre la mediana nacional del mismo día y Occidente-Bajío −3 % (MANOVA p < 0.001, confirmado por permutación) |
| ¿Puedo confiar en las cifras? | Puertas de calidad, linaje SHA-256 y evaluación ISO/IEC 25012 | 99.97 % de exactitud sintáctica y 100 % de trazabilidad |

**Ejemplo del valor económico (supuestos explícitos):** una empacadora mediana mueve unas 20 toneladas por semana. Si el índice estacional o la prima regional le permiten vender solo 1 de cada 10 cargas a $2/kg más, gana $4,000 MXN por semana, unos $17,000 al mes. Es más que el precio de la suscripción. Los $2/kg equivalen a cerca de 5 % del precio actual (≈ $35/kg), muy por debajo de la diferencia de 19 % entre regiones o de 40 puntos entre febrero y julio.

## 2. Fuentes de ingreso

| Modelo | Qué recibe el cliente | Quién paga | Precio (MXN) |
|---|---|---|---|
| **Suscripción (principal)** | Aplicación con señal semanal por plaza, simulador de envío con sus propios fletes, pronóstico, calendario de temporada y alertas cuando el precio sale de su banda, más un reporte semanal | Empacadoras y comercializadoras medianas | **$1,500 al mes** por empresa |
| **Datos como servicio** | Dataset curado semanal (Parquet o CSV) con linaje y ficha técnica, por descarga autenticada | Cadenas de autoservicio, plataformas logísticas, analistas | **$3,000 al mes** |
| **Convenio institucional** | Tablero público con la marca de la institución y un reporte trimestral para productores | Asociaciones de productores, ayuntamientos, secretarías estatales de desarrollo rural | **$45,000 al año** |
| **Consultoría de calidad de datos** | Auditoría ISO/IEC 25012 de los datos de un cliente, con la misma metodología y herramientas | Empresas con datos de precios o inventarios | **$12,000 por proyecto** |

El tablero público sigue siendo gratuito: es el escaparate y la prueba de confianza.

## 3. Costo de operación

| Concepto | Detalle | Costo mensual (MXN) |
|---|---|---|
| Fuentes de datos | SNIIM, Banxico SIE, Open-Meteo y Mastodon: abiertas o con capa gratuita | $0 |
| Cómputo y automatización | GitHub Actions. Uso medido: ~5 min/día de captura + ~10 min/semana de actualización ≈ 200 min/mes. Con repositorio privado, el plan Team incluye 3,000 min | $0 (público) · $240 (privado, plan Team para 3 usuarios a USD 4 c/u) |
| Publicación | GitHub Pages + dominio `.com.mx` | $30 |
| Operación humana | 4 h/semana: revisar alertas de la puerta de calidad, leer el reporte y atender clientes. 16 h/mes a $95/h (sueldo de analista junior de ~$15,000 al mes) | $1,520 |
| Mantenimiento correctivo | Cambios del formulario del SNIIM o de las APIs: 4 h/mes promedio | $380 |
| **Total** | | **≈ $2,170 (público) · ≈ $2,410 (privado)** |

## 4. Punto de equilibrio

- Con un costo de ≈ $2,410 al mes, **2 suscripciones** ($3,000) cubren la operación.
- Escenario realista del primer año: 6 suscripciones + 1 cliente de datos + 1 convenio institucional = $9,000 + $3,000 + $3,750 = **$15,750 al mes**. Contra ≈ $2,410 de operación, queda un margen de ≈ 85 %, que financia horas de desarrollo.
- El costo marginal por cliente nuevo es casi cero: el pipeline ya corre solo. El crecimiento depende de ventas, no de infraestructura.

## 5. Riesgos y mitigación

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El SNIIM cambia su formulario o bloquea consultas automatizadas | Sin precios nuevos | El extractor revisa `robots.txt` antes de cada ejecución. La falla aparece en la disponibilidad medida. El plan B es la descarga manual de archivos abiertos (SIAP). |
| Un pronóstico falla en un choque (helada, bloqueo carretero) | Pérdida de confianza | Se publica siempre el intervalo del 95 % y la advertencia de volatilidad. El pronóstico se vende como guía a 1–4 semanas, no como certeza. |
| Pocos clientes dispuestos a pagar | No se alcanza el equilibrio | El convenio institucional por sí solo cubre la operación. |
| Validación de mercado aún débil | Precio no probado | La única validación es la entrevista de E0; aún no hay carta de intención. Siguiente paso: piloto gratuito de 4 semanas con 2 empacadoras. |
