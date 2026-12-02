# Tabla Comparativa de Modelos de Proceso · Observatorio del Aguacate (E3)

> **Calidad en los Sistemas de Información (IFC-1008) · Unidad 4, temas 4.3–4.7**  
> Autores: Aldo Israel Solórzano Sánchez — Luis Machuca

---

## 1. Tabla Comparativa: ISO 9001 · MoProSoft · SPICE (ISO/IEC 33000) · CMMI · PSP/TSP

| Dimensión | ISO 9001:2015 | MoProSoft (NMX-I-059-NYCE) | SPICE / ISO/IEC 33000 | CMMI DEV v2.0 | PSP / TSP |
|---|---|---|---|---|---|
| **Foco** | Sistema de Gestión de Calidad (SGC) organizacional | Procesos de software para pequeñas y medianas empresas mexicanas | Marco de evaluación de procesos de software (proceso + capacidad) | Mejora de capacidad y madurez de procesos en desarrollo e ingeniería | Disciplina personal y de equipo para ingeniería de software |
| **Unidad de análisis** | La organización completa | Procesos agrupados en categorías (Alta Dirección, Gerencia, Operación) | Proceso individual medido en 6 niveles de capacidad (0–5) | Áreas de práctica agrupadas en 4 niveles de madurez | Ingeniero individual (PSP) o equipo pequeño (TSP) |
| **Niveles o etapas** | No tiene niveles; es certificación sí/no contra todos los requisitos | 3 niveles de capacidad de proceso (Básico, Medio, Alto) | 6 niveles de capacidad (0: incompleto → 5: optimizando) | 4 niveles de madurez (1: inicial → 4: cuantitativamente gestionado → 5: optimizando) | PSP0–PSP3 / TSP Launch–TSP Follow-on |
| **Certificación** | Certificación por organismo acreditado (p. ej. IMNC en México) | Evaluación formal con EvalMoProSoft; certificado NYCE | Evaluación por organismo acreditado usando método SCAMPI o equivalente | Evaluación SCAMPI A/B/C por Lead Appraiser certificado | No hay certificación formal; es un método de ingeniería |
| **Cobertura de proceso** | Todos los procesos del SGC (diseño, producción, cliente, mejora) | Administración de Proyectos, Desarrollo y Mantenimiento, Gestión de Recursos | Cualquier proceso de software; el modelo de referencia es ISO/IEC 330xx | 20 áreas de práctica desde Gestión de Requerimientos hasta Gestión Cuantitativa | Planificación, medición de tiempo y defectos, revisiones de código |
| **Métricas principales** | KPIs del SGC, satisfacción del cliente, no conformidades | Atributos de proceso: propósito, actividades, roles, productos de trabajo | Capacidad del proceso por atributo (AP 1.1 a 5.2) con ratings F/L/P/N | Áreas de práctica con prácticas específicas e indicadores | Tiempo por fase, densidad de defectos, rendimiento de revisiones, YLD |
| **Aplicabilidad al observatorio** | Marco para definir la política de calidad y el plan SQA (E1) | Referente para autoevaluar los procesos de captura y pipeline del equipo | Permite calificar el nivel de capacidad alcanzado en cada proceso | Orienta la gestión de requerimientos, integración y verificación del tablero | Alimenta el registro individual de tiempo y defectos (calidad E0–E3) |
| **Fortaleza** | Amplio reconocimiento internacional; enfocado en cliente | Accesible para equipos pequeños; en español; gratuito | Alta granularidad para diagnóstico de procesos específicos | Referente global en ingeniería de software a escala empresarial | Mejora la predictibilidad individual; datos reales del ingeniero |
| **Limitación** | Puede ser burocrático para equipos de 2 personas | Menor reconocimiento fuera de México | Evaluación costosa y lenta; requiere evaluadores certificados | Costoso y complejo para proyectos académicos o equipos de 2 personas | Requiere disciplina estricta de registro desde el inicio del proyecto |

---

## 2. Autoevaluación del Observatorio contra MoProSoft

### Categoría: Operación · Proceso Administración de Proyectos Específicos (APE)

