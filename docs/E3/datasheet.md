# Ficha técnica del dataset (*Datasheet for Datasets*)

**Dataset:** Precios mayoristas del aguacate Hass en México y variables de contexto (nov 2023 – nov 2026)
**Versión:** 4.0 (E4, 1 de diciembre de 2026) · versión 3.0 publicada en E3
**Licencia:** [Creative Commons Atribución 4.0 Internacional (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
**Archivos:**
- `data/curado/precios_aguacate_mexico.csv` (UTF-8, separado por comas)
- `data/curado/precios_aguacate_mexico.parquet` (Apache Parquet, compresión Snappy, tipos `float32` y `category`)

Las cifras de esta ficha salen de `data/oro/calidad_e3.json`, `data/oro/calidad.json` y `calidad/evaluacion-calidad.json`. Se regeneran con `python -m pipeline.e3` y `python tools/calidad.py`.

## Guía rápida para quien no es especialista

1. **Es precio de mayoreo, no de supermercado.** Es lo que pagan comerciantes y bodegueros en las centrales de abasto (Iztapalapa, Guadalajara, Monterrey…) por cajas de 9 a 24 kg o por kilo. El precio al consumidor final incluye márgenes de traslado y venta que este dataset no mide.
2. **Hay tres precios por cotización.** El **frecuente** es el precio al que se cerró la mayoría de las operaciones del día. El mínimo y el máximo marcan el rango observado.
3. **El dólar y el clima dan contexto.** El tipo de cambio FIX afecta el atractivo de exportar. La lluvia y la temperatura en Uruapan, Tancítaro y Ciudad Guzmán afectan el corte en huerta.
4. **Las redes sociales solo cuentan publicaciones.** Son el número de publicaciones públicas con #aguacate, #palta o #avocado en Mastodon y sus interacciones. No hay nombres, perfiles ni textos.

## 1. Motivación

- **Propósito:** unificar en un solo archivo limpio y reproducible la serie histórica de precios mayoristas del aguacate Hass con su contexto cambiario, climático y social. Así, productores, empacadoras y compradores pueden decidir con evidencia y no con rumores.
- **Autores:** Aldo Israel Solórzano Sánchez, Elías Meléndez Guzmán y Luis Fernando Machuca Carrillo. Trusted Data Lab, Tecnológico Nacional de México, campus Colima.
- **Financiamiento:** proyecto académico sin financiamiento. Costo de operación de la infraestructura: $0.

## 2. Composición

- **Instancia:** una cotización diaria de aguacate Hass de primera para una combinación de presentación, entidad de origen y central de abasto.
- **Tamaño:** **30,020 cotizaciones** válidas, **768 fechas** (9 nov 2023 – 30 nov 2026), **46 mercados** y **14 entidades de origen**.
- **Clave única:** `fecha + presentacion + origen + mercado`. Hay cero claves duplicadas, verificado por la puerta de calidad.

| Columna | Tipo | Unidad | Descripción |
|---|---|---|---|
| `fecha` | fecha ISO 8601 | AAAA-MM-DD | Día de la cotización en el SNIIM. |
| `presentacion` | category | texto | Empaque original ("Kilogramo", "Caja de 9 kg.", … "Caja de 24 kg."). |
| `origen` | category | entidad | Estado donde se produjo el aguacate. |
| `mercado` | category | texto | Central de abasto de destino, con su estado como prefijo. |
| `minimo_mxn_kg` | float32 | MXN/kg | Precio mínimo del día dividido entre el peso de la presentación. |
| `maximo_mxn_kg` | float32 | MXN/kg | Precio máximo del día por kilogramo. |
| `frecuente_mxn_kg` | float32 | MXN/kg | Precio al que se realizó la mayoría de las operaciones, por kilogramo. |
| `archivo_sniim` | texto | ruta | HTML de la capa bronce del que salió la fila (linaje). |
| `fix_mxn_usd` | float32 | MXN por USD | Tipo de cambio FIX de Banxico (serie SF43718) de la misma fecha. |
| `archivo_banxico` | texto | ruta | Captura de Banxico usada. |
| `temperatura_c` | float32 | °C | Temperatura media diaria de las localidades asociadas al origen. Solo aplica a Jalisco y Michoacán; en otros orígenes queda nula por diseño. |
| `precipitacion_mm` | float32 | mm | Lluvia acumulada diaria de esas localidades. |
| `archivo_clima` | texto | rutas | Capturas de Open-Meteo usadas, separadas con barra vertical. |
| `menciones_redes` | entero | conteo | Publicaciones del día con las etiquetas monitoreadas. Vale 0 si el día fue observado y no hubo publicaciones, y nulo si cae fuera de la ventana observada. |
| `interacciones_totales` | entero | conteo | Favoritos + compartidos + respuestas de esas publicaciones. |
| `archivo_redes` | texto | ruta | Captura de Mastodon usada. |
| `ingesta_bronce_fecha` | fecha | AAAA-MM-DD | Fecha en que el extractor capturó el HTML de origen. |
| `_procesado_utc` | marca de tiempo | ISO UTC | Momento en que se compiló el dataset. |

- **Completitud (ISO/IEC 25012):** **99.96 %** de los valores esperados están presentes. Un valor es esperado solo si aplica: por ejemplo, el clima no aplica a orígenes sin estación meteorológica. La completitud bruta sobre todas las celdas es de 81.55 %. La diferencia corresponde a esos nulos por diseño, documentados arriba.
- **Datos personales:** ninguno. La capa bronce de redes guarda solo identificadores numéricos de publicación, fechas y contadores. La prueba `test_redes_solo_guarda_conteos_y_respeta_pausa` lo verifica en cada cambio.

## 3. Proceso de recolección

| Fuente | Método | Frecuencia | Ética y legalidad |
|---|---|---|---|
| SNIIM (Secretaría de Economía) | Formulario público automatizado con Playwright | Semanal (últimas 3 semanas). La historia nov-2023 a nov-2026 se capturó por ventanas | Se lee `robots.txt` antes de cada ejecución, User-Agent identificado y 3 s entre acciones |
| Banxico SIE | API REST con token gratuito | Diaria | Términos del SIE. El token vive en GitHub Secrets |
| Open-Meteo (archivo) | API sin llave | Diaria (~7 días de retraso de la fuente) | CC BY 4.0, con atribución a Open-Meteo.com |
| Mastodon (mastodon.social) | API pública oficial de etiquetas | Diaria | 1.5 s entre peticiones. Solo conteos agregados |

**Corrección en E4.** Las consultas de 180 días al SNIIM dejaban incompletas las ventanas de noviembre a abril. El botón "Siguiente" recarga la página y el extractor perdía la página 2. Se corrigió la espera de paginación y se recapturó con ventanas de 10 días. Con eso la serie semanal pasó de 28 a 160 semanas continuas.

## 4. Preprocesamiento

1. **Normalización de unidad:** cada precio se divide entre el peso de su presentación para expresarlo en MXN/kg. Una presentación sin peso explícito se rechaza.
2. **Puerta de calidad (pandera):** valida tipos, precios > 0, claves únicas y la regla mínimo ≤ frecuente ≤ máximo. Lo que falla va a `data/cuarentena/precios_sniim.csv` con su motivo; nada se borra en silencio. En esta versión quedaron **8 registros en cuarentena** (0.03 %), todos por violar mínimo ≤ frecuente ≤ máximo.
3. **Duplicados:** se descartaron **1,298** filas idénticas que aparecían en ventanas de consulta traslapadas. Las claves repetidas con precios distintos se mandan a cuarentena; no se elige una al azar.
4. **Atípicos:** **111** precios quedan marcados por el criterio IQR en `data/oro/perfil_precios.csv`, pero **no se eliminan**: el pico de 2024 a $100/kg fue real.
5. **Integración:** el FIX se une por fecha; el clima por fecha y origen; las redes por fecha.
6. **Tipos:** el Parquet usa `float32` y `category`. Pesa 0.18 MB contra 9.16 MB del CSV (98 % menos).

## 5. Usos

**Recomendados:**
- Pronóstico de corto plazo (1 a 4 semanas) del precio mayorista por plaza.
- Comparación regional de precios, márgenes y dependencia de origen entre centrales.
- Estudio de la estacionalidad anual del precio (índice mensual en `data/oro/estacionalidad.json`).
- Enseñanza de calidad de datos, linaje y series de tiempo.

**No recomendados:**
- Estimar precios al consumidor final: el dataset solo mide el escalón mayorista.
- Atribuir causas con una sola variable. Faltan volúmenes, costos de flete y exportaciones.
- Usar las menciones en redes como medida de demanda: el volumen es bajo (≈ 0.8 publicaciones al día) y global.
- Decisiones financieras de alta frecuencia. Los pronósticos a 8 semanas tienen intervalos muy amplios.

## 6. Distribución y mantenimiento

- **Licencia:** CC BY 4.0. Se puede usar, adaptar y redistribuir, incluso con fines comerciales, citando la fuente.
- **Actualización:** el workflow `actualizacion-semanal` regenera el dataset cada lunes.
- **Reproducción:** `scripts/actualizar.sh --sin-captura` reconstruye el dataset desde la capa bronce versionada. `tools/reproducibilidad.py` comprueba que un clon limpio produzca los mismos archivos.

```bibtex
@dataset{tdl2026_observatorio_aguacate,
  author    = {Solórzano Sánchez, Aldo Israel and Meléndez Guzmán, Elías and Machuca Carrillo, Luis Fernando},
  title     = {Precios mayoristas del aguacate Hass en México y variables de contexto (2023--2026)},
  year      = {2026},
  version   = {4.0},
  publisher = {GitHub},
  url       = {https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate}
}
```
