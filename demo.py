"""Demo en vivo del Demo Day: datos que llegan → puerta de calidad → tablero.

    python demo.py              # flujo completo (~1–2 min)
    python demo.py --sin-red    # sin internet: usa las últimas capturas guardadas
    python demo.py --no-abrir   # no abre el navegador al final

Pasos:
  1. Captura en vivo de SNIIM (última semana) y Mastodon. Si una fuente no responde,
     la demo lo dice y sigue con la última captura válida (plan B dentro del flujo).
  2. Puerta de calidad: se inyecta a propósito una cotización defectuosa
     (mínimo > máximo) y se muestra cómo pandera la manda a cuarentena con su motivo.
  3. Pipeline real bronce → plata → oro → curado, pronósticos y tablero regenerado.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

VERDE, AMBAR, ROJO, GRIS, NEGRITA, FIN = "\033[32m", "\033[33m", "\033[31m", "\033[90m", "\033[1m", "\033[0m"


def titulo(n: int, texto: str) -> None:
    print(f"\n{NEGRITA}{'━' * 70}\n  {n}. {texto}\n{'━' * 70}{FIN}")


def paso(texto: str, ok: bool | None = True) -> None:
    marca = {True: f"{VERDE}✔{FIN}", False: f"{AMBAR}⚠{FIN}", None: f"{GRIS}·{FIN}"}[ok]
    print(f"  {marca} {texto}")


def correr(args: list[str], limite: int, entorno: dict | None = None) -> tuple[bool, str]:
    try:
        r = subprocess.run([sys.executable, *args], capture_output=True, text=True, timeout=limite,
                           env={**os.environ, **(entorno or {})})
        return r.returncode == 0, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return False, f"sin respuesta en {limite} s"


def capturar(sin_red: bool) -> None:
    titulo(1, "Los datos llegan: captura en vivo")
    if sin_red:
        paso("Modo sin red: se usan las capturas ya guardadas en la capa bronce", None)
        return
    t0 = time.perf_counter()
    desde = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    paso(f"SNIIM: consultando cotizaciones desde {desde} (robots.txt verificado, 3 s entre acciones)…", None)
    ok, salida = correr(["src/extractores/sniim.py"], 150, {"SNIIM_DESDE": desde, "SNIIM_VENTANA_DIAS": "10"})
    ultima = [linea for linea in salida.splitlines() if linea.strip()][-1:] or [""]
    paso(f"SNIIM → {ultima[0]}" if ok else f"SNIIM no respondió ({ultima[0][:80]}). Seguimos con la última captura válida.", ok)
    ok, salida = correr(["src/extractores/redes_sociales.py"], 90)
    paso(f"Mastodon → {salida.splitlines()[0] if salida else ''}" if ok else "Mastodon no respondió; se usa la última captura.", ok)
    paso(f"Captura terminada en {time.perf_counter() - t0:.0f} s", None)


def puerta_de_calidad() -> None:
    titulo(2, "La puerta de calidad decide qué entra")
    from pipeline import e3

    original = e3.leer_capturas

    def con_defecto(*a, **k):
        consultas, cotizaciones, total = original(*a, **k)
        fila, ruta = next(iter(cotizaciones.items()))
        defectuosa = (fila[0], fila[1], fila[2], "DEMO · registro defectuoso inyectado",
                      "99.00", "10.00", "50.00", "")
        cotizaciones[defectuosa] = ruta
        return consultas, cotizaciones, total + 1

    e3.leer_capturas = con_defecto
    try:
        plata, cuarentena, _ = e3.limpiar_optimizado(Path("data/bronce"))
    finally:
        e3.leer_capturas = original
    paso(f"{len(plata):,} cotizaciones aceptadas tras validar tipos, rangos, claves únicas y mínimo ≤ frecuente ≤ máximo")
    paso(f"{len(cuarentena)} registros apartados en cuarentena (nunca se borran en silencio):", None)
    for fila in cuarentena.itertuples():
        color = ROJO if fila.mercado.startswith("DEMO") else GRIS
        print(f"      {color}{fila.fecha} · {fila.mercado[:42]:42s} → {fila.motivo}{FIN}")
    inyectado = cuarentena["mercado"].str.startswith("DEMO").any()
    paso("El registro defectuoso inyectado fue rechazado con su motivo" if inyectado
         else "¡El registro defectuoso NO fue rechazado!", inyectado)


def actualizar(abrir: bool) -> None:
    titulo(3, "Se actualiza todo el observatorio")
    for args, texto in ((["-m", "pipeline.e1"], "Capas plata y oro (precios semanales)"),
                        (["-m", "pipeline.e3"], "Dataset curado CSV + Parquet con linaje SHA-256"),
                        (["-m", "laboratorio.pronostico"], "Cuatro modelos reentrenados y elegidos por su error"),
                        (["-m", "laboratorio.estacionalidad"], "Índice estacional mensual"),
                        (["-m", "laboratorio.multivariado"], "Mapa de centrales (PCA + MANOVA)"),
                        (["-m", "laboratorio.tablero"], "Tablero regenerado")):
        t0 = time.perf_counter()
        ok, salida = correr(args, 300)
        paso(f"{texto} ({time.perf_counter() - t0:.1f} s)", ok)
        if not ok:
            print(f"{ROJO}{salida[-600:]}{FIN}")
            return
    evaluacion = json.loads(Path("data/oro/pronostico/evaluacion.json").read_text(encoding="utf-8"))
    print()
    for r in evaluacion:
        if r.get("proyeccion"):
            s4 = r["proyeccion"][3]
            print(f"  {NEGRITA}{r['mercado'].split(':')[1].strip()[:40]:40s}{FIN} en 4 semanas: "
                  f"${s4['precio']:.2f}/kg (IC95 ${s4['inferior_95']:.2f}–${s4['superior_95']:.2f}) · {r['ganador_mae']}")
    tablero = ROOT / "docs" / "index.html"
    paso(f"Tablero listo: {tablero}")
    if abrir:
        webbrowser.open(tablero.as_uri())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sin-red", action="store_true", help="no capturar; usar bronce guardado")
    parser.add_argument("--no-abrir", action="store_true", help="no abrir el navegador")
    args = parser.parse_args()
    inicio = time.perf_counter()
    print(f"{NEGRITA}🥑 Observatorio del Aguacate Hass · demo en vivo{FIN}")
    capturar(args.sin_red)
    puerta_de_calidad()
    actualizar(not args.no_abrir)
    print(f"\n{VERDE}{NEGRITA}Demo completa en {time.perf_counter() - inicio:.0f} s{FIN}\n")


if __name__ == "__main__":
    main()
