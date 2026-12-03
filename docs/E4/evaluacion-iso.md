# Evaluación del observatorio con ISO/IEC 25010 e ISO/IEC 25012

**Medición:** 2 de diciembre de 2026, sobre el commit de E4. Cada cifra la calcula `tools/calidad.py` y queda en [`calidad/evaluacion-calidad.json`](../../calidad/evaluacion-calidad.json). Para regenerar todo: `scripts/verificar_calidad.sh`.

> **Nota de honestidad.** Esta evaluación correspondía a E2 (Calidad, temas 4.1 y 4.2) y no se entregó entonces (hallazgo H-05 de la [revisión interna](revision-interna.md)). Se realizó en E4 como acción correctiva.

Escala de calificación usada en ambas tablas: **Alto** = cumple el objetivo con margen · **Medio** = cumple con observaciones · **Bajo** = no cumple.

## 1. Calidad del producto · ISO/IEC 25010:2023

| Característica | Métrica | Medición | Objetivo | Calificación |
|---|---|---|---|---|
| Adecuación funcional | Requisitos verificables del observatorio que se cumplen (R1–R10) | 9 de 10 (falla R1, disponibilidad) | 10 de 10 | Medio |
| Eficiencia de desempeño | Tiempo del pipeline E3 sobre 30,020 cotizaciones · memoria del DataFrame | 5.5 s · 18.5 MB | < 60 s · < 100 MB | Alto |
| | Configuración óptima del extractor según el [experimento factorial](experimento-factorial.md) | 1 proceso · lxml · Parquet, 90 % más rápida que la peor | Configuración elegida con evidencia | Alto |
| Compatibilidad | Lectores que abren el dataset sin conversión (pandas CSV, pandas Parquet, pyarrow) | 3 de 3 (100 %) | 100 % | Alto |
| Capacidad de interacción | Gráficas con lectura para el cliente · herramientas interactivas · idioma · vista móvil | 9 gráficas · 10 lecturas · simulador de envío, tabla ordenable y filtrable, selector de plaza · `lang="es"` · móvil verificado a 390 px | Toda gráfica explicada | Alto |
| Fiabilidad | Disponibilidad de la captura diaria, últimos 14 días (frescura ≤ 36 h) · MTBF · MTTR | 92.26 % · 310 h · 26 h | ≥ 95 % | **Bajo**: caída real del 30 nov al 2 dic: el cron de GitHub no se disparó el 30 y Open-Meteo falló el 1; 26 h sin captura fresca. Acción: reintentos con espera exponencial en Open-Meteo y workflows corregidos |
| Seguridad | Secretos en el historial (gitleaks) · vulnerabilidades en dependencias (pip-audit) · campos personales en bronce | 0 · 0 de 35 paquetes · 0 | 0 · 0 · 0 | Alto |
| Mantenibilidad | Cobertura de pruebas · errores de linter · complejidad ciclomática media (radon) | 74 % · 0 · 5.0 (A) | ≥ 60 % · 0 · ≤ 10 | Alto |
| Portabilidad | Entornos donde el flujo corre sin cambios | Ubuntu 24.04 + Python 3.12 (CI) · Arch/CachyOS + Python 3.14 · Windows (`.bat`) | ≥ 2 sistemas | Alto |

**Requisitos de adecuación funcional (R1–R10):**

| ID | Requisito | Comprobación automática |
|---|---|---|
| R1 | Captura diaria con disponibilidad ≥ 95 % en 14 días | `tools/disponibilidad.py` |
| R2 | Serie histórica ≥ 36 periodos para pronosticar | `evaluacion.json`: `semanas_contiguas` |
| R3 | Puerta de datos manda rechazos a cuarentena con motivo | `data/cuarentena/precios_sniim.csv` y prueba `test_puerta_rechaza_cada_tipo_de_defecto` |
| R4 | Cero claves duplicadas en oro | `unicidad_claves_duplicadas` |
| R5 | Cada registro de oro rastreable a su archivo de bronce | `trazabilidad_bronce_oro_pct` |
| R6 | Pronóstico publicado con intervalo del 95 % | `proyeccion` en `evaluacion.json` |
| R7 | Mapa multivariado publicado | `resultados_multivariados.json` |
| R8 | Cero datos personales en bronce | escaneo de claves personales en `data/bronce/redes` |
| R9 | Cobertura de pruebas ≥ 60 % | `calidad/cobertura.json` |
| R10 | Dataset publicado con licencia abierta en dos formatos | `data/curado/*.csv` y `*.parquet` |

## 2. Calidad de los datos · ISO/IEC 25012 (medida sobre la capa oro / curada)

