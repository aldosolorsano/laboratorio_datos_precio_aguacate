"""Índice estacional mensual del precio mayorista (apoyo a la decisión de corte diferido).

En la entrevista de E0 el productor explicó que su decisión central es cuándo cortar:
la fruta aguanta 2–3 semanas en el árbol. Este módulo mide si hay meses
sistemáticamente caros o baratos.

Método (descomposición clásica por razón a la media móvil):
  1. Precio nacional diario = mediana del precio frecuente de todas las centrales.
  2. Mediana mensual y media móvil centrada de 12 meses (tendencia-ciclo).
  3. Índice = 100 × precio del mes / tendencia. 100 = mes típico; 120 = 20 % arriba.
  4. Kruskal-Wallis entre meses (no supone normalidad) para saber si el patrón es
     más que ruido. Se reporta cuántos años respaldan cada mes.

Salida: data/oro/estacionalidad.json
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
CURADO = ROOT / "data" / "curado" / "precios_aguacate_mexico.csv"
SALIDA = ROOT / "data" / "oro" / "estacionalidad.json"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def indice_mensual(curado: pd.DataFrame) -> pd.DataFrame:
    curado = curado.assign(fecha=pd.to_datetime(curado["fecha"]))
    diario = curado.groupby("fecha")["frecuente_mxn_kg"].median()
    # Solo el tramo continuo (sin meses vacíos), para que la media móvil sea válida.
    mensual = diario.groupby(diario.index.to_period("M")).median()
    ordinal = pd.Series([p.ordinal for p in mensual.index], index=mensual.index)
    completos = ordinal.diff().ne(1).cumsum()
    tramo = completos.value_counts().idxmax()
    mensual = mensual[completos == tramo]
    tabla = mensual.rename("precio").to_frame()
    tabla["tendencia"] = tabla["precio"].rolling(12, center=True, min_periods=6).mean()
    tabla["indice"] = 100 * tabla["precio"] / tabla["tendencia"]
    tabla["mes"] = tabla.index.month
    return tabla.dropna()


def ejecutar(curado_csv: Path = CURADO, salida: Path = SALIDA) -> dict:
    tabla = indice_mensual(pd.read_csv(curado_csv, usecols=["fecha", "frecuente_mxn_kg"]))
    por_mes = tabla.groupby("mes")["indice"].agg(["mean", "min", "max", "count"])
    grupos = [g.to_numpy() for _, g in tabla.groupby("mes")["indice"]]
    kw = stats.kruskal(*grupos)
    caro, barato = int(por_mes["mean"].idxmax()), int(por_mes["mean"].idxmin())
    resultado = {
        "periodo": f"{tabla.index.min()} a {tabla.index.max()}",
        "meses_observados": int(len(tabla)),
        "indice_por_mes": {MESES[m - 1]: {"promedio": round(f["mean"], 1), "minimo": round(f["min"], 1),
                                          "maximo": round(f["max"], 1), "anios": int(f["count"])}
                           for m, f in por_mes.iterrows()},
        "mes_mas_caro": MESES[caro - 1],
        "mes_mas_barato": MESES[barato - 1],
        "kruskal_wallis": {"H": float(kw.statistic), "p": float(kw.pvalue)},
        "significativo": bool(kw.pvalue < 0.05),
        "serie": [{"mes": str(i), "precio": round(r.precio, 2), "indice": round(r.indice, 1)}
                  for i, r in tabla.iterrows()],
    }
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    return resultado


if __name__ == "__main__":
    r = ejecutar()
    m = r["indice_por_mes"]
    print(f"Más caro: {r['mes_mas_caro']} ({m[r['mes_mas_caro']]['promedio']}) · "
          f"más barato: {r['mes_mas_barato']} ({m[r['mes_mas_barato']]['promedio']}) · "
          f"Kruskal-Wallis p = {r['kruskal_wallis']['p']:.4f} · {r['meses_observados']} meses")
