"""Criterio del Sello TDL: un tercero clona el repositorio y obtiene los mismos resultados.

Clona el commit actual (HEAD) en una carpeta temporal, corre el flujo completo desde la
capa bronce versionada y compara, archivo por archivo, los artefactos deterministas con
los de este equipo. Se comparan hashes SHA-256 del contenido normalizado: se quitan
solo los campos que registran la hora de ejecución.

Uso: python tools/reproducibilidad.py   →  calidad/reproducibilidad.json
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PASOS = [["-m", "pipeline.e1"], ["-m", "pipeline.e3"],
         ["-m", "laboratorio.pronostico"], ["-m", "laboratorio.estacionalidad"],
         ["-m", "laboratorio.multivariado"]]
ARTEFACTOS = [
    "data/plata/precios_sniim.csv",
    "data/cuarentena/precios_sniim.csv",
    "data/oro/precios_semanales.csv",
    "data/oro/cotizaciones.csv",
    "data/oro/pronostico/evaluacion.json",
    "data/oro/estacionalidad.json",
    "data/oro/multivariado/resultados_multivariados.json",
    "data/oro/multivariado/matriz_mercados.csv",
]
CAMPOS_DE_TIEMPO = {"generado_utc", "_procesado_utc", "fuente"}


def _sin_tiempo(obj):
    if isinstance(obj, dict):
        return {k: _sin_tiempo(v) for k, v in obj.items() if k not in CAMPOS_DE_TIEMPO}
    if isinstance(obj, list):
        return [_sin_tiempo(v) for v in obj]
    if isinstance(obj, float):
        return round(obj, 6)
    return obj


def huella(ruta: Path) -> str | None:
    if not ruta.exists():
        return None
    if ruta.suffix == ".json":
        contenido = json.dumps(_sin_tiempo(json.loads(ruta.read_text(encoding="utf-8"))),
                               sort_keys=True).encode()
    else:
        contenido = ruta.read_bytes()
    return hashlib.sha256(contenido).hexdigest()


def correr(directorio: Path) -> None:
    for paso in PASOS:
        subprocess.run([sys.executable, *paso], cwd=directorio, check=True,
                       capture_output=True, text=True)


def ejecutar(salida: Path = ROOT / "calidad" / "reproducibilidad.json") -> dict:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                            text=True, check=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix="clon_limpio_"))
    try:
        subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", str(ROOT), str(tmp / "repo")],
                       check=True)
        clon = tmp / "repo"
        subprocess.run(["git", "checkout", "--quiet", commit], cwd=clon, check=True)
        correr(ROOT)   # resultados del equipo desde el mismo commit
        correr(clon)   # resultados del tercero
        comparacion = []
        for art in ARTEFACTOS:
            a, b = huella(ROOT / art), huella(clon / art)
            comparacion.append({"artefacto": art, "sha256_equipo": a, "sha256_clon": b,
                                "coincide": a is not None and a == b})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    iguales = sum(c["coincide"] for c in comparacion)
    resultado = {
        "fecha_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "commit": commit,
        "pasos": [" ".join(p) for p in PASOS],
        "artefactos_comparados": len(comparacion),
        "coinciden": iguales,
        "coinciden_pct": round(100 * iguales / len(comparacion), 1),
        "detalle": comparacion,
    }
    salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    return resultado


if __name__ == "__main__":
    r = ejecutar()
    print(f"Reproducibilidad (commit {r['commit'][:7]}): {r['coinciden']}/{r['artefactos_comparados']} "
          f"artefactos idénticos ({r['coinciden_pct']} %)")
    for c in r["detalle"]:
        print(f"  {'✓' if c['coincide'] else '✗'} {c['artefacto']}")
