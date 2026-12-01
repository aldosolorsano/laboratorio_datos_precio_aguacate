"""Fiabilidad y disponibilidad medidas de la captura programada (Calidad, unidad 3).

La bitácora de ejecuciones es el historial de GitHub Actions del workflow de captura
diaria. Este script la descarga (API pública, sin token) o la lee de un JSON guardado,
y calcula para una ventana de N días:

  * tasa de éxito por ejecución programada,
  * horas con datos frescos (captura exitosa en las últimas 36 h),
  * MTBF, MTTR y disponibilidad A = MTBF / (MTBF + MTTR).

Uso:
  python tools/disponibilidad.py                     # descarga y guarda evidencia
  python tools/disponibilidad.py --bitacora runs.json --hasta 2026-11-30
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

import requests

REPO = "aldosolorsano/laboratorio_datos_precio_aguacate"
WORKFLOW = "captura-bronce"
UA = "TrustedDataLab-Aguacate/1.0 (proyecto academico)"
SALIDA = Path("calidad/disponibilidad.json")
BITACORA = Path("calidad/bitacora-captura.json")


def descargar_bitacora(repo: str = REPO, paginas: int = 5) -> list[dict]:
    """Descarga las ejecuciones de Actions y conserva solo los campos auditables."""
    corridas = []
    for pagina in range(1, paginas + 1):
        r = requests.get(
            f"https://api.github.com/repos/{repo}/actions/runs",
            params={"per_page": 100, "page": pagina},
            headers={"User-Agent": UA, "Accept": "application/vnd.github+json"},
            timeout=30,
        )
        r.raise_for_status()
        lote = r.json().get("workflow_runs", [])
        corridas += [
            {
                "id": c["id"],
                "workflow": c["name"],
                "evento": c["event"],
                "inicio_utc": c["run_started_at"] or c["created_at"],
                "fin_utc": c["updated_at"],
                "conclusion": c["conclusion"],
                "url": c["html_url"],
            }
            for c in lote
        ]
        if len(lote) < 100:
            break
    return corridas


def _fecha(texto: str) -> dt.datetime:
    return dt.datetime.fromisoformat(texto.replace("Z", "+00:00"))


def calcular(corridas: list[dict], hasta: dt.datetime, dias: int = 14,
             workflow: str = WORKFLOW, frescura_h: int = 36) -> dict:
    """Mide la captura diaria en la ventana (hasta - dias, hasta].

    Disponible = existe una captura exitosa con menos de `frescura_h` horas de
    antigüedad. Se usan 36 h (24 h del ciclo diario + 12 h de tolerancia) porque el
    cron de GitHub Actions no es puntual: en este repositorio hubo disparos con más
    de 12 h de retraso. Se evalúa hora por hora.
    """
    desde = hasta - dt.timedelta(days=dias)
    propias = sorted(
        (c for c in corridas if c["workflow"] == workflow and c["conclusion"] is not None),
        key=lambda c: c["inicio_utc"],
    )
    exitos = [_fecha(c["fin_utc"]) for c in propias if c["conclusion"] == "success"]
    en_ventana = [c for c in propias
                  if c["evento"] == "schedule" and desde < _fecha(c["inicio_utc"]) <= hasta]
    ok_corridas = sum(c["conclusion"] == "success" for c in en_ventana)

    horas = int(dias * 24)
    estado = []
    for h in range(horas):
        t = desde + dt.timedelta(hours=h + 1)
        previos = [e for e in exitos if e <= t]
        estado.append(bool(previos) and (t - previos[-1]) <= dt.timedelta(hours=frescura_h))

    # Episodios de falla = rachas de horas sin datos frescos.
    caidas, racha = [], 0
    for arriba in estado:
        if arriba:
            if racha:
                caidas.append(racha)
            racha = 0
        else:
            racha += 1
    if racha:
        caidas.append(racha)

    n = len(caidas)
    horas_arriba = sum(estado)
    mtbf = horas_arriba / n if n else float(horas_arriba)
    mttr = sum(caidas) / n if n else 0.0
    disponibilidad = horas_arriba / horas

    return {
        "workflow": workflow,
        "ventana": {"desde_utc": desde.isoformat(), "hasta_utc": hasta.isoformat(), "dias": dias},
        "criterio_frescura_horas": frescura_h,
        "corridas_programadas": len(en_ventana),
        "corridas_exitosas": ok_corridas,
        "tasa_exito_corridas_pct": round(100 * ok_corridas / len(en_ventana), 2) if en_ventana else None,
        "horas_con_datos_frescos": horas_arriba,
        "horas_evaluadas": horas,
        "episodios_de_falla": n,
        "mtbf_horas": round(mtbf, 1),
        "mttr_horas": round(mttr, 1),
        "disponibilidad_pct": round(100 * disponibilidad, 2),
        "disponibilidad_mtbf_mttr_pct": round(100 * mtbf / (mtbf + mttr), 2) if (mtbf + mttr) else 0.0,
        "objetivo_pct": 95.0,
        "cumple_objetivo": disponibilidad >= 0.95,
        "fallas": [
            {"inicio_utc": c["inicio_utc"], "conclusion": c["conclusion"], "url": c["url"]}
            for c in en_ventana if c["conclusion"] != "success"
        ],
    }


def main(argv=None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bitacora", type=Path, help="JSON con corridas ya descargadas")
    parser.add_argument("--hasta", type=lambda t: _fecha(t if "T" in t else t + "T23:59:59+00:00"),
                        default=dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0))
    parser.add_argument("--dias", type=int, default=14)
    parser.add_argument("--salida", type=Path, default=SALIDA)
    args = parser.parse_args(argv)

    if args.bitacora:
        corridas = json.loads(args.bitacora.read_text(encoding="utf-8"))
    else:
        corridas = descargar_bitacora()
        BITACORA.parent.mkdir(parents=True, exist_ok=True)
        BITACORA.write_text(json.dumps(corridas, ensure_ascii=False, indent=1), encoding="utf-8")

    resultado = {
        "ultimos_14_dias": calcular(corridas, args.hasta, args.dias),
        "periodo_e1_6_al_13_nov": calcular(
            corridas, _fecha("2026-11-13T23:59:59+00:00"), 7),
    }
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    r = resultado["ultimos_14_dias"]
    print(f"Disponibilidad {r['ventana']['desde_utc'][:16]}..{r['ventana']['hasta_utc'][:16]}: "
          f"{r['disponibilidad_pct']}% (éxito por corrida {r['tasa_exito_corridas_pct']}%, MTBF {r['mtbf_horas']} h, "
          f"MTTR {r['mttr_horas']} h, fallas {r['episodios_de_falla']})")
    return resultado


if __name__ == "__main__":
    main()
