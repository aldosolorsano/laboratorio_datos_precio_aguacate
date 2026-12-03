"""Experimento factorial sobre el extractor del observatorio (Análisis Estadístico, U4).

Ruta ingeniería del proyecto: ¿qué configuración procesa la capa bronce de SNIIM más
rápido y sin errores? Se corre contra una COPIA LOCAL congelada de las páginas HTML
ya capturadas (nunca contra el sitio del SNIIM).

Factores (nivel bajo −1 / alto +1):
  A · procesos   : 1 vs. 4 procesos en paralelo para leer los HTML
  B · parser     : lxml vs. html.parser (BeautifulSoup)
  C · formato    : CSV vs. Parquet al escribir el resultado
  D · tipos      : float64/object vs. float32/category (solo en el 2⁴⁻¹)
Respuestas: tiempo total en segundos y tasa de error (páginas cuyo número de filas no
coincide con la referencia).

Diseños:
  1. Factorial 2³ completo · 3 réplicas · orden aleatorio dentro de cada réplica ·
     bloque = réplica (controla la deriva térmica y la carga de la máquina).
  2. Dos factores con interacción: procesos {1, 2, 4, 8} × parser {lxml, html.parser}.
  3. 2⁴ completo vs. 2⁴⁻¹ fraccionado (D = ABC, resolución IV): matrices, alias y
     ahorro; el fraccionado se corre para comparar sus efectos con los del 2³.
  4. Corrida de confirmación de la combinación óptima contra el intervalo de
     predicción del modelo.

Salida: data/oro/experimento/
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import shutil
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from bs4 import BeautifulSoup
from lxml import html as lxml_html
from scipy import stats
from statsmodels.formula.api import ols
from statsmodels.stats.anova import anova_lm

ROOT = Path(__file__).resolve().parent.parent
MUESTRA = ROOT / "data" / "bronce" / "sniim" / "2026-11-09"
OUT = ROOT / "data" / "oro" / "experimento"
SEMILLA = 4434
NIVELES = {
    "procesos": {-1: 1, 1: 4},
    "parser": {-1: "lxml", 1: "html.parser"},
    "formato": {-1: "csv", 1: "parquet"},
    "tipos": {-1: "float64", 1: "float32"},
}
COLUMNAS = ["fecha", "presentacion", "origen", "mercado", "minimo", "maximo", "frecuente", "obs"]


# ------------------------------------------------------------------ extractor
def filas_lxml(texto: str) -> list[tuple]:
    pagina = lxml_html.fromstring(texto)
    tabla = pagina.xpath('//table[@id="tblResultados"]')[0]
    return [tuple(" ".join(td.text_content().split()) for td in tds)
            for tds in (tr.xpath('./td[@class="Datos2"]') for tr in tabla.xpath(".//tr"))
            if len(tds) == 8]


def filas_bs4(texto: str) -> list[tuple]:
    sopa = BeautifulSoup(texto, "html.parser")
    tabla = sopa.find("table", id="tblResultados")
    filas = []
    for tr in tabla.find_all("tr"):
        tds = tr.find_all("td", class_="Datos2", recursive=False)
        if len(tds) == 8:
            filas.append(tuple(" ".join(td.get_text().split()) for td in tds))
    return filas


def procesar_archivo(args: tuple[str, str]) -> list[tuple]:
    ruta, parser = args
    texto = Path(ruta).read_text(encoding="utf-8")
    return filas_lxml(texto) if parser == "lxml" else filas_bs4(texto)


def a_tabla(filas: list[tuple], tipos: str) -> pd.DataFrame:
    df = pd.DataFrame(filas, columns=COLUMNAS)
    for c in ("minimo", "maximo", "frecuente"):
        df[c] = pd.to_numeric(df[c].str.replace(",", "", regex=False), errors="coerce")
    if tipos == "float32":
        df = df.astype({"minimo": "float32", "maximo": "float32", "frecuente": "float32",
                        "presentacion": "category", "origen": "category", "mercado": "category"})
    return df


def corrida(archivos: list[Path], procesos: int, parser: str, formato: str,
            tipos: str, referencia: dict[str, int], destino: Path) -> dict:
    """Una ejecución completa: leer HTML → tabla → escribir. Devuelve tiempo y errores."""
    tareas = [(str(a), parser) for a in archivos]
    t0 = time.perf_counter()
    if procesos == 1:
        resultados = [procesar_archivo(t) for t in tareas]
    else:
        with ProcessPoolExecutor(max_workers=procesos) as pool:
            resultados = list(pool.map(procesar_archivo, tareas, chunksize=2))
    df = a_tabla([f for r in resultados for f in r], tipos)
    salida = destino / f"salida.{formato}"
    if formato == "csv":
        df.to_csv(salida, index=False)
    else:
        df.to_parquet(salida, index=False)
    tiempo = time.perf_counter() - t0
    errores = sum(len(r) != referencia[a.name] for r, a in zip(resultados, archivos))
    return {"tiempo_s": tiempo, "paginas": len(archivos), "filas": len(df),
            "paginas_con_error": errores, "tasa_error_pct": 100 * errores / len(archivos)}


# -------------------------------------------------------------------- diseños
def matriz_2k(factores: list[str]) -> pd.DataFrame:
    return pd.DataFrame(list(itertools.product([-1, 1], repeat=len(factores))),
                        columns=factores)


def fraccion_2k1(factores: list[str]) -> pd.DataFrame:
    """2^(4-1) con generador D = ABC  (relación de definición I = ABCD)."""
    base = matriz_2k(factores[:3])
    base[factores[3]] = base[factores[0]] * base[factores[1]] * base[factores[2]]
    return base


def alias_2k1(letras: str = "ABCD") -> list[dict]:
    """Alias del 2⁴⁻¹ con I = ABCD: cada efecto se multiplica por la palabra ABCD."""
    def producto(a, b):
        return "".join(sorted(set(a) ^ set(b))) or "I"
    efectos = [("".join(c)) for r in range(1, 5) for c in itertools.combinations(letras, r)]
    vistos, tabla = set(), []
    for e in efectos:
        if e in vistos or e == letras:
            continue
        socio = producto(e, letras)
        vistos.update({e, socio})
        tabla.append({"efecto": e, "confundido_con": socio})
    return tabla


def ejecutar_diseno(diseno: pd.DataFrame, replicas: int, archivos, referencia, tmp,
                    nombre: str, rng) -> pd.DataFrame:
    filas = []
    for replica in range(1, replicas + 1):
        orden = rng.permutation(len(diseno))     # aleatorización dentro del bloque
        for posicion, i in enumerate(orden, start=1):
            nivel = diseno.iloc[i]
            cfg = {f: NIVELES[f][int(nivel[f])] for f in diseno.columns}
            r = corrida(archivos, cfg.get("procesos", 1), cfg.get("parser", "lxml"),
                        cfg.get("formato", "csv"), cfg.get("tipos", "float64"), referencia, tmp)
            filas.append({"diseno": nombre, "bloque": replica, "orden_en_bloque": posicion,
                          "tratamiento": int(i), **{f: int(nivel[f]) for f in diseno.columns},
                          **{f"{f}_nivel": cfg[f] for f in diseno.columns}, **r})
            print(f"  [{nombre}] bloque {replica} corrida {posicion}/{len(diseno)}: "
                  f"{cfg} → {r['tiempo_s']:.2f} s", flush=True)
    return pd.DataFrame(filas)


# ------------------------------------------------------------------- análisis
def supuestos(modelo, grupos: pd.Series) -> dict:
    res = modelo.resid
    return {
        "shapiro_p": float(stats.shapiro(res).pvalue),
        "levene_p": float(stats.levene(*[res[grupos == g] for g in grupos.unique()],
                                       center="median").pvalue),
        "normalidad_ok": bool(stats.shapiro(res).pvalue >= 0.05),
    }


def efectos_en_segundos(datos: pd.DataFrame, factores: list[str]) -> dict:
    """Efecto principal = media en nivel alto − media en nivel bajo, en segundos."""
    return {f: float(datos.loc[datos[f] == 1, "tiempo_s"].mean() - datos.loc[datos[f] == -1, "tiempo_s"].mean())
            for f in factores}


def analizar_2k(datos: pd.DataFrame, factores: list[str], respuesta: str,
                fraccionado: bool = False) -> dict:
    """ANOVA de efectos fijos con bloques; escala elegida por los supuestos.

    En el 2⁴⁻¹ solo son estimables los efectos principales y una interacción doble
    por cada par de alias (AB=CD, AC=BD, AD=BC); ajustar todas las interacciones
    duplicaría términos idénticos.
    """
    datos = datos.copy()
    datos["log_t"] = np.log(datos[respuesta])
    grupos = datos[factores].astype(str).agg("".join, axis=1)
    if fraccionado:
        a = factores[0]
        termino = " + ".join([f"C({f}, Sum)" for f in factores]
                             + [f"C({a}, Sum):C({f}, Sum)" for f in factores[1:]])
    else:
        termino = " * ".join(f"C({f}, Sum)" for f in factores)
    resultados = {}
    for etiqueta, y in (("original", respuesta), ("log", "log_t")):
        m = ols(f"{y} ~ {termino} + C(bloque)", data=datos).fit()
        resultados[etiqueta] = (m, supuestos(m, grupos))
    # Se elige la escala que mejor cumple ambos supuestos (normalidad y varianza
    # constante): la de mayor min(p Shapiro, p Levene). Los tiempos de cómputo suelen
    # tener error multiplicativo, y entonces el log corrige ambos.
    def peor_p(etiqueta):
        sup = resultados[etiqueta][1]
        return min(sup["shapiro_p"], sup["levene_p"])
    usar = max(("original", "log"), key=peor_p)
    modelo, sup = resultados[usar]
    tabla = anova_lm(modelo, typ=2)
    efectos = {}
    for r in range(1, (2 if fraccionado else len(factores)) + 1):
        for combo in itertools.combinations(factores, r):
            signo = datos[list(combo)].prod(axis=1)
            y = datos["log_t" if usar == "log" else respuesta]
            efectos[":".join(combo)] = float(y[signo == 1].mean() - y[signo == -1].mean())
    anova = {str(k): {"gl": float(v["df"]), "suma_cuadrados": float(v["sum_sq"]),
                      "F": None if pd.isna(v["F"]) else float(v["F"]),
                      "p": None if pd.isna(v["PR(>F)"]) else float(v["PR(>F)"])}
             for k, v in tabla.iterrows()}
    medias = datos.groupby(factores)[respuesta].agg(["mean", "std", "count"]).reset_index()
    optimo = medias.loc[medias["mean"].idxmin()]
    return {"escala": usar, "anova": anova, "efectos": efectos, "supuestos": sup,
            "supuestos_escala_original": resultados["original"][1],
            "supuestos_escala_log": resultados["log"][1],
            "r2": float(modelo.rsquared),
            "medias": medias.to_dict(orient="records"),
            "optimo": {f: int(optimo[f]) for f in factores} | {"tiempo_medio_s": float(optimo["mean"])},
            "_modelo": modelo}


def analizar_dos_factores(datos: pd.DataFrame) -> dict:
    datos = datos.assign(log_t=np.log(datos["tiempo_s"]))
    m = ols("log_t ~ C(procesos_nivel) * C(parser_nivel) + C(bloque)", data=datos).fit()
    tabla = anova_lm(m, typ=2)
    grupos = datos["procesos_nivel"].astype(str) + datos["parser_nivel"]
    medias = datos.groupby(["procesos_nivel", "parser_nivel"])["tiempo_s"].mean().unstack()
    return {
        "anova_log_tiempo": {str(k): {"gl": float(v["df"]),
                                      "F": None if pd.isna(v["F"]) else float(v["F"]),
                                      "p": None if pd.isna(v["PR(>F)"]) else float(v["PR(>F)"])}
                             for k, v in tabla.iterrows()},
        "supuestos": supuestos(m, grupos),
        "medias_tiempo_s": {str(k): v for k, v in medias.round(3).to_dict(orient="index").items()},
        "aceleracion_4_vs_1": {p: float(medias.loc[1, p] / medias.loc[4, p]) for p in medias.columns},
    }


def grafica_interaccion(datos: pd.DataFrame, x: str, traza: str, titulo: str, archivo: Path):
    medias = datos.groupby([f"{x}_nivel", f"{traza}_nivel"])["tiempo_s"].mean().reset_index()
    fig = go.Figure()
    colores = ["#2f7d4f", "#c0632b", "#3b6ea8", "#8a5aa8"]
    for i, (nivel, g) in enumerate(medias.groupby(f"{traza}_nivel")):
        fig.add_scatter(x=g[f"{x}_nivel"].astype(str), y=g["tiempo_s"], mode="lines+markers",
                        name=f"{traza} = {nivel}", line=dict(color=colores[i % 4], width=3),
                        marker=dict(size=9))
    fig.update_layout(title=titulo, xaxis_title=x, yaxis_title="Tiempo medio (s)",
                      template="plotly_white", font=dict(family="Inter, system-ui, sans-serif"),
                      legend=dict(orientation="h", y=-0.2), margin=dict(t=60, l=60, r=20, b=50))
    fig.write_html(archivo, include_plotlyjs="cdn", full_html=False)


def ejecutar(replicas: int = 3, confirmaciones: int = 5, muestra: Path = MUESTRA,
             out: Path = OUT) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEMILLA)
    archivos = sorted(muestra.glob("*.html"))
    referencia = {a.name: len(procesar_archivo((str(a), "lxml"))) for a in archivos}
    tmp = Path(tempfile.mkdtemp(prefix="experimento_"))
    print(f"Copia local: {len(archivos)} páginas, {sum(referencia.values())} filas")
    try:
        procesar_archivo((str(archivos[0]), "html.parser"))   # calentamiento de caché
        fac3 = ["procesos", "parser", "formato"]
        d3 = ejecutar_diseno(matriz_2k(fac3), replicas, archivos, referencia, tmp, "2^3", rng)
        dos = pd.DataFrame(list(itertools.product([1, 2, 4, 8], ["lxml", "html.parser"])),
                           columns=["procesos", "parser"])
        filas_dos = []
        for bloque in range(1, replicas + 1):
            for posicion, i in enumerate(rng.permutation(len(dos)), start=1):
                p, parser = dos.iloc[i]
                r = corrida(archivos, int(p), parser, "csv", "float64", referencia, tmp)
                filas_dos.append({"diseno": "dos_factores", "bloque": bloque,
                                  "orden_en_bloque": posicion, "procesos_nivel": int(p),
                                  "parser_nivel": parser, **r})
                print(f"  [dos factores] bloque {bloque} {posicion}/8: {p} proc, {parser} → "
                      f"{r['tiempo_s']:.2f} s", flush=True)
        d2 = pd.DataFrame(filas_dos)
        fac4 = ["procesos", "parser", "formato", "tipos"]
        frac = fraccion_2k1(fac4)
        dfrac = ejecutar_diseno(frac, 2, archivos, referencia, tmp, "2^(4-1)", rng)

        a3 = analizar_2k(d3, fac3, "tiempo_s")
        afrac = analizar_2k(dfrac, fac4, "tiempo_s", fraccionado=True)
        optimo = a3["optimo"]
        cfg = {f: NIVELES[f][optimo[f]] for f in fac3}
        conf = [corrida(archivos, cfg["procesos"], cfg["parser"], cfg["formato"], "float64",
                        referencia, tmp)["tiempo_s"] for _ in range(confirmaciones)]
        modelo = a3.pop("_modelo")
        afrac.pop("_modelo")
        nuevo = pd.DataFrame([{**optimo, "bloque": 1}])
        pred = modelo.get_prediction(nuevo).summary_frame(alpha=0.05)
        transformar = np.exp if a3["escala"] == "log" else (lambda v: v)
        intervalo = [float(transformar(pred["obs_ci_lower"].iloc[0])),
                     float(transformar(pred["obs_ci_upper"].iloc[0]))]
        peor = max(a3["medias"], key=lambda m: m["mean"])
        confirmacion = {
            "configuracion": cfg,
            "tiempos_s": conf,
            "media_s": float(np.mean(conf)),
            "prediccion_modelo_s": float(transformar(pred["mean"].iloc[0])),
            "intervalo_prediccion_95_s": intervalo,
            "dentro_del_intervalo": bool(intervalo[0] <= np.mean(conf) <= intervalo[1]),
            "mejora_vs_peor_pct": float(100 * (1 - np.mean(conf) / peor["mean"])),
            "mejora_vs_base_pct": None,
        }
        base = next(m for m in a3["medias"]
                    if (m["procesos"], m["parser"], m["formato"]) == (-1, -1, -1))
        confirmacion["mejora_vs_base_pct"] = float(100 * (1 - np.mean(conf) / base["mean"]))

        corridas = pd.concat([d3, d2, dfrac], ignore_index=True)
        corridas.to_csv(out / "corridas.csv", index=False)
        grafica_interaccion(d3, "procesos", "parser", "Interacción procesos × parser (2³)",
                            out / "interaccion_2k.html")
        grafica_interaccion(d2, "procesos", "parser",
                            "Dos factores: procesos (4 niveles) × parser", out / "interaccion_dos_factores.html")

        efectos_frac = efectos_en_segundos(dfrac, fac4)
        resultados = {
            "_meta": {
                "generado_utc": pd.Timestamp.now(tz="UTC").isoformat(),
                "muestra": muestra.name,
                "paginas": len(archivos), "filas_referencia": sum(referencia.values()),
                "nucleos_cpu": os.cpu_count(), "semilla": SEMILLA, "replicas": replicas,
                "niveles": {f: {str(k): v for k, v in n.items()} for f, n in NIVELES.items()},
            },
            "factorial_2k": a3,
            "dos_factores": analizar_dos_factores(d2),
            "completo_vs_fraccionado": {
                "matriz_2_4": matriz_2k(fac4).to_dict(orient="records"),
                "matriz_2_4_1": frac.to_dict(orient="records"),
                "generador": "D = ABC", "relacion_definicion": "I = ABCD", "resolucion": "IV",
                "alias": alias_2k1(),
                "corridas_completo": 16, "corridas_fraccionado": 8,
                "ahorro_pct": 50.0,
                "efectos_principales_fraccionado_s": efectos_frac,
                "efectos_principales_2k_s": efectos_en_segundos(d3, fac3),
                "nota_comparacion": (
                    "Efectos en segundos (media en nivel alto − media en nivel bajo). En el "
                    "2⁴⁻¹ cada efecto principal está confundido con una interacción triple "
                    "(A=BCD…); si esas triples no son despreciables, el fraccionado sesga "
                    "los efectos principales."),
                "analisis_fraccionado": afrac,
            },
            "confirmacion": confirmacion,
            "tasa_error_max_pct": float(corridas["tasa_error_pct"].max()),
        }
        (out / "resultados_experimento.json").write_text(
            json.dumps(resultados, ensure_ascii=False, indent=2, default=float), encoding="utf-8")
        return resultados
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replicas", type=int, default=3)
    parser.add_argument("--confirmaciones", type=int, default=5)
    args = parser.parse_args()
    r = ejecutar(args.replicas, args.confirmaciones)
    k = r["factorial_2k"]
    print(f"\n2³ (escala {k['escala']}, R²={k['r2']:.3f}) · óptimo {r['confirmacion']['configuracion']}")
    for nombre, v in k["anova"].items():
        if v["p"] is not None:
            print(f"  {nombre:45s} F={v['F']:.1f} p={v['p']:.3g}")
    c = r["confirmacion"]
    print(f"Confirmación: {c['media_s']:.2f} s (predicho {c['prediccion_modelo_s']:.2f}, "
          f"IP95 {c['intervalo_prediccion_95_s'][0]:.2f}–{c['intervalo_prediccion_95_s'][1]:.2f}) · "
          f"mejora vs base {c['mejora_vs_base_pct']:.1f} % · errores {r['tasa_error_max_pct']} %")