| Área | Evidencia del Observatorio | Nivel alcanzado |
|---|---|---|
| Planificación | `docs/E0/propuesta.md`, registros de tiempo E0–E3 | **Básico (1)** – Planeación informal con estimaciones iniciales |
| Seguimiento | Registros `calidad/tiempo-aldo-solorzano.csv` y `calidad/tiempo-luis-machuca.csv` actualizados en cada entrega | **Medio (2)** – Seguimiento real vs. estimado disponible |
| Gestión de riesgos | Identificado en `docs/E1/sqa.md` (disponibilidad, cambios en API) | **Básico (1)** – Riesgos identificados, mitigación parcial documentada |

### Categoría: Operación · Proceso Desarrollo y Mantenimiento de Software (DMS)

| Área | Evidencia del Observatorio | Nivel alcanzado |
|---|---|---|
| Análisis de requerimientos | `docs/E1/sqa.md` (requerimientos verificables) | **Medio (2)** – Requerimientos escritos con criterio de verificación |
| Diseño | Arquitectura medallion Bronce→Plata→Oro documentada en README | **Medio (2)** – Diseño de capas documentado y consistente |
| Implementación | `pipeline/e3.py`, `laboratorio/multivariado.py`, `laboratorio/tablero.py` | **Medio (2)** – Código modular, con docstrings y pruebas unitarias |
| Pruebas | `tests/` (53 pruebas, cobertura medida de 74 %; en E3 eran 17 pruebas con 19 % de cobertura) | **Medio (2)** – Suite de pruebas automáticas con CI en GitHub Actions |
| Integración continua | `.github/workflows/validacion-e1.yml`, `captura-e2.yml`, `actualizacion-automatica.yml` | **Medio (2)** – CI activo en cada push y en schedule semanal |

**Conclusión MoProSoft:** El observatorio opera en nivel **Medio (2)** en sus procesos principales. Para alcanzar nivel **Alto (3)** se requeriría: revisiones formales entre pares documentadas, medición de rendimiento de revisiones (YLD) y planes de mejora de proceso explícitos.

---

## 3. Autoevaluación contra CMMI DEV v2.0

| Área de Práctica CMMI | Prácticas aplicadas | Nivel alcanzado |
|---|---|---|
| **REQM – Gestión de Requerimientos** | Requerimientos documentados en `docs/E1/sqa.md`; cambios rastreados por issues y commits | **2 – Gestionado** |
| **PP – Planificación del Proyecto** | Plan SQA + estimaciones de tiempo registradas; hitos en issues de GitHub | **2 – Gestionado** |
| **PMC – Monitorización y Control** | Seguimiento de defectos `calidad/defectos-*.csv`; CI reporta estado en cada push | **2 – Gestionado** |
| **VER – Verificación** | Pruebas unitarias automáticas; linter con ruff; puertas de calidad con pandera | **2 – Gestionado** |
| **VAL – Validación** | Tablero revisado visualmente; datos comparados contra fuente oficial SNIIM | **1 – Realizado (parcial)** |
| **CM – Gestión de Configuración** | Todo en Git con etiquetas `e0`–`e3`; secretos en GitHub Secrets | **2 – Gestionado** |
| **PPQA – Aseguramiento de Calidad de Proceso y Producto** | Plan SQA IEEE 730, registros de defectos y tiempo, auditoría cruzada E2 | **2 – Gestionado** |

**Conclusión CMMI:** El observatorio alcanza madurez **Nivel 2 (Gestionado)** en las áreas clave. La transición a Nivel 3 requeriría procesos estandarizados a nivel organizacional y lecciones aprendidas formalmente almacenadas.

---

## 4. Calificación SPICE (ISO/IEC 33000) por proceso

| Proceso | Nivel de Capacidad | Evidencia |
|---|---|---|
| Captura de datos (EXT) | **2 – Gestionado** | Scripts con User-Agent, `robots.txt`, delay de cortesía, CI diario |
| Transformación / limpieza (TRANSF) | **2 – Gestionado** | `pipeline/e3.py` con puertas pandera; cuarentena documentada |
| Análisis estadístico (ANLZ) | **2 – Gestionado** | Pronósticos en `laboratorio/pronostico.py`; PCA/MANOVA en `laboratorio/multivariado.py` |
| Publicación / entrega (PUB) | **2 – Gestionado** | Dataset publicado CC BY 4.0; tablero en GitHub Pages; datasheet en `docs/E3/` |
| Gestión de proyecto (PM) | **1 – Realizado** | Registros de tiempo y defectos individuales; sin métricas formales de desempeño de equipo |