| Característica | Tipo | Métrica | Resultado |
|---|---|---|---|
| Exactitud (sintáctica) | Inherente | Cotizaciones que cumplen el esquema / cotizaciones leídas | 99.97 % (8 rechazos de 30,028) |
| Exactitud (semántica) | Inherente | Precios frecuentes dentro de 5–250 MXN/kg | 100 % |
| Completitud | Inherente | Valores presentes / valores esperados (aplicables) | **99.96 %** (bruta 81.55 %, ver nota) |
| Consistencia | Inherente | Filas con mínimo ≤ frecuente ≤ máximo · un FIX por fecha | 100 % · sí |
| Credibilidad | Inherente | Registros de fuentes oficiales o primarias | 100 % (SNIIM, Banxico, Open-Meteo, API oficial de Mastodon) |
| Actualidad | Inherente | Días entre la última cotización y la medición | 1 día (última cotización: 30 nov 2026) |
| Accesibilidad | Inherente y del sistema | Formatos abiertos sin licencia restrictiva | CSV y Apache Parquet bajo CC BY 4.0 |
| Conformidad | Inherente y del sistema | Esquema validado por pandera en cada ejecución | Sí: sin validación no se escribe la capa plata |
| Confidencialidad | Inherente y del sistema | Campos personales en bronce de redes | 0 |
| Eficiencia | Inherente y del sistema | Bytes por registro en Parquet | 6.3 bytes |
| Precisión | Inherente y del sistema | Decimales publicados en precios | 2 (centavos) |
| Trazabilidad | Inherente y del sistema | Filas de oro con archivo de bronce existente y fecha de ingesta · archivos con SHA-256 en el linaje | 100 % · 89 archivos |
| Comprensibilidad | Inherente y del sistema | Columnas del dataset documentadas en la [ficha técnica](../E3/datasheet.md) | 100 % (18 de 18) |
| Disponibilidad | Del sistema | Disponibilidad de la captura (ver fiabilidad) | 92.26 % |
| Portabilidad | Del sistema | Lectores que abren el dataset | 3 de 3 |
| Recuperabilidad | Del sistema | La capa bronce está versionada en git; oro se reconstruye desde bronce | Sí: `tools/reproducibilidad.py` reconstruye en un clon limpio |

**Nota sobre la completitud.** La norma define completitud respecto a los valores *esperados* para cada atributo. En este dataset el clima solo aplica a orígenes con estación meteorológica (Jalisco y Michoacán), el FIX solo a fechas ya publicadas por Banxico y las redes solo a los días que la captura de Mastodon observó. Fuera de esos casos el nulo es correcto: inventar un valor sería un defecto de exactitud. Se publican las dos cifras: 99.96 % sobre valores aplicables y 81.55 % sobre todas las celdas.

## 3. Antecedentes normativos: de ISO/IEC 9126 a SQuaRE, e ISO 9001

| Aspecto | ISO/IEC 9126 (1991, rev. 2001) | Familia ISO/IEC 25000 · SQuaRE (2005–) | ISO 9001:2015 |
|---|---|---|---|
| Objeto | Calidad del **producto de software** | Calidad del producto de software **y de los datos** | Sistema de gestión de la calidad de **cualquier organización** |
| Modelo | 6 características: funcionalidad, fiabilidad, usabilidad, eficiencia, mantenibilidad, portabilidad | 25010: 9 características del producto (en 2023 se agregan seguridad como característica propia, compatibilidad, capacidad de interacción y protección). 25012: 15 características de los datos | No es un modelo de producto: es un **enfoque a procesos** con el ciclo planificar–hacer–verificar–actuar |
| Relación | Partes 1–4 sustituidas por 25010 (modelo), 25023 (métricas) y 25040 (evaluación) | Sucesora directa de 9126 y 14598. Añade la calidad de datos (25012), que 9126 no cubría | Complementaria: 9001 asegura el proceso que produce el producto; 25010/25012 evalúan el producto y los datos que resultan |
| Uso en el observatorio | Referencia histórica del temario | Sección 1 (25010) y sección 2 (25012) de este documento | Ciclo del proyecto: plan SQA (planificar), pipeline y CI (hacer), auditoría y revisión interna (verificar), acciones correctivas H-01 a H-19 (actuar) |

## 4. Conclusión

De las 8 características de ISO/IEC 25010, 6 cumplen con calificación alta. La adecuación funcional queda en **medio** (9 de 10 requisitos: falla R1). La fiabilidad queda en **bajo**: la disponibilidad medida al 2 de diciembre fue de 92.26 %, por debajo del 95 %, por la caída de 26 h del 30 nov al 2 dic; la captura se recuperó el 2 de diciembre. Los datos cumplen las 15 características medidas de ISO/IEC 25012, con completitud de 99.96 % sobre valores aplicables.

Queda pendiente la auditoría cruzada (H-01). Es la única evidencia del Sello TDL que el equipo no puede producir por sí mismo.
