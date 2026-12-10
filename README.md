# Trusted Data Lab · Observatorio del Aguacate Hass

[![CI · puertas de calidad](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate/actions/workflows/ci.yml/badge.svg)](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate/actions/workflows/ci.yml)
[![captura-bronce](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate/actions/workflows/captura.yml/badge.svg)](https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate/actions/workflows/captura.yml)
Dataset: [CC BY 4.0](data/curado/LICENSE) · Código: [MIT](LICENSE)

Observatorio de precios mayoristas del aguacate Hass en 46 centrales de abasto de México. Responde **cuándo y a dónde conviene vender o comprar** y **cuánto se puede anticipar el precio**, y certifica con normas de calidad que sus cifras son confiables.

**Aplicación web:** <https://aldosolorsano.github.io/laboratorio_datos_precio_aguacate/>, o abre `docs/index.html` (funciona sin internet). Incluye un panel de decisión con la señal de la semana por plaza, el calendario de temporada, un simulador de envío por región con tu costo de flete, pronósticos, el mapa de 42 centrales y la evidencia de calidad.
**Equipo:** Aldo Israel Solórzano Sánchez · Elías Meléndez Guzmán · Luis Fernando Machuca Carrillo · TecNM campus Colima · Proyecto integrador 2026

## Hallazgos principales

| | Hallazgo | Evidencia |
|---|---|---|
| Cuándo | Julio es 25 % más caro que la tendencia y febrero 18 % más barato | Índice estacional sobre 37 meses, Kruskal-Wallis p = 0.008 |
| A dónde | El Norte paga 19 % sobre la mediana nacional del día; Occidente-Bajío, 3 % menos | 42 centrales, MANOVA p < 0.001 confirmado por permutación |
| Cuánto anticipar | En Iztapalapa, el error a 8 semanas no vistas es de $0.83/kg, 43 % menos que repetir el último precio; los rangos son amplios por la volatilidad | Cuatro modelos comparados por MAE; Ljung-Box aprobado |

Detalle para el cliente: [reporte de inteligencia](docs/E4/reporte-inteligencia.md). Detalle técnico: [reporte técnico final](docs/E4/reporte-tecnico-final.md).

## Uso rápido

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

scripts/actualizar.sh --sin-captura   # reconstruye bronce → plata → oro → curado, modelos y tablero
python -m pytest --cov                # 53 pruebas
python demo.py --sin-red              # demo del Demo Day sin internet
```

Para capturar datos nuevos: `pip install -r requirements-sniim.txt && playwright install chromium`, define `BANXICO_TOKEN` y corre `scripts/actualizar.sh`. En Windows usa `actualizar_semanal.bat`.

## Arquitectura

```
SNIIM · Banxico · Open-Meteo · Mastodon
        │  extractores éticos (robots.txt, User-Agent, pausas)
        ▼
 bronce (crudo, versionado, SHA-256) ── puerta 1: pandera ──► cuarentena (con motivo)
        ▼
 plata (validado) ─► oro (integrado, semanal, linaje) ─► curado (CSV + Parquet, CC BY 4.0)
        ▼                                   puerta 3: supuestos estadísticos
 laboratorio: pronóstico · estacionalidad · experimento factorial · multivariado
        ▼
 tablero público (GitHub Pages)          puerta 2: CI en cada push (ruff · pytest ≥ 60 % · pip-audit · gitleaks)
```

| Carpeta | Contenido |
|---|---|
| `src/extractores/` | SNIIM (Playwright), Banxico, Open-Meteo, Mastodon, INEGI |
| `pipeline/` | `e1.py` (plata, oro semanal, puerta pandera) · `e3.py` (curado optimizado, linaje) |
| `laboratorio/` | `pronostico.py` · `estacionalidad.py` · `experimento.py` · `multivariado.py` · `tablero.py` |
| `tools/` | `calidad.py` (ISO 25010/25012 y Sello) · `disponibilidad.py` · `reproducibilidad.py` |
| `calidad/` | Registros PSP individuales y evidencia medida (cobertura, disponibilidad, gitleaks, pip-audit) |
| `data/` | `bronce/` · `plata/` · `oro/` · `cuarentena/` · `curado/` |
| `docs/` | Fichas E0–E4, relatorías, ética, SQA y datasheet |

## Sello TDL (medido)

| Disponibilidad 14 d | Completitud oro | Cobertura | Secretos | Auditoría cruzada | Reproducibilidad |
|---|---|---|---|---|---|
| 92.26 % ✗ | 99.96 % ✓ | 74 % ✓ | 0 ✓ | sin evidencia ✗ | 8/8 ✓ |

**4 de 6** (medición del 2 dic 2026). No se declara el sello: la auditoría cruzada de E2 no se realizó y la disponibilidad cayó bajo el 95 % por una caída real del 30 nov al 2 dic: el cron de GitHub no se disparó el 30 y Open-Meteo falló el 1; 26 h sin captura fresca. La captura se recuperó el 2 dic; la falla sale de la ventana de 14 días el 16 dic. Para regenerar la evidencia: `scripts/verificar_calidad.sh`.

## Entregas

[E0](docs/E0/ENTREGA.md) · [E1](docs/E1/ENTREGA.md) · [E2](docs/E2/ENTREGA.md) · [E3](docs/E3/ENTREGA.md) · [E4](docs/E4/ENTREGA.md) · [relatoría final](docs/relatoria-final.md) · [revisión interna](docs/E4/revision-interna.md) · [ética de datos](docs/etica-datos.md) · [optimización medida](docs/E3/optimizacion-medida.md) · [plan B y defensa](docs/E4/plan-b-y-defensa.md)
