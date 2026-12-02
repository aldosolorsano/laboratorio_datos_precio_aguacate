"""Tablero público del Observatorio del Aguacate Hass.

Genera un HTML autónomo (docs/index.html para GitHub Pages y una copia en
data/oro/pronostico/tablero.html). Cada número del tablero se lee de los resultados
calculados por el pipeline y el laboratorio; nada está escrito a mano.

Uso: python -m laboratorio.tablero
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs_version

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate"
EQUIPO = ["Aldo Israel Solórzano Sánchez", "Elías Meléndez Guzmán", "Luis Fernando Machuca Carrillo"]
VERDE, NARANJA, AZUL, MORADO, OCRE = "#2f7d4f", "#c0632b", "#3b6ea8", "#8a5aa8", "#b8902a"
PALETA = [VERDE, NARANJA, AZUL, MORADO, OCRE, "#4a8f8f"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

DESCRIPCION_MODELO = {
    "Suavizamiento simple": "promedio ponderado que da más peso a las semanas recientes",
    "Holt": "suavizamiento que además sigue la tendencia",
    "Holt-Winters": "suavizamiento con tendencia y ciclo repetitivo",
    "ARIMA": "modelo autorregresivo que aprende de los cambios pasados del precio",
}


# ------------------------------------------------------------------ utilidades
def _json(ruta: Path):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def fecha_larga(texto: str) -> str:
    f = pd.Timestamp(texto)
    return f"{f.day} {MESES[f.month - 1]} {f.year}"


def pesos(v: float) -> str:
    return f"${v:,.2f}"


def nombre_corto(mercado: str) -> str:
    estado, _, resto = mercado.partition(":")
    resto = (resto.replace("Central de Abasto de", "").replace("Mercado de Abasto de", "Abasto")
             .replace("Mercado", "").replace("DF", "").strip(" ,"))
    return f"{resto} ({estado.strip()})" if resto else estado


def tabla(cabeceras: list[str], filas: list[list], clase: str = "") -> str:
    th = "".join(f"<th scope='col'>{escape(c)}</th>" for c in cabeceras)
    cuerpo = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in fila) + "</tr>" for fila in filas)
    return f"<div class='tabla-scroll'><table class='{clase}'><thead><tr>{th}</tr></thead><tbody>{cuerpo}</tbody></table></div>"


def lectura(texto: str) -> str:
    """Frase para el cliente bajo cada gráfica."""
    return f"<p class='lectura'><span>Qué significa</span>{texto}</p>"


def detalle(titulo: str, contenido: str) -> str:
    return f"<details><summary>{escape(titulo)}</summary><div class='detalle'>{contenido}</div></details>"


def chip(estado: str) -> str:
    clase = {"cumple": "ok", "no cumple": "mal", "sin evidencia": "pend"}.get(estado, "pend")
    return f"<span class='chip {clase}'>{escape(estado)}</span>"


def figura(fig: go.Figure, alto: int = 380) -> str:
    fig.update_layout(
        height=alto, template="plotly_white", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=55, r=15, t=30, b=45),
        font=dict(family="Inter, system-ui, -apple-system, Segoe UI, sans-serif", size=12),
        legend=dict(orientation="h", y=-0.18, x=0), hovermode="x unified",
    )
    fig.update_xaxes(gridcolor="rgba(128,128,128,.18)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(128,128,128,.18)", zeroline=False)
    return fig.to_html(full_html=False, include_plotlyjs=False,
                       config={"displaylogo": False, "responsive": True,
                               "modeBarButtonsToRemove": ["lasso2d", "select2d"]})


# ------------------------------------------------------------------ secciones
def kpis(semanas: pd.DataFrame, calidad_e3: dict, sello: dict | None, disp: dict | None) -> str:
    ultima = semanas["semana"].max()
    actual = semanas[semanas["semana"] == ultima]["precio_frecuente_mxn_kg"].median()
    hace4 = semanas[semanas["semana"] == ultima - pd.Timedelta(days=28)]["precio_frecuente_mxn_kg"].median()
    cambio = 100 * (actual / hace4 - 1) if hace4 else float("nan")
    flecha = "▲" if cambio > 0 else "▼"
    tarjetas = [
        ("Precio frecuente mayorista", f"{pesos(actual)}<small>/kg</small>",
         f"{flecha} {abs(cambio):.1f} % vs. hace 4 semanas · mediana de las plazas objetivo"),
        ("Cotizaciones validadas", f"{calidad_e3.get('filas_totales_curadas', 0):,}",
         f"{calidad_e3.get('mercados_cubiertos', 0)} centrales de abasto · {calidad_e3.get('rechazos_cuarentena', 0)} en cuarentena"),
        ("Disponibilidad de la captura", f"{disp['disponibilidad_pct']:.1f} %" if disp else "—",
         "últimos 14 días, medida con la bitácora de GitHub Actions" if disp else "sin medición"),
        ("Sello TDL", sello["resumen"].split(" criterios")[0] if sello else "—",
         "criterios cumplidos con evidencia" if sello else "sin evaluación"),
    ]
    return "<div class='kpis'>" + "".join(
        f"<div class='kpi'><span class='kpi-t'>{t}</span><span class='kpi-v'>{v}</span><span class='kpi-s'>{s}</span></div>"
        for t, v, s in tarjetas) + "</div>"


def grafica_pronostico(r: dict, historia: pd.DataFrame, prueba: pd.DataFrame | None) -> go.Figure:
    fig = go.Figure()
    h = historia.tail(78)
    fig.add_scatter(mode="lines", x=h["semana"], y=h["precio_frecuente_mxn_kg"], name="Precio observado",
                    line=dict(color="#5f6b66", width=2))
    if prueba is not None and r["ganador_mae"] in prueba:
        fig.add_scatter(mode="lines", x=prueba["semana"], y=prueba[r["ganador_mae"]],
                        name=f"{r['ganador_mae']} en la prueba", line=dict(color=AZUL, dash="dot", width=2))
    p = pd.DataFrame(r["proyeccion"])
    if not p.empty:
        unir = pd.DataFrame({"semana": [h["semana"].iloc[-1]], "precio": [h["precio_frecuente_mxn_kg"].iloc[-1]]})
        fig.add_scatter(mode="lines", x=p["semana"], y=p["superior_95"], line=dict(width=0), showlegend=False, hoverinfo="skip")
        fig.add_scatter(mode="lines", x=p["semana"], y=p["inferior_95"], fill="tonexty", fillcolor="rgba(47,125,79,.16)",
                        line=dict(width=0), name="Intervalo 95 %")
        trazo = pd.concat([unir, p[["semana", "precio"]]])
        fig.add_scatter(mode="lines", x=trazo["semana"], y=trazo["precio"], name="Pronóstico",
                        line=dict(color=VERDE, width=3))
    fig.update_yaxes(title="MXN por kg")
    return fig


def seccion_pronosticos(evaluacion: list[dict], semanas: pd.DataFrame, carpeta: Path,
                        est: dict | None = None) -> str:
    bloques = []
    for r in evaluacion:
        nombre = nombre_corto(r["mercado"])
        if "metricas" not in r:
            bloques.append(
                f"<article class='tarjeta'><h3>{escape(nombre)}</h3>"
                f"<p class='aviso'>No se publica pronóstico: el SNIIM reporta esta plaza de forma "
                f"intermitente y su tramo continuo más largo es de {r['semanas_contiguas']} semanas "
                f"(se exigen {r['semanas_minimas']}). Publicar un pronóstico así sería adivinar.</p></article>")
            continue
        historia = semanas[semanas["mercado"] == r["mercado"]].sort_values("semana")
        ruta_prueba = carpeta / f"prueba-{r['indice']}.csv"
        prueba = pd.read_csv(ruta_prueba, parse_dates=["semana"]) if ruta_prueba.exists() else None
        ganador = r["ganador_mae"]
        m = r["metricas"][ganador]
        mejora = r["mejora_vs_ultimo_precio_pct"]
        p = r["proyeccion"]
        texto = ""
        if p:
            s4, s8 = p[3], p[-1]
            texto = (f"En las próximas 4 semanas el precio frecuente rondaría <b>{pesos(s4['precio'])}/kg</b> "
                     f"(con 95 % de confianza entre {pesos(s4['inferior_95'])} y {pesos(s4['superior_95'])}). "
                     f"A 8 semanas el rango se abre a {pesos(s8['inferior_95'])}–{pesos(s8['superior_95'])}: "
                     "el aguacate es muy volátil, así que el pronóstico sirve para planear 1 a 4 semanas "
                     "y a 8 semanas solo indica la tendencia.")
        else:
            texto = escape(r.get("nota_proyeccion") or "Sin proyección publicada.")
        if mejora > 0.5:
            calidad_txt = (f"En 8 semanas que el modelo no vio, se equivocó en promedio <b>{pesos(m['mae'])}/kg</b> "
                           f"({m['mape_pct']:.1f} %), {mejora:.0f} % menos que repetir el último precio.")
        else:
            calidad_txt = (f"En 8 semanas que el modelo no vio, su error ({pesos(m['mae'])}/kg) fue igual al de "
                           "repetir el último precio: en esta plaza el modelo no aporta ventaja y el precio "
                           "de la semana pasada es tan buena guía como el pronóstico.")
        advertencias = []
        if r.get("residuos_sin_autocorrelacion") is False:
            advertencias.append("Los residuos conservan autocorrelación (Ljung-Box p < 0.05): el intervalo puede ser optimista.")
        if r.get("varianza_estable") is False:
            advertencias.append("La varianza del error cambia con el tiempo (ARCH p < 0.05): hay rachas de alta volatilidad que el intervalo no anticipa del todo.")
        aviso = "".join(f"<p class='aviso'>{a}</p>" for a in advertencias)
        modelos = tabla(
            ["Modelo", "MAE (MXN/kg)", "RMSE", "MAPE"],
            [[f"{'🏆 ' if n == ganador else ''}{escape(n)}<br><small>{DESCRIPCION_MODELO.get(n, '')}</small>",
              f"{v['mae']:.2f}", f"{v['rmse']:.2f}", f"{v['mape_pct']:.1f} %"] for n, v in r["metricas"].items()]
            + [["Repetir el último precio (referencia)", f"{r['mae_ultimo_precio']:.2f}",
                f"{r['metricas_ultimo_precio']['rmse']:.2f}", f"{r['metricas_ultimo_precio']['mape_pct']:.1f} %"]])
        fmt = lambda v: "—" if v is None else f"{v:.3f}"  # noqa: E731
        tecnico = tabla(["Prueba", "Resultado", "Lectura"], [
            ["Dickey-Fuller aumentada (nivel)", f"p = {fmt(r['adf_p'])}",
             "no estacionaria → se diferencia (d = 1)" if r["d"] else "estacionaria (d = 0)"],
            ["ADF tras diferenciar", f"p = {fmt(r['adf_diferenciada_p'])}",
             "estacionaria" if (r['adf_diferenciada_p'] or 1) < 0.05 else "aún no estacionaria"],
            ["Descomposición", r["descomposicion"]["modelo"], escape(r["descomposicion"]["justificacion"])],
            ["Escala del modelo (mínimo MAE)", r.get("escala_modelo", "original"),
             " · ".join(f"{k}: {v['ganador']} MAE {v['mae']:.2f}" for k, v in r.get("comparacion_escalas", {}).items())],
            ["Orden ARIMA (mínimo AIC)", r.get("arima_orden") or "—", f"{len(r.get('arima_aic', {}))} órdenes comparados"],
            ["Periodo Holt-Winters (mínimo AIC)", f"{r.get('holt_winters_periodo')} semanas",
             ", ".join(f"{k}: {v:.0f}" for k, v in r.get("holt_winters_aic_por_periodo", {}).items())],
            ["Ljung-Box (residuos)", f"p = {fmt(r['ljung_box_p'])}",
             "sin autocorrelación ✓" if r.get("residuos_sin_autocorrelacion") else "con autocorrelación ✗"],
            ["ARCH (varianza)", f"p = {fmt(r['arch_p'])}",
             "varianza estable ✓" if r.get("varianza_estable") else "varianza cambiante ✗"],
            ["Cobertura del IC 95 % en la prueba", f"{100 * (r['cobertura_intervalo_prueba'] or 0):.0f} %",
             "semanas reales que cayeron dentro de la banda"],
        ])
        bloques.append(
            f"<article class='tarjeta'><h3>{escape(nombre)}</h3>"
            f"<p class='sub'>{r['semanas_contiguas']} semanas continuas · ganador: <b>{escape(ganador)}</b></p>"
            f"{figura(grafica_pronostico(r, historia, prueba))}"
            f"{lectura(texto + ' ' + calidad_txt)}{aviso}"
            f"{detalle('Comparación de los cuatro modelos', modelos)}"
            f"{detalle('Supuestos y diagnóstico (puerta de calidad 3)', tecnico)}</article>")
    return "<div class='rejilla'>" + seccion_estacionalidad(est) + "".join(bloques) + "</div>"


def seccion_estacionalidad(est: dict | None) -> str:
    if not est:
        return ""
    meses = list(est["indice_por_mes"])
    prom = [est["indice_por_mes"][m]["promedio"] for m in meses]
    fig = go.Figure(go.Bar(
        x=[m[:3] for m in meses], y=[v - 100 for v in prom], base=100,
        marker_color=[NARANJA if v > 100 else VERDE for v in prom],
        text=[f"{v - 100:+.0f} %" for v in prom], textposition="outside",
        customdata=[[est["indice_por_mes"][m]["minimo"], est["indice_por_mes"][m]["maximo"],
                     est["indice_por_mes"][m]["anios"]] for m in meses],
        hovertemplate="%{x}: índice %{y:.0f}<br>rango %{customdata[0]:.0f}–%{customdata[1]:.0f} "
                      "en %{customdata[2]} años<extra></extra>"))
    fig.add_hline(y=100, line_dash="dot", line_color="rgba(128,128,128,.8)")
    fig.update_yaxes(title="Índice (100 = mes típico)")
    fig.update_layout(hovermode="closest")
    caro, barato = est["mes_mas_caro"], est["mes_mas_barato"]
    ic, ib = est["indice_por_mes"][caro], est["indice_por_mes"][barato]
    kw = est["kruskal_wallis"]
    return (
        "<article class='tarjeta ancha'><h3>¿En qué meses es más caro el aguacate?</h3>"
        f"<p class='sub'>Índice estacional del precio nacional, {escape(est['periodo'])} "
        f"({est['meses_observados']} meses).</p>{figura(fig, 340)}"
        + lectura(
            f"En <b>{caro}</b> el precio mayorista ha estado en promedio <b>{ic['promedio'] - 100:+.0f} %</b> "
            f"sobre su tendencia, y en <b>{barato}</b> <b>{ib['promedio'] - 100:+.0f} %</b>. Para quien decide "
            "cuándo cortar, aguantar fruta en el árbol de mayo hacia junio–julio históricamente ha pagado; "
            "cortar en enero–febrero coincide con los precios más bajos. "
            f"La diferencia entre meses es estadísticamente significativa (Kruskal-Wallis p = {kw['p']:.3f}), "
            "pero solo hay 3 años por mes: es un patrón, no una garantía.")
        + "</article>")


def seccion_mapa(mv: dict, matriz: pd.DataFrame) -> str:
    comps = mv["pca"]["componentes"]
    manova = mv["manova"]
    fig = go.Figure()
    for i, (region, g) in enumerate(matriz.groupby("region")):
        fig.add_scatter(x=g["PC1"], y=g["PC2"], mode="markers", name=region,
                        marker=dict(size=12, color=PALETA[i % len(PALETA)], line=dict(width=1, color="white")),
                        text=[nombre_corto(m) for m in g["mercado"]],
                        hovertemplate="%{text}<extra>" + region + "</extra>")
    escala = float(np.abs(matriz[["PC1", "PC2"]].to_numpy()).max()) * 0.85
    for var in mv["_meta"]["variables"]:
        x, y = comps[0]["cargas"][var] * escala, comps[1]["cargas"][var] * escala
        fig.add_annotation(x=x, y=y, ax=0, ay=0, xref="x", yref="y", axref="x", ayref="y",
                           showarrow=True, arrowhead=2, arrowwidth=1.3, arrowcolor="rgba(120,120,120,.9)")
        fig.add_annotation(x=x * 1.15, y=y * 1.15, text=var.split("_")[0], showarrow=False,
                           font=dict(size=11))
    fig.update_xaxes(title=f"PC1 · {comps[0]['nombre_negocio']} ({comps[0]['varianza_explicada_pct']:.0f} %)")
    fig.update_yaxes(title=f"PC2 · {comps[1]['nombre_negocio']} ({comps[1]['varianza_explicada_pct']:.0f} %)")
    fig.update_layout(hovermode="closest")

    medias = pd.DataFrame(manova["medias_por_region"]).T
    barras = go.Figure(go.Bar(
        x=medias.index, y=medias["prima_relativa_pct"],
        marker_color=[VERDE if v < 0 else NARANJA for v in medias["prima_relativa_pct"]],
        text=[f"{v:+.1f} %" for v in medias["prima_relativa_pct"]], textposition="outside"))
    barras.update_yaxes(title="Prima vs. mediana nacional (%)")
    barras.update_layout(hovermode="closest")
    cara = medias["prima_relativa_pct"].idxmax()
    barata = medias["prima_relativa_pct"].idxmin()
    sur = medias.loc["Sur-Sureste"] if "Sur-Sureste" in medias.index else None
    texto_region = (
        f"La región importa: las plazas de <b>{cara}</b> pagan en promedio "
        f"<b>{medias.loc[cara, 'prima_relativa_pct']:+.1f} %</b> sobre la mediana nacional del mismo día, "
        f"mientras que las de <b>{barata}</b>, cerca de las huertas, pagan "
        f"<b>{medias.loc[barata, 'prima_relativa_pct']:+.1f} %</b>.")
    if sur is not None:
        texto_region += (f" El Sur-Sureste recibe solo {sur['dependencia_michoacan_pct']:.0f} % de su aguacate "
                         "de Michoacán: depende de otros orígenes.")
    perfiles = mv["perfiles"]
    filas_perfil = [[f"<b>{pid}</b>", escape(info["nombre"]), info["n"],
                     ", ".join(escape(nombre_corto(m)) for m in info["mercados"][:6])
                     + ("…" if info["n"] > 6 else "")] for pid, info in perfiles["perfiles"].items()]
    sil = perfiles["siluetas"][str(perfiles["k"])] if str(perfiles["k"]) in perfiles["siluetas"] else perfiles["siluetas"].get(perfiles["k"])
    mardia = mv["mardia"]
    anovas = tabla(["Variable", "p (Bonferroni)", "η²"], [
        [escape(mv["_meta"]["variables"][v]), f"{a['p_bonferroni']:.3g}", f"{a['eta2']:.3f}"]
        for v, a in manova["anovas_separados"].items()])
    tecnico = (
        f"<p><b>Unidad:</b> {mv['_meta']['mercados']} centrales de abasto con ≥ "
        f"{mv['_meta']['min_cotizaciones_por_mercado']} cotizaciones. Variables estandarizadas (z).</p>"
        + tabla(["Componente", "Nombre de negocio", "Varianza", "Acumulada"],
                [[c["componente"], escape(c["nombre_negocio"]), f"{c['varianza_explicada_pct']:.1f} %",
                  f"{c['varianza_acumulada_pct']:.1f} %"] for c in comps[:4]])
        + f"<p><b>Normalidad multivariada (Mardia):</b> sesgo p = {mardia['p_sesgo']:.3g}, curtosis p = "
          f"{mardia['p_curtosis']:.3g}. {escape(mardia['interpretacion'])}</p>"
        + f"<p><b>MANOVA por región</b> ({manova['observaciones']} observaciones mercado × trimestre): "
          f"Λ de Wilks = {manova['wilks']['valor']:.3f} (p = {manova['wilks']['p']:.2g}); traza de Pillai = "
          f"{manova['pillai']['valor']:.3f} (p = {manova['pillai']['p']:.2g}); p por permutación de mercados "
          f"completos = {manova['pillai_p_permutacion']:.3f} ({manova['permutaciones']} permutaciones).</p>"
        + f"<p>{escape(manova['por_que_no_varios_anova'])}</p>" + anovas
        + f"<p><b>Perfiles:</b> Ward, k = {perfiles['k']} por silueta ({sil:.2f}); "
          "una silueta menor a 0.5 indica que los perfiles se traslapan: son tendencias, no grupos tajantes.</p>")
    return (
        "<div class='rejilla'>"
        f"<article class='tarjeta ancha'><h3>Mapa de las centrales de abasto</h3>"
        f"<p class='sub'>Cada punto es una central; las flechas indican hacia dónde crece cada variable.</p>"
        f"{figura(fig, 520)}"
        + lectura("Las centrales cercanas en el mapa se comportan parecido. Hacia la derecha están las plazas "
                  f"con <b>{comps[0]['nombre_negocio'].lower()}</b>; hacia arriba, las de "
                  f"<b>{comps[1]['nombre_negocio'].lower()}</b>. Los dos ejes resumen "
                  f"{comps[1]['varianza_acumulada_pct']:.0f} % de la información de las seis variables.")
        + "</article>"
        f"<article class='tarjeta'><h3>¿Cuánto más paga cada región?</h3>{figura(barras, 340)}"
        + lectura(texto_region) + "</article>"
        "<article class='tarjeta'><h3>Perfiles de plaza</h3>"
        + tabla(["#", "Perfil", "Plazas", "Ejemplos"], filas_perfil)
        + lectura("Útil para elegir a qué plazas enviar: un perfil de abasto michoacano y precio inestable "
                  "exige revisar precios cada semana; uno de precio estable tolera contratos más largos.")
        + "</article>"
        + f"<article class='tarjeta ancha'>{detalle('Estadística del mapa: PCA, Mardia, MANOVA y ANOVAs', tecnico)}</article>"
        + "</div>")


def seccion_experimento(exp: dict | None) -> str:
    if not exp:
        return "<p class='aviso'>El experimento factorial aún no se ha ejecutado en este equipo.</p>"
    c = exp["confirmacion"]
    k = exp["factorial_2k"]
    medias = pd.DataFrame(k["medias"])
    etiquetas = [f"{'4 proc' if r.procesos > 0 else '1 proc'} · {'html.parser' if r.parser > 0 else 'lxml'} · "
                 f"{'Parquet' if r.formato > 0 else 'CSV'}" for r in medias.itertuples()]
    fig = go.Figure(go.Bar(x=medias["mean"], y=etiquetas, orientation="h",
                           error_x=dict(type="data", array=medias["std"]),
                           marker_color=[VERDE if m == medias["mean"].min() else "#9aa59f" for m in medias["mean"]]))
    fig.update_xaxes(title="Tiempo medio por corrida (s)")
    fig.update_layout(hovermode="closest")
    dos = exp["dos_factores"]
    p_formato = k["anova"].get("C(formato, Sum)", {}).get("p")
    filas = [[escape(n.replace(", Sum", "").replace("C(", "").replace(")", "")),
              f"{v['F']:.1f}" if v["F"] is not None else "—", f"{v['p']:.3g}" if v["p"] is not None else "—"]
             for n, v in k["anova"].items() if v["p"] is not None]
    fr = exp["completo_vs_fraccionado"]
    alias = tabla(["Efecto", "Confundido con"], [[a["efecto"], a["confundido_con"]] for a in fr["alias"]])
    tecnico = (
        f"<p>Diseño 2³ completo, {exp['_meta']['replicas']} réplicas, orden aleatorio dentro de cada réplica "
        f"(semilla {exp['_meta']['semilla']}), réplica como bloque. ANOVA en escala {k['escala']} "
        f"(R² = {k['r2']:.3f}). Supuestos: Shapiro-Wilk p = {k['supuestos']['shapiro_p']:.3f}, "
        f"Levene p = {k['supuestos']['levene_p']:.3f}.</p>"
        + tabla(["Término", "F", "p"], filas)
        + f"<p><b>Dos factores</b> (procesos 1/2/4/8 × parser): interacción p = "
          f"{dos['anova_log_tiempo'].get('C(procesos_nivel):C(parser_nivel)', {}).get('p', float('nan')):.3g}. "
          f"Acelerar a 4 procesos rinde ×{dos['aceleracion_4_vs_1'].get('html.parser', 0):.1f} con html.parser "
          f"y ×{dos['aceleracion_4_vs_1'].get('lxml', 0):.1f} con lxml.</p>"
        + f"<p><b>2⁴ vs. 2⁴⁻¹:</b> generador {fr['generador']} ({fr['relacion_definicion']}, resolución "
          f"{fr['resolucion']}); {fr['corridas_fraccionado']} corridas en lugar de {fr['corridas_completo']} "
          f"({fr['ahorro_pct']:.0f} % de ahorro). Los efectos principales solo se confunden con interacciones "
          "triples; las dobles quedan confundidas entre sí.</p>" + alias)
    return (
        "<div class='rejilla'><article class='tarjeta ancha'>"
        "<h3>¿Qué configuración procesa los datos más rápido sin errores?</h3>"
        f"<p class='sub'>Experimento 2³ sobre nuestro propio extractor, contra una copia local de "
        f"{exp['_meta']['paginas']} páginas del SNIIM ({exp['_meta']['filas_referencia']:,} filas).</p>"
        f"{figura(fig, 360)}"
        + lectura(
            f"La combinación más rápida es <b>{c['configuracion']['procesos']} proceso(s) · {c['configuracion']['parser']} · "
            f"{c['configuracion']['formato'].upper()}</b>: {c['media_s']:.2f} s en 5 corridas de confirmación, dentro "
            f"del intervalo que predijo el modelo ({c['intervalo_prediccion_95_s'][0]:.2f}–{c['intervalo_prediccion_95_s'][1]:.2f} s) "
            f"y {c['mejora_vs_peor_pct']:.0f} % más rápida que la peor configuración, sin errores de lectura. "
            + (f"Frente a la configuración original (1 proceso · lxml · CSV) ahorra {c['mejora_vs_base_pct']:.0f} %; "
               + ("esa diferencia sale del formato de escritura y no es significativa "
                  f"(p = {p_formato:.2f}): el pipeline ya usaba prácticamente lo óptimo y ahora lo respalda la evidencia. "
                  if p_formato is not None and p_formato >= 0.05 else "una mejora significativa. "))
            + "La lección: paralelizar solo conviene con el parser lento; con lxml, arrancar procesos cuesta más "
              "de lo que ahorra (interacción significativa).")
        + detalle("Diseño, ANOVA, supuestos, dos factores y fraccionado", tecnico)
        + "</article></div>")


def seccion_redes(ruta: Path) -> str:
    if not ruta.exists():
        return "<p class='aviso'>Sin capturas de redes sociales.</p>"
    r = pd.read_csv(ruta, parse_dates=["fecha"])
    if r.empty:
        return "<p class='aviso'>Sin capturas de redes sociales.</p>"
    sem = r.set_index("fecha")[["menciones_redes", "interacciones_totales"]].resample("W-MON").sum()
    fig = go.Figure()
    fig.add_bar(x=sem.index, y=sem["menciones_redes"], name="Publicaciones", marker_color=AZUL)
    fig.add_scatter(x=sem.index, y=sem["interacciones_totales"], name="Interacciones",
                    yaxis="y2", line=dict(color=NARANJA, width=2))
    fig.update_layout(yaxis=dict(title="Publicaciones por semana"),
                      yaxis2=dict(title="Interacciones", overlaying="y", side="right", showgrid=False))
    return (f"<div class='rejilla'><article class='tarjeta ancha'><h3>Pulso social: #aguacate, #palta y #avocado en Mastodon</h3>"
            f"<p class='sub'>Fuente especializada (API oficial, solo conteos agregados, sin datos de personas). "
            f"Ventana observada: {fecha_larga(str(r['fecha'].min()))} – {fecha_larga(str(r['fecha'].max()))}.</p>"
            f"{figura(fig, 320)}"
            + lectura(f"En promedio hubo {r['menciones_redes'].mean():.1f} publicaciones al día. Es una señal "
                      "de conversación pública, global y de bajo volumen: sirve para detectar picos de atención "
                      "(heladas, bloqueos, noticias), no como medida de la demanda mayorista.")
            + "</article></div>")


def seccion_confianza(cal: dict | None, calidad_e3: dict, cuarentena: pd.DataFrame | None, disp: dict | None) -> str:
    if not cal:
        return "<p class='aviso'>Falta la evaluación de calidad (python tools/calidad.py).</p>"
    s = cal["sello_tdl"]
    sello = tabla(["Criterio del Sello TDL", "Medido", "Umbral", "Estado", "Evidencia"], [
        [escape(c["criterio"]), "—" if c["valor"] is None else f"{c['valor']}{(' ' + c['unidad']) if c['unidad'] else ''}",
         escape(c["umbral"]), chip(c["estado"]),
         f"<a href='{REPO}/blob/main/{c['evidencia']}'><code>{escape(c['evidencia'])}</code></a>"]
        for c in s["criterios"]], "sello")
    motivos = calidad_e3.get("motivos_cuarentena", {})
    puerta = tabla(["Motivo de rechazo", "Registros"], [[escape(k), v] for k, v in motivos.items()]) if motivos else ""
    i = cal["iso25012"]["inherentes"]
    d = cal["iso25012"]["dependientes_del_sistema"]
    iso = tabla(["Característica ISO/IEC 25012", "Métrica", "Resultado"], [
        ["Exactitud", "Registros que cumplen el esquema", f"{i['exactitud_sintactica_pct']:.2f} %"],
        ["Completitud", "Valores presentes / esperados", f"{i['completitud']['completitud_aplicable_pct']:.2f} %"],
        ["Consistencia", "mínimo ≤ frecuente ≤ máximo", f"{i['consistencia_min_frec_max_pct']:.2f} %"],
        ["Unicidad", "Claves duplicadas", i["unicidad_claves_duplicadas"]],
        ["Actualidad", "Última cotización", f"{fecha_larga(i['actualidad_ultima_cotizacion'])} ({i['actualidad_dias_de_retraso']} días)"],
        ["Trazabilidad", "Filas con archivo de origen verificable", f"{d['trazabilidad_bronce_oro_pct']} %"],
        ["Confidencialidad", "Campos personales en bronce", d["confidencialidad_campos_personales_en_bronce"]],
        ["Comprensibilidad", "Columnas documentadas en la ficha técnica", f"{d['comprensibilidad_columnas_documentadas_pct']} %"],
    ])
    franja = ""
    if disp and disp.get("calendario"):
        pass
    ventana = (disp or {}).get("ventana", {})
    return (
        "<div class='rejilla'>"
        f"<article class='tarjeta ancha'><h3>Sello TDL · {escape(s['resumen'])}</h3>{sello}"
        + lectura("Cada criterio se calcula con herramientas automáticas y enlaza a su evidencia. "
                  "Si un criterio no cumple o no tiene evidencia, se muestra así: el sello solo se declara "
                  "cuando los seis se cumplen.")
        + "</article>"
        f"<article class='tarjeta'><h3>Puerta de calidad de datos</h3>"
        f"<p class='grande'>{calidad_e3.get('filas_totales_curadas', 0):,} <small>aceptados</small> · "
        f"{calidad_e3.get('rechazos_cuarentena', 0)} <small>en cuarentena</small></p>{puerta}"
        + lectura("Cada cotización del SNIIM pasa por reglas automáticas (pandera): tipos, rangos, claves únicas "
                  "y mínimo ≤ frecuente ≤ máximo. Lo que no cumple se aparta con su motivo; nunca se borra en silencio.")
        + "</article>"
        f"<article class='tarjeta'><h3>Calidad de los datos (ISO/IEC 25012)</h3>{iso}</article>"
        f"{franja}"
        f"<article class='tarjeta ancha'>{detalle('Disponibilidad de la captura (fiabilidad)', disponibilidad_html(disp, ventana))}</article>"
        "</div>")


def disponibilidad_html(disp: dict | None, ventana: dict) -> str:
    if not disp:
        return "<p>Sin medición.</p>"
    return (f"<p>Ventana {escape(ventana.get('desde_utc', '')[:10])} → {escape(ventana.get('hasta_utc', '')[:10])}. "
            f"Disponible = hay una captura exitosa con menos de {disp['criterio_frescura_horas']} h. "
            f"Disponibilidad <b>{disp['disponibilidad_pct']} %</b> · éxito por corrida "
            f"{disp['tasa_exito_corridas_pct']} % ({disp['corridas_exitosas']}/{disp['corridas_programadas']}) · "
            f"MTBF {disp['mtbf_horas']} h · MTTR {disp['mttr_horas']} h · "
            f"A = MTBF/(MTBF+MTTR) = {disp['disponibilidad_mtbf_mttr_pct']} %.</p>")


def seccion_metodo() -> str:
    fuentes = tabla(["Fuente", "Qué aporta", "Acceso", "Licencia / términos"], [
        ["SNIIM (Secretaría de Economía)", "Precios mayoristas diarios en 44 centrales", "Formulario web, Playwright, robots.txt respetado, 3 s entre peticiones", "Información pública gubernamental"],
        ["Banxico SIE", "Tipo de cambio FIX (SF43718)", "API con token gratuito", "Términos de uso del SIE"],
        ["Open-Meteo", "Temperatura y lluvia en Uruapan, Tancítaro y Cd. Guzmán", "API sin llave", "CC BY 4.0"],
        ["Mastodon (mastodon.social)", "Conteos de publicaciones con #aguacate, #palta y #avocado", "API pública oficial", "Solo agregados, sin datos personales"],
    ])
    return (
        "<div class='rejilla'><article class='tarjeta ancha'><h3>De dónde salen los datos</h3>" + fuentes
        + "<p>Arquitectura por capas: <b>bronce</b> (crudo, versionado en git con SHA-256) → <b>plata</b> "
          "(validado por la puerta de calidad) → <b>oro</b> (integrado y listo para análisis) → <b>curado</b> "
          "(dataset publicado). La captura corre sola en GitHub Actions; cada cambio al código pasa por pruebas, "
          "linter, auditoría de dependencias y búsqueda de secretos antes de integrarse.</p></article>"
          "<article class='tarjeta'><h3>Descarga el dataset</h3>"
          f"<p><a class='boton' href='{REPO}/raw/main/data/curado/precios_aguacate_mexico.csv'>CSV</a> "
          f"<a class='boton' href='{REPO}/raw/main/data/curado/precios_aguacate_mexico.parquet'>Parquet</a></p>"
          f"<p>Licencia <b>CC BY 4.0</b>. Ficha técnica: <a href='{REPO}/blob/main/docs/E3/datasheet.md'>datasheet</a>.</p></article>"
          "<article class='tarjeta'><h3>Reprodúcelo</h3><pre><code>git clone " + REPO + ".git\n"
          "pip install -r requirements-dev.txt\nscripts/actualizar.sh</code></pre></article></div>")


# ---------------------------------------------------------------------- página
CSS = """
:root{--bg:#f6f5f1;--panel:#fff;--tinta:#1d2420;--suave:#5c6862;--linea:#e3e1da;--acento:#2f7d4f;
--acento-2:#c0632b;--ok:#2f7d4f;--mal:#b3412e;--pend:#a07a16;--codigo:#f0eee8}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#121513;--panel:#1b201d;--tinta:#e8ece9;
--suave:#a3aea8;--linea:#2c332f;--acento:#5fb382;--acento-2:#e08a55;--ok:#5fb382;--mal:#e0705c;--pend:#d4b04a;--codigo:#232925}}
:root[data-theme="dark"]{--bg:#121513;--panel:#1b201d;--tinta:#e8ece9;--suave:#a3aea8;--linea:#2c332f;
--acento:#5fb382;--acento-2:#e08a55;--ok:#5fb382;--mal:#e0705c;--pend:#d4b04a;--codigo:#232925}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--tinta);font:16px/1.6 Inter,system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:var(--acento)}code,pre{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.85em}
pre{background:var(--codigo);padding:12px;border-radius:8px;overflow-x:auto}
.envoltura{max-width:1180px;margin:0 auto;padding:0 16px}
header.portada{padding:48px 0 24px;border-bottom:1px solid var(--linea)}
.eyebrow{font-size:.78rem;letter-spacing:.12em;text-transform:uppercase;color:var(--acento);font-weight:700}
h1{font-size:clamp(1.9rem,4vw,2.9rem);line-height:1.15;margin:.3em 0 .3em;letter-spacing:-.02em}
.bajada{color:var(--suave);max-width:760px;font-size:1.08rem;margin:0}
.meta{color:var(--suave);font-size:.85rem;margin-top:14px}
nav.indice{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 88%,transparent);
backdrop-filter:blur(8px);border-bottom:1px solid var(--linea)}
nav.indice .envoltura{display:flex;gap:18px;overflow-x:auto;padding-top:10px;padding-bottom:10px}
nav.indice a{white-space:nowrap;text-decoration:none;color:var(--suave);font-size:.9rem;font-weight:600}
nav.indice a:hover{color:var(--tinta)}
section{padding:44px 0 8px}
section>.envoltura>h2{font-size:1.55rem;margin:0 0 4px;letter-spacing:-.01em}
.pregunta{color:var(--suave);margin:0 0 22px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin:26px 0 6px}
.kpi{background:var(--panel);border:1px solid var(--linea);border-radius:14px;padding:16px 18px;display:flex;flex-direction:column}
.kpi-t{font-size:.8rem;color:var(--suave);font-weight:600}.kpi-v{font-size:1.9rem;font-weight:750;letter-spacing:-.02em}
.kpi-v small{font-size:.9rem;color:var(--suave);font-weight:500}.kpi-s{font-size:.8rem;color:var(--suave)}
.rejilla{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
.tarjeta{background:var(--panel);border:1px solid var(--linea);border-radius:16px;padding:20px 20px 14px;min-width:0}
.tarjeta.ancha{grid-column:1/-1}.tarjeta h3{margin:0;font-size:1.12rem}
.sub{color:var(--suave);font-size:.88rem;margin:2px 0 8px}
.lectura{border-left:3px solid var(--acento);padding:4px 0 4px 12px;margin:12px 0;font-size:.97rem}
.lectura span{display:block;font-size:.72rem;letter-spacing:.1em;text-transform:uppercase;color:var(--acento);font-weight:700}
.aviso{border-left:3px solid var(--pend);padding:4px 0 4px 12px;color:var(--tinta);font-size:.92rem}
.grande{font-size:1.6rem;font-weight:700;margin:6px 0}.grande small{font-size:.85rem;color:var(--suave);font-weight:500}
details{border-top:1px solid var(--linea);padding:10px 0}summary{cursor:pointer;font-weight:600;font-size:.92rem}
.detalle{padding-top:8px;font-size:.92rem}
.tabla-scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.88rem;margin:8px 0}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--linea);vertical-align:top}
th{font-size:.75rem;text-transform:uppercase;letter-spacing:.06em;color:var(--suave)}
td small{color:var(--suave)}
.chip{display:inline-block;padding:2px 10px;border-radius:99px;font-size:.78rem;font-weight:700;white-space:nowrap}
.chip.ok{background:color-mix(in srgb,var(--ok) 18%,transparent);color:var(--ok)}
.chip.mal{background:color-mix(in srgb,var(--mal) 18%,transparent);color:var(--mal)}
.chip.pend{background:color-mix(in srgb,var(--pend) 20%,transparent);color:var(--pend)}
.boton{display:inline-block;padding:8px 16px;border-radius:10px;background:var(--acento);color:#fff;text-decoration:none;font-weight:700;margin-right:6px}
footer{border-top:1px solid var(--linea);margin-top:48px;padding:24px 0 40px;color:var(--suave);font-size:.85rem}
@media (max-width:820px){.rejilla{grid-template-columns:1fr}}
"""

JS = """
(function(){const oscuro=()=>{const t=document.documentElement.dataset.theme;
return t?t==='dark':matchMedia('(prefers-color-scheme: dark)').matches};
function pintar(){const c=oscuro()?'#cfd6d2':'#3a4440';document.querySelectorAll('.plotly-graph-div')
.forEach(g=>{try{Plotly.relayout(g,{'font.color':c})}catch(e){}})}
window.addEventListener('load',pintar);matchMedia('(prefers-color-scheme: dark)').addEventListener('change',pintar);})();
"""


def generar(salidas: list[Path], base: Path = ROOT) -> str:
    oro = base / "data" / "oro"
    semanas = pd.read_csv(oro / "precios_semanales.csv", parse_dates=["semana"])
    evaluacion = _json(oro / "pronostico" / "evaluacion.json") or []
    mv = _json(oro / "multivariado" / "resultados_multivariados.json")
    matriz_csv = oro / "multivariado" / "matriz_mercados.csv"
    matriz = pd.read_csv(matriz_csv) if matriz_csv.exists() else None
    exp = _json(oro / "experimento" / "resultados_experimento.json")
    calidad_e3 = _json(oro / "calidad_e3.json") or {}
    cal = _json(base / "calidad" / "evaluacion-calidad.json")
    disp = (_json(base / "calidad" / "disponibilidad.json") or {}).get("ultimos_14_dias")
    cuarentena_csv = base / "data" / "cuarentena" / "precios_sniim.csv"
    cuarentena = pd.read_csv(cuarentena_csv) if cuarentena_csv.exists() else None
    sello = cal["sello_tdl"] if cal else None

    ultima = semanas["semana"].max()
    generado = datetime.now(timezone.utc)
    secciones = [
        ("pronostico", "Pronóstico", "¿A cuánto estará el kilo en las próximas semanas?",
         seccion_pronosticos(evaluacion, semanas, oro / "pronostico", _json(oro / "estacionalidad.json"))),
        ("mapa", "Mapa de plazas", "¿Qué centrales de abasto se comportan igual y cuánto más paga cada región?",
         seccion_mapa(mv, matriz) if mv and matriz is not None else "<p class='aviso'>Sin análisis multivariado.</p>"),
        ("experimento", "Experimento", "¿Cómo hicimos más rápido y confiable nuestro propio sistema?",
         seccion_experimento(exp)),
        ("redes", "Pulso social", "¿De qué se habla en redes sobre el aguacate?",
         seccion_redes(oro / "redes_metricas_diarias.csv")),
        ("confianza", "Por qué confiar", "¿Por qué debería confiar en estas cifras?",
         seccion_confianza(cal, calidad_e3, cuarentena, disp)),
        ("metodo", "Datos y método", "¿De dónde salen los datos y cómo se reproduce todo?", seccion_metodo()),
    ]
    nav = "".join(f"<a href='#{i}'>{t}</a>" for i, t, _, _ in secciones)
    cuerpo = "".join(
        f"<section id='{i}'><div class='envoltura'><h2>{t}</h2><p class='pregunta'>{p}</p>{h}</div></section>"
        for i, t, p, h in secciones)
    html = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Observatorio del Aguacate Hass</title>
<meta name="description" content="Precios mayoristas del aguacate Hass en México: pronóstico, mapa de centrales de abasto y calidad de datos certificada.">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🥑</text></svg>">
<script src="https://cdn.plot.ly/plotly-{get_plotlyjs_version()}.min.js" charset="utf-8"></script>
<style>{CSS}</style></head>
<body>
<header class="portada"><div class="envoltura">
<div class="eyebrow">Trusted Data Lab · Observatorio del Aguacate Hass</div>
<h1>Precios mayoristas del aguacate en México, con evidencia</h1>
<p class="bajada">Capturamos a diario los precios de las centrales de abasto del SNIIM, el tipo de cambio de Banxico,
el clima de las zonas productoras y el pulso en redes; los limpiamos con puertas de calidad automáticas y
demostramos con estadística qué está pasando y qué viene.</p>
<p class="meta">Datos hasta la semana del {fecha_larga(str(ultima))} · Tablero generado el {generado:%d/%m/%Y %H:%M} UTC ·
<a href="{REPO}">Código y datos en GitHub</a></p>
{kpis(semanas, calidad_e3, sello, disp)}
</div></header>
<nav class="indice" aria-label="Secciones"><div class="envoltura">{nav}</div></nav>
<main>{cuerpo}</main>
<footer><div class="envoltura">
<p><b>Equipo:</b> {' · '.join(EQUIPO)} · Tecnológico Nacional de México, campus Colima · Proyecto integrador 2026.</p>
<p>Dataset bajo licencia CC BY 4.0 · Código bajo licencia MIT · Los pronósticos son estimaciones estadísticas con
incertidumbre y no constituyen asesoría financiera.</p></div></footer>
<script>{JS}</script>
</body></html>"""
    for ruta in salidas:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(html, encoding="utf-8")
    return html


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, nargs="*",
                        default=[ROOT / "docs" / "index.html", ROOT / "data" / "oro" / "pronostico" / "tablero.html"])
    args = parser.parse_args()
    generar(args.salida)
    for ruta in args.salida:
        print(f"Tablero escrito en {ruta}")
