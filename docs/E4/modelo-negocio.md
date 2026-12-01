# Modelo de Negocio · Observatorio del Aguacate Hass

> **Producto:** Trusted Data Lab — Inteligencia Mayorista y Certificación de Datos del Aguacate Hass  
> **URL Pública:** [https://aldosolorsano.github.io/laboratorio_datos_precio_aguacate/](https://aldosolorsano.github.io/laboratorio_datos_precio_aguacate/)

---

## 1. Propuesta de Valor

Las empacadoras, comercializadoras y compradores de centrales de abasto toman decisiones semanales de compra y distribución por cientos de miles de pesos basándose en llamadas informales. El Observatorio ofrece **pronósticos a 8 semanas con intervalo de confianza del 95%**, comparación regional validada estadísticamente (PCA + MANOVA) y **trazabilidad verificable** desde la fuente oficial (SNIIM, Banxico, Open-Meteo) hasta el tablero final.

---

## 2. Segmentos de Clientes y Fuentes de Ingreso

| Modelo de ingreso | Qué entregamos | Quién paga | Precio sugerido (MXN) | Por qué pagan |
|---|---|---|---|---|
| **1. Reporte por suscripción (Principal)** | Reporte ejecutivo semanal + alertas de cambio de tendencia en 4 centrales de abasto + acceso al tablero | Empacadoras medianas de Michoacán/Jalisco y comercializadoras mayoristas | **$1,800 MXN / mes** por empresa | Un solo error de compra por 2 MXN/kg en una carga de 10 toneladas cuesta $20,000 MXN; la suscripción se paga con una sola decisión acertada. |
| **2. Datos como servicio (DaaS)** | Acceso programático semanal al dataset curado en Parquet/CSV con hashes SHA-256 y API/webhook | Cadenas de supermercados, analistas agropecuarios y plataformas de logística | **$3,500 MXN / mes** | Ahorran horas de ingeniería limpiando portales gubernamentales ASP.NET (SNIIM) y garantizan 99.97% de completitud. |
| **3. Convenio institucional** | Observatorio personalizado para monitoreo regional de precios agrícolas | Asociaciones de productores (APEAM/locales), ayuntamientos o secretarías estatales | **$18,000 MXN / semestre** | Transparencia de mercado para productores locales con estándar auditable ISO/IEC 25012. |

---

## 3. Estructura de Costos Reales de Operación ($0 Infraestructura Base)

| Concepto | Herramienta / Proveedor | Costo mensual actual | Costo en escala comercial (10–50 clientes) |
|---|---|---|---|
| **Fuentes de datos** | SNIIM, Banxico SIE, Open-Meteo, Mastodon API | **$0 MXN** (APIs abiertas / capa gratuita) | **$0 MXN** |
| **Cómputo y automatización semanal** | GitHub Actions (`cron` lunes 14:00 UTC) | **$0 MXN** (2,000 min/mes gratuitos; uso real ~15 min/mes) | **$0–$400 MXN** (GitHub Pro si el repo pasa a privado) |
| **Alojamiento web del tablero** | GitHub Pages (`docs/index.html`) | **$0 MXN** | **$0–$250 MXN** (dominio personalizado `.mx`) |
| **Mantenimiento e ingeniería** | Equipo de 2 ingenieros (2 horas/mes de revisión de alertas) | Horas académicas | ~$1,500 MXN equivalentes |
| **Costo operativo total** | | **$0 MXN / mes** | **~$2,150 MXN / mes** |

---

## 4. Punto de Equilibrio y Rentabilidad

* Con el **costo actual de $0 MXN/mes**, desde el **primer suscriptor** ($1,800 MXN/mes) el proyecto es rentable.
* En esquema comercial privado (~$2,150 MXN/mes de gastos fijos), el **punto de equilibrio se alcanza con 2 clientes de suscripción** ($3,600 MXN/mes), dejando margen neto positivo superior al 40%.