---

## 5. Tendencia Actual Aplicada al Observatorio: DataOps

> **¿Qué es DataOps?**  
> DataOps es un conjunto de prácticas y herramientas que aplica los principios de DevOps y de manufactura ágil a los pipelines de datos. Su objetivo es acortar el tiempo entre la captura de un dato y su uso en decisiones, garantizando calidad y trazabilidad en cada paso.

### Cómo aplica al Observatorio del Aguacate

| Principio DataOps | Implementación en el Observatorio |
|---|---|
| **Pipeline automatizado de extremo a extremo** | El flujo `.github/workflows/actualizacion-automatica.yml` captura, limpia, modela y publica el tablero cada lunes sin intervención humana. |
| **Pruebas de calidad de datos en cada push** | Puerta `pandera` en `pipeline/e1.py` y `pipeline/e3.py` (restaurada en E4); 53 pruebas con cobertura mínima de 60 % exigida en CI. |
| **Versionado de datos** | Cada captura en `data/bronce/` lleva fecha en el nombre; `data/oro/linaje.json` registra hashes SHA-256. |
| **Observabilidad del pipeline** | Los logs de GitHub Actions y el archivo `data/oro/calidad_e2.json` permiten rastrear fallas. |
| **Dataset publicado con licencia** | `data/curado/precios_aguacate_mexico.parquet` bajo CC BY 4.0 con datasheet (`docs/E3/datasheet.md`). |
| **Colaboración multidisciplinar** | El tablero en GitHub Pages permite que un tomador de decisiones sin formación técnica consuma los resultados. |

> **Relevancia para el sector aguacatero:** Un DataOps maduro permite a empacadoras y distribuidores conectar directamente el pronóstico de precios mayoristas con sus sistemas de inventario y logística, reduciendo el riesgo de sobrecompra en semanas de baja demanda.

---

## 6. Solicitud del Sello TDL

> **Fe de erratas (E4, 1 de diciembre de 2026).** La versión entregada con la etiqueta `e3` declaraba cumplidos los seis criterios sin medirlos. Al medirlos, la cobertura era de 19 % (no ≥ 60 %), la auditoría cruzada no se había realizado y la completitud citada (99.97 %) era en realidad la tasa de aceptación de la puerta de calidad. Ver los hallazgos H-01, H-02 y H-03 de la [revisión interna](../E4/revision-interna.md). La tabla siguiente es la medición de E4, generada por `tools/calidad.py`.

| Criterio | Umbral mínimo | Evidencia medida | Estado |
|---|---|---|---|
| Disponibilidad medida de la captura | ≥ 95 % en 14 días | 92.26 % · MTBF 310 h · MTTR 26 h (caída real del 30 nov al 2 dic: el cron de GitHub no se disparó el 30 y Open-Meteo falló el 1; 26 h sin captura fresca) ([`calidad/disponibilidad.json`](../../calidad/disponibilidad.json)) | **No cumple** |
| Completitud de la capa oro (ISO/IEC 25012) | ≥ 95 % | 99.96 % de los valores aplicables ([`evaluacion-iso.md`](../E4/evaluacion-iso.md)) | Cumple |
| Cobertura de pruebas automáticas | ≥ 60 % | 74 %, 53 pruebas ([`calidad/cobertura.json`](../../calidad/cobertura.json)) | Cumple |
| Secretos expuestos en el repositorio | 0 | 0 en todo el historial (gitleaks, [`calidad/gitleaks.json`](../../calidad/gitleaks.json)) | Cumple |
| Hallazgos críticos de auditoría abiertos | 0 | La auditoría cruzada no se realizó | **Sin evidencia** |
| Reproducibilidad | Un tercero clona y obtiene los mismos resultados | 8 de 8 artefactos idénticos desde un clon limpio ([`calidad/reproducibilidad.json`](../../calidad/reproducibilidad.json)) | Cumple |

**Resultado: 4 de 6 criterios con evidencia (medición del 2 dic 2026). El Sello TDL no se declara obtenido.**
