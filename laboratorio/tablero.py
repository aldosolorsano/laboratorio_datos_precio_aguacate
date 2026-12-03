"""Aplicación web del Observatorio del Aguacate Hass (tablero público).

Genera una sola página HTML autónoma (docs/index.html para GitHub Pages y una copia en
data/oro/pronostico/tablero.html) que funciona como aplicación:

  * Panel de decisión: pizarra de precios, señal de la semana por plaza y calendario
    de temporada.
  * Herramientas: simulador de envío por región con el costo de flete del usuario.
  * Vistas de análisis: pronóstico, temporada, plazas, experimento, pulso social,
    calidad (Sello TDL) y datos.

Todo el contenido (cifras, tablas y lecturas) se genera aquí con Python a partir de
los resultados calculados: nada está escrito a mano. El JavaScript solo navega entre
vistas, dibuja las gráficas al abrir cada vista, ordena y filtra tablas, cambia el
tema y hace las cuentas del simulador con los datos incrustados.

Uso: python -m laboratorio.tablero
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs, get_plotlyjs_version

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/aldosolorsano/laboratorio_datos_precio_aguacate"
EQUIPO = ["Aldo Israel Solórzano Sánchez", "Elías Meléndez Guzmán", "Luis Fernando Machuca Carrillo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]

# Paleta tomada del aguacate (ver CSS). En las gráficas se usan los mismos valores.
HOJA, HUESO, PULPA, CASCARA, GRIS = "#3E7B4F", "#8B5A34", "#9DB43A", "#233021", "#6B7565"
REGION_COLOR = {"Norte": "#8B5A34", "Occidente-Bajío": "#3E7B4F", "Centro": "#5B7FA6",
                "Sur-Sureste": "#B9862B", "Sin región": "#888888"}

DESCRIPCION_MODELO = {
    "Suavizamiento simple": "promedio ponderado que da más peso a las semanas recientes",
    "Holt": "suavizamiento que además sigue la tendencia",
    "Holt-Winters": "suavizamiento con tendencia y ciclo repetitivo",
    "ARIMA": "modelo autorregresivo que aprende de los cambios pasados del precio",
}
ICONOS = {  # trazos simples de 20×20, sin dependencias
    "resumen": "M3 10h4v7H3zM8 5h4v12H8zM13 8h4v9h-4z",
    "pronostico": "M2 15l5-5 3 3 7-8M13 5h4v4",
    "temporada": "M4 4h12v12H4zM4 8h12M8 4v12",
    "plazas": "M10 2a5 5 0 015 5c0 4-5 10-5 10S5 11 5 7a5 5 0 015-5zM10 9a2 2 0 100-4 2 2 0 000 4z",
    "envio": "M2 6h10v8H2zM12 9h3l3 3v2h-6zM5 16a1.5 1.5 0 100-3 1.5 1.5 0 000 3zM14 16a1.5 1.5 0 100-3 1.5 1.5 0 000 3z",
    "experimento": "M7 2h6M8 2v5l-5 9h14l-5-9V2",
    "redes": "M3 4h14v9H8l-4 3v-3H3z",
    "calidad": "M10 2l7 3v5c0 4-3 7-7 8-4-1-7-4-7-8V5zM7 10l2 2 4-4",
    "datos": "M4 4c0-1 3-2 6-2s6 1 6 2v12c0 1-3 2-6 2s-6-1-6-2zM4 4c0 1 3 2 6 2s6-1 6-2M4 10c0 1 3 2 6 2s6-1 6-2",
}


# ------------------------------------------------------------------ utilidades
def _json(ruta: Path):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def fecha_larga(texto: str) -> str:
    f = pd.Timestamp(texto)
    return f"{f.day} de {MESES[f.month - 1]} de {f.year}"


def pesos(v: float, decimales: int = 2) -> str:
    return f"${v:,.{decimales}f}"


ALIAS = {
    "DF: Central de Abasto de Iztapalapa DF": "Iztapalapa, CDMX",
    "Jalisco: Mercado Felipe Ángeles de Guadalajara": "Felipe Ángeles, Guadalajara",
    "Jalisco: Mercado de Abasto de Guadalajara": "Abasto de Guadalajara",
    'Nuevo León: Mercado de Abasto "Estrella" de San Nicolás de los Garza': "Estrella, Monterrey",
}


def nombre_corto(mercado: str) -> str:
    if mercado in ALIAS:
        return ALIAS[mercado]
    estado, _, resto = mercado.partition(":")
    resto = resto.strip().replace('"', "").replace("'", "")
    for quitar in ("Central de Abastos de ", "Central de Abasto de ", "Centro de Abasto de ",
                   "Mercado de Abasto de ", "Mercado de abasto ", "Mercado de Abasto ", "Mercado de ",
                   "Mercado ", "Módulo de Abasto de ", "Zona de Abasto de ", " DF"):
        resto = resto.replace(quitar, "")
    resto = resto.strip(" ,")
    if resto.lower().startswith("de "):
        resto = resto[3:]
    return resto[:1].upper() + resto[1:] if resto else estado.strip()


def icono(nombre: str) -> str:
    return (f"<svg class='ico' viewBox='0 0 20 20' aria-hidden='true'><path d='{ICONOS[nombre]}'/></svg>")


def tabla(cabeceras: list[str], filas: list[list], clase: str = "", ordenable: bool = False) -> str:
    def cabecera(c: str) -> str:
        return f'<button type="button" class="ordenar">{escape(c)}</button>' if ordenable else escape(c)
    th = "".join(f"<th scope='col'>{cabecera(c)}</th>" for c in cabeceras)
    cuerpo = "".join("<tr>" + "".join(_celda(v) for v in fila) + "</tr>" for fila in filas)
    return (f"<div class='tabla-scroll'><table class='{clase}'><thead><tr>{th}</tr></thead>"
            f"<tbody>{cuerpo}</tbody></table></div>")


def _celda(v) -> str:
    if isinstance(v, tuple):          # (texto visible, valor para ordenar)
        return f"<td data-orden='{v[1]}'>{v[0]}</td>"
    return f"<td>{v}</td>"


def lectura(texto: str) -> str:
    """Frase para el cliente bajo cada gráfica."""
    return f"<p class='lectura'><span>Qué significa</span>{texto}</p>"


def aviso(texto: str) -> str:
    return f"<p class='aviso'>{texto}</p>"


def detalle(titulo: str, contenido: str) -> str:
    return f"<details><summary>{escape(titulo)}</summary><div class='detalle'>{contenido}</div></details>"


ESTADO_CLASE = {"cumple": "ok", "no cumple": "mal", "sin evidencia": "pend"}
MARCA_HOY = "<span class='mes-hoy'>hoy</span>"


def chip(estado: str) -> str:
    return f"<span class='chip {ESTADO_CLASE.get(estado, 'pend')}'>{escape(estado)}</span>"


def tendencia(pct: float) -> str:
    if not np.isfinite(pct):
        return "<span class='var'>sin dato</span>"
    clase = "sube" if pct > 0.5 else ("baja" if pct < -0.5 else "igual")
    signo = "▲" if pct > 0.5 else ("▼" if pct < -0.5 else "■")
    return f"<span class='var {clase}'>{signo} {abs(pct):.1f} %</span>"


def sparkline(valores: list[float], ancho: int = 240, alto: int = 34) -> str:
    v = np.asarray(valores, dtype=float)
    if len(v) < 2:
        return ""
    lo, hi = float(v.min()), float(v.max())
    rango = hi - lo or 1.0
    xs = np.linspace(2, ancho - 2, len(v))
    ys = alto - 3 - (v - lo) / rango * (alto - 6)
    puntos = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    return (f"<svg class='spark' viewBox='0 0 {ancho} {alto}' preserveAspectRatio='none' aria-hidden='true'>"
            f"<polyline points='{puntos}'/><circle cx='{xs[-1]:.1f}' cy='{ys[-1]:.1f}' r='2.6'/></svg>")


class Lienzo:
    """Junta las gráficas de la página: cada una se dibuja en el navegador al abrir su vista."""

    def __init__(self) -> None:
        self.figuras: dict[str, dict] = {}

    def figura(self, clave: str, fig: go.Figure, alto: int = 360, titulo: str = "",
               margen: dict | None = None, leyenda: dict | None = None) -> str:
        fig.update_layout(
            height=alto, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=56, r=16, t=16, b=44) | (margen or {}), hovermode="x unified",
            font=dict(family="Archivo, system-ui, sans-serif", size=12),
            legend=leyenda or dict(orientation="h", y=-0.2, x=0), template="none",
        )
        fig.update_xaxes(showgrid=False, zeroline=False, linecolor="rgba(128,128,128,.4)")
        fig.update_yaxes(gridcolor="rgba(128,128,128,.18)", zeroline=False)
        self.figuras[clave] = json.loads(fig.to_json())
        return (f"<div class='figura' data-figura='{clave}' style='min-height:{alto}px' role='img' "
                f"aria-label='{escape(titulo or clave)}'></div>")


# ------------------------------------------------------------------ decisiones
def senal_semana(r: dict, est: dict | None, mes_actual: int) -> dict:
    """Señal transparente: compara el pronóstico a 4 semanas y la temporada próxima.

    - Esperar: el pronóstico a 4 semanas sube ≥ 3 % y la temporada de los próximos dos
      meses está por encima de la del mes actual.
    - Vender ahora: el pronóstico baja ≥ 3 % o la temporada próxima es más barata.
    - Neutral: el resto. Siempre se muestra el porqué.
    """
    p = r["proyeccion"]
    actual = r["_ultimo_precio"]
    cambio = 100 * (p[3]["precio"] / actual - 1)
    temporada = None
    if est:
        indices = [est["indice_por_mes"][m]["promedio"] for m in MESES]
        hoy = indices[mes_actual - 1]
        prox = np.mean([indices[(mes_actual + k - 1) % 12] for k in (1, 2)])
        temporada = prox - hoy
    if cambio >= 3 and (temporada is None or temporada > 0):
        tipo, texto = "esperar", "Conviene esperar"
    elif cambio <= -3 or (temporada is not None and temporada < -3):
        tipo, texto = "vender", "Vender ahora"
    else:
        tipo, texto = "neutral", "Sin ventaja clara"
    porque = [f"El pronóstico a 4 semanas {'sube' if cambio > 0 else 'baja'} {abs(cambio):.1f} %"]
    if temporada is not None:
        porque.append(f"la temporada de los próximos dos meses está {abs(temporada):.0f} puntos "
                      f"{'arriba' if temporada > 0 else 'abajo'} del mes actual")
    return {"tipo": tipo, "texto": texto, "porque": "; ".join(porque) + ".",
            "rango": (p[3]["inferior_95"], p[3]["superior_95"]), "cambio": cambio}


# ------------------------------------------------------------------ vistas
def vista_resumen(ctx: dict) -> str:
    semanas, evaluacion, est = ctx["semanas"], ctx["evaluacion"], ctx["est"]
    mes = ctx["ultima"].month
    tarjetas = []
    for r in evaluacion:
        hist = semanas[semanas["mercado"] == r["mercado"]].sort_values("semana")
        if hist.empty:
            continue
        actual = float(hist["precio_frecuente_mxn_kg"].iloc[-1])
        previo = hist["precio_frecuente_mxn_kg"].iloc[-5] if len(hist) > 4 else np.nan
        cambio = 100 * (actual / previo - 1) if previo == previo else float("nan")
        cuerpo = ""
        if r.get("proyeccion"):
            r["_ultimo_precio"] = actual
            s = senal_semana(r, est, mes)
            cuerpo = (f"<div class='senal {s['tipo']}'><strong>{s['texto']}</strong>"
                      f"<span>{escape(s['porque'])}</span></div>"
                      f"<p class='prox'>En 4 semanas ≈ <b>{pesos(r['proyeccion'][3]['precio'])}</b> "
                      f"<span class='tenue'>(95 %: {pesos(s['rango'][0], 0)}–{pesos(s['rango'][1], 0)})</span></p>")
        else:
            cuerpo = "<p class='prox tenue'>Sin pronóstico: el SNIIM reporta esta plaza de forma intermitente.</p>"
        tarjetas.append(
            f"<a class='plaza' href='#pronostico' data-mercado='{r['indice']}'>"
            f"<span class='plaza-nombre'>{escape(nombre_corto(r['mercado']))}</span>"
            f"<span class='precio'>{pesos(actual)}<small>/kg</small></span>"
            f"<span class='plaza-var'>{tendencia(cambio)}<span class='tenue'>últimas 4 semanas</span></span>"
            f"{sparkline(hist['precio_frecuente_mxn_kg'].tail(26).tolist())}{cuerpo}</a>")

    calendario = ""
    if est:
        celdas = []
        for i, m in enumerate(MESES, start=1):
            v = est["indice_por_mes"][m]["promedio"] - 100
            intensidad = min(1.0, abs(v) / 25)
            color = HUESO if v > 0 else HOJA
            celdas.append(
                f"<li class='mes{' hoy' if i == mes else ''}' style='--c:{color};--a:{0.12 + 0.78 * intensidad:.2f}'>"
                f"<span class='mes-n'>{m[:3]}</span><span class='mes-v'>{v:+.0f} %</span>"
                f"{MARCA_HOY if i == mes else ''}</li>")
        hoy_v = est["indice_por_mes"][MESES[mes - 1]]["promedio"] - 100
        caro = est["mes_mas_caro"]
        faltan = (MESES.index(caro) + 1 - mes) % 12
        calendario = (
            "<section class='bloque'><div class='bloque-cab'><h2>Calendario de temporada</h2>"
            "<a class='enlace' href='#temporada'>Ver el detalle</a></div>"
            f"<ol class='calendario'>{''.join(celdas)}</ol>"
            f"<p class='nota'>Estamos en {MESES[mes - 1]}: históricamente {abs(hoy_v):.0f} % "
            f"{'arriba' if hoy_v > 0 else 'abajo'} de la tendencia. El mes más caro es {caro}"
            f"{f', dentro de {faltan} meses' if faltan else ''}. Precio de cada mes contra su tendencia de "
            f"12 meses, {escape(est['periodo'])}.</p></section>")

    cal = ctx["calidad_e3"]
    sello = ctx["sello"]
    estado = (
        "<section class='bloque estado-sistema'><h2>Estado del sistema</h2><dl>"
        f"<div><dt>Última semana con precios</dt><dd>{ctx['ultima'].day} {MESES[ctx['ultima'].month - 1][:3]} {ctx['ultima'].year}</dd></div>"
        f"<div><dt>Cotizaciones validadas</dt><dd>{cal.get('filas_totales_curadas', 0):,}</dd></div>"
        f"<div><dt>Rechazadas por la puerta de calidad</dt><dd>{cal.get('rechazos_cuarentena', 0)}</dd></div>"
        f"<div><dt>Disponibilidad de la captura (14 días)</dt><dd>{ctx['disp']['disponibilidad_pct']:.1f} %</dd></div>"
        if ctx["disp"] else "")
    if estado:
        estado += (f"<div><dt>Sello TDL</dt><dd><a href='#calidad'>{escape(sello['resumen'].split(' criterios')[0]) if sello else '—'}</a></dd></div>"
                   "</dl></section>")

    return (
        "<header class='vista-cab'><h1>¿Vender o esperar esta semana?</h1>"
        "<p>Precio mayorista del aguacate Hass de primera en las centrales que más mueven el mercado, "
        "con la señal de la semana y el porqué.</p></header>"
        f"<div class='pizarra'>{''.join(tarjetas)}</div>"
        + aviso("La señal combina el pronóstico a 4 semanas con la temporada de los próximos dos meses. "
                "Es una guía con incertidumbre, no una orden: revisa el rango antes de decidir.")
        + calendario
        + "<section class='bloque'><div class='bloque-cab'><h2>Lo que demostramos</h2></div><div class='hallazgos'>"
        + "".join(f"<a class='hallazgo' href='#{v}'><b>{t}</b><span>{d}</span></a>" for v, t, d in ctx["hallazgos"])
        + "</div></section>" + estado)


def grafica_pronostico(r: dict, historia: pd.DataFrame, prueba: pd.DataFrame | None) -> go.Figure:
    fig = go.Figure()
    h = historia.tail(104)
    fig.add_scatter(mode="lines", x=h["semana"], y=h["precio_frecuente_mxn_kg"], name="Precio observado",
                    line=dict(color=GRIS, width=2))
    if prueba is not None and r["ganador_mae"] in prueba:
        fig.add_scatter(mode="lines", x=prueba["semana"], y=prueba[r["ganador_mae"]],
                        name="Modelo en semanas de prueba", line=dict(color=HUESO, dash="dot", width=2))
    p = pd.DataFrame(r["proyeccion"])
    if not p.empty:
        unir = pd.DataFrame({"semana": [h["semana"].iloc[-1]], "precio": [h["precio_frecuente_mxn_kg"].iloc[-1]]})
        fig.add_scatter(mode="lines", x=p["semana"], y=p["superior_95"], line=dict(width=0),
                        showlegend=False, hoverinfo="skip")
        fig.add_scatter(mode="lines", x=p["semana"], y=p["inferior_95"], fill="tonexty",
                        fillcolor="rgba(62,123,79,.18)", line=dict(width=0), name="Rango del 95 %")
        trazo = pd.concat([unir, p[["semana", "precio"]]])
        fig.add_scatter(mode="lines", x=trazo["semana"], y=trazo["precio"], name="Pronóstico",
                        line=dict(color=HOJA, width=3))
    fig.update_yaxes(title="MXN por kg", tickprefix="$")
    return fig


def vista_pronostico(ctx: dict, lienzo: Lienzo) -> str:
    semanas, carpeta = ctx["semanas"], ctx["oro"] / "pronostico"
    selector, paneles = [], []
    for n, r in enumerate(ctx["evaluacion"]):
        nombre = nombre_corto(r["mercado"])
        activo = n == 0
        selector.append(f"<button type='button' role='tab' class='seg' aria-selected='{str(activo).lower()}' "
                        f"data-panel='m{r['indice']}'>{escape(nombre)}</button>")
        if "metricas" not in r:
            cuerpo = aviso(f"<b>No se publica pronóstico para {escape(nombre)}.</b> El SNIIM reporta esta plaza "
                           f"de forma intermitente: su tramo continuo más largo es de {r['semanas_contiguas']} "
                           f"semanas y se exigen {r['semanas_minimas']}. Publicar un pronóstico así sería adivinar.")
            paneles.append(f"<div class='panel' id='m{r['indice']}' role='tabpanel'{'' if activo else ' hidden'}>{cuerpo}</div>")
            continue
        historia = semanas[semanas["mercado"] == r["mercado"]].sort_values("semana")
        ruta_prueba = carpeta / f"prueba-{r['indice']}.csv"
        prueba = pd.read_csv(ruta_prueba, parse_dates=["semana"]) if ruta_prueba.exists() else None
        ganador = r["ganador_mae"]
        m = r["metricas"][ganador]
        mejora = r["mejora_vs_ultimo_precio_pct"]
        p = r["proyeccion"]
        if p:
            s4, s8 = p[3], p[-1]
            texto = (f"En 4 semanas el precio frecuente rondaría <b>{pesos(s4['precio'])}/kg</b>, con 95 % de "
                     f"confianza entre {pesos(s4['inferior_95'])} y {pesos(s4['superior_95'])}. A 8 semanas el "
                     f"rango se abre a {pesos(s8['inferior_95'])}–{pesos(s8['superior_95'])}: el aguacate es muy "
                     "volátil, así que el pronóstico sirve para planear 1 a 4 semanas y a 8 solo marca la tendencia.")
        else:
            texto = escape(r.get("nota_proyeccion") or "Sin proyección publicada.")
        if mejora > 0.5:
            confianza = (f"En 8 semanas que el modelo no vio se equivocó en promedio <b>{pesos(m['mae'])}/kg</b> "
                         f"({m['mape_pct']:.1f} %), {mejora:.0f} % menos que repetir el último precio.")
        else:
            confianza = (f"En 8 semanas que el modelo no vio su error ({pesos(m['mae'])}/kg) fue igual al de repetir "
                         "el último precio: en esta plaza el precio de la semana pasada es tan buena guía como el modelo.")
        alertas = ""
        if r.get("residuos_sin_autocorrelacion") is False:
            alertas += aviso("Los residuos conservan autocorrelación (Ljung-Box p < 0.05): el rango puede ser optimista.")
        if r.get("varianza_estable") is False:
            alertas += aviso("La volatilidad cambia con el tiempo (ARCH p < 0.05): hay rachas de saltos fuertes "
                             "que el rango no anticipa del todo.")
        semanas_tabla = tabla(["Semana", "Precio", "Rango 95 %"], [
            [fecha_larga(x["semana"]).rsplit(" de ", 1)[0], f"<b>{pesos(x['precio'])}</b>",
             f"{pesos(x['inferior_95'], 0)}–{pesos(x['superior_95'], 0)}"] for x in p], "compacta")
        modelos = tabla(["Modelo", "MAE", "RMSE", "MAPE"], [
            [f"{'★ ' if n_ == ganador else ''}{escape(n_)}<br><small>{DESCRIPCION_MODELO.get(n_, '')}</small>",
             f"{v['mae']:.2f}", f"{v['rmse']:.2f}", f"{v['mape_pct']:.1f} %"] for n_, v in r["metricas"].items()]
            + [["Repetir el último precio (referencia)", f"{r['mae_ultimo_precio']:.2f}",
                f"{r['metricas_ultimo_precio']['rmse']:.2f}", f"{r['metricas_ultimo_precio']['mape_pct']:.1f} %"]])

        def fmt(v):
            return "—" if v is None else f"{v:.3f}"
        tecnico = tabla(["Prueba", "Resultado", "Lectura"], [
            ["Dickey-Fuller aumentada (nivel)", f"p = {fmt(r['adf_p'])}",
             "no estacionaria, se diferencia (d = 1)" if r["d"] else "estacionaria (d = 0)"],
            ["ADF tras diferenciar", f"p = {fmt(r['adf_diferenciada_p'])}",
             "estacionaria" if (r["adf_diferenciada_p"] or 1) < 0.05 else "aún no estacionaria"],
            ["Descomposición", r["descomposicion"]["modelo"], escape(r["descomposicion"]["justificacion"])],
            ["Escala del modelo (mínimo MAE)", r.get("escala_modelo", "original"),
             "; ".join(f"{k}: {v['ganador']} MAE {v['mae']:.2f}" for k, v in r.get("comparacion_escalas", {}).items())],
            ["Orden ARIMA (mínimo AIC)", r.get("arima_orden") or "—", f"{len(r.get('arima_aic', {}))} órdenes comparados"],
            ["Periodo Holt-Winters (mínimo AIC)", f"{r.get('holt_winters_periodo')} semanas",
             ", ".join(f"{k}: {v:.0f}" for k, v in r.get("holt_winters_aic_por_periodo", {}).items())],
            ["Ljung-Box (residuos)", f"p = {fmt(r['ljung_box_p'])}",
             "sin autocorrelación ✓" if r.get("residuos_sin_autocorrelacion") else "con autocorrelación ✗"],
            ["ARCH (varianza)", f"p = {fmt(r['arch_p'])}",
             "varianza estable ✓" if r.get("varianza_estable") else "varianza cambiante ✗"],
            ["Cobertura del rango en la prueba", f"{100 * (r['cobertura_intervalo_prueba'] or 0):.0f} %",
             "semanas reales que cayeron dentro de la banda"],
        ])
        figura = lienzo.figura(f"pron-{r['indice']}", grafica_pronostico(r, historia, prueba), 400,
                               f"Precio y pronóstico en {nombre}")
        paneles.append(
            f"<div class='panel' id='m{r['indice']}' role='tabpanel'{'' if activo else ' hidden'}>"
            "<div class='rejilla dos-uno'>"
            f"<section class='bloque'><div class='bloque-cab'><h2>{escape(nombre)}</h2>"
            f"<span class='tenue'>{r['semanas_contiguas']} semanas de historia · modelo {escape(ganador)}</span></div>"
            f"{figura}{lectura(texto + ' ' + confianza)}{alertas}</section>"
            f"<section class='bloque'><h2>Próximas 8 semanas</h2>{semanas_tabla}"
            f"{detalle('Comparación de los cuatro modelos', modelos)}"
            f"{detalle('Supuestos y diagnóstico', tecnico)}</section></div></div>")
    return ("<header class='vista-cab'><h1>Pronóstico por plaza</h1>"
            "<p>Precio frecuente semanal y su rango probable. Cada modelo se probó con 8 semanas que no vio.</p></header>"
            f"<div class='segmentos' role='tablist' aria-label='Plaza'>{''.join(selector)}</div>{''.join(paneles)}")


def vista_temporada(ctx: dict, lienzo: Lienzo) -> str:
    est = ctx["est"]
    if not est:
        return aviso("Falta el índice estacional (python -m laboratorio.estacionalidad).")
    meses = list(est["indice_por_mes"])
    prom = [est["indice_por_mes"][m]["promedio"] for m in meses]
    fig = go.Figure(go.Bar(
        x=[m[:3] for m in meses], y=[v - 100 for v in prom], base=100,
        marker_color=[HUESO if v > 100 else HOJA for v in prom],
        text=[f"{v - 100:+.0f} %" for v in prom], textposition="outside",
        customdata=[[est["indice_por_mes"][m]["minimo"], est["indice_por_mes"][m]["maximo"],
                     est["indice_por_mes"][m]["anios"]] for m in meses],
        hovertemplate="%{x}: índice %{y:.0f}<br>entre %{customdata[0]:.0f} y %{customdata[1]:.0f} "
                      "en %{customdata[2]} años<extra></extra>"))
    fig.add_hline(y=100, line_dash="dot", line_color="rgba(128,128,128,.8)")
    fig.update_yaxes(title="Índice (100 = mes típico)")
    fig.update_layout(hovermode="closest")
    caro, barato = est["mes_mas_caro"], est["mes_mas_barato"]
    ic, ib = est["indice_por_mes"][caro], est["indice_por_mes"][barato]
    kw = est["kruskal_wallis"]
    filas = [[m.capitalize(), (f"{v['promedio'] - 100:+.0f} %", v["promedio"]),
              f"{v['minimo'] - 100:+.0f} a {v['maximo'] - 100:+.0f} %", v["anios"]]
             for m, v in est["indice_por_mes"].items()]
    return (
        "<header class='vista-cab'><h1>¿En qué meses es más caro el aguacate?</h1>"
        f"<p>Precio nacional de cada mes contra su tendencia de 12 meses, {escape(est['periodo'])}.</p></header>"
        "<div class='rejilla dos-uno'><section class='bloque'>"
        f"{lienzo.figura('temporada', fig, 360, 'Índice estacional por mes')}"
        + lectura(
            f"En <b>{caro}</b> el precio mayorista ha estado en promedio <b>{ic['promedio'] - 100:+.0f} %</b> sobre su "
            f"tendencia y en <b>{barato}</b> <b>{ib['promedio'] - 100:+.0f} %</b>. Si la fruta puede esperar en el "
            "árbol, aguantar el corte de mayo hacia junio y julio ha pagado; comprar para inventario conviene en "
            f"enero y febrero. La diferencia entre meses es significativa (Kruskal-Wallis p = {kw['p']:.3f}), pero "
            "solo hay tres años por mes: es un patrón, no una garantía.")
        + "</section><section class='bloque'><h2>Mes por mes</h2>"
        + tabla(["Mes", "Promedio", "Rango observado", "Años"], filas, "compacta")
        + "</section></div>")


def vista_plazas(ctx: dict, lienzo: Lienzo) -> str:
    mv, matriz = ctx["mv"], ctx["matriz"]
    if not mv or matriz is None:
        return aviso("Falta el análisis multivariado (python -m laboratorio.multivariado).")
    comps = mv["pca"]["componentes"]
    manova = mv["manova"]
    medias = pd.DataFrame(manova["medias_por_region"]).T.sort_values("prima_relativa_pct")
    barras = go.Figure(go.Bar(
        y=medias.index, x=medias["prima_relativa_pct"], orientation="h",
        marker_color=[REGION_COLOR.get(r, GRIS) for r in medias.index],
        text=[f"{v:+.1f} %" for v in medias["prima_relativa_pct"]], textposition="outside"))
    barras.update_xaxes(title="Prima sobre la mediana nacional del mismo día", ticksuffix=" %",
                        range=[min(0, medias["prima_relativa_pct"].min()) * 2.6 - 4, medias["prima_relativa_pct"].max() * 1.3])
    barras.update_traces(cliponaxis=False)
    barras.update_layout(hovermode="closest")
    cara, barata = medias["prima_relativa_pct"].idxmax(), medias["prima_relativa_pct"].idxmin()
    texto_region = (
        f"Las plazas del <b>{cara}</b> pagan en promedio <b>{medias.loc[cara, 'prima_relativa_pct']:+.1f} %</b> sobre "
        f"la mediana nacional del mismo día; las de <b>{barata}</b>, cerca de las huertas, "
        f"<b>{medias.loc[barata, 'prima_relativa_pct']:+.1f} %</b>.")
    if "Sur-Sureste" in medias.index:
        texto_region += (f" El Sur-Sureste recibe solo {medias.loc['Sur-Sureste', 'dependencia_michoacan_pct']:.0f} % de "
                         "su aguacate de Michoacán: es un mercado poco atendido por los empaques del occidente.")
    mapa = go.Figure()
    for region, g in matriz.groupby("region"):
        mapa.add_scatter(x=g["PC1"], y=g["PC2"], mode="markers", name=region,
                         marker=dict(size=12, color=REGION_COLOR.get(region, GRIS), line=dict(width=1, color="white")),
                         text=[nombre_corto(m) for m in g["mercado"]], hovertemplate="%{text}<extra>" + region + "</extra>")
    escala = float(np.abs(matriz[["PC1", "PC2"]].to_numpy()).max()) * 0.85
    for var in mv["_meta"]["variables"]:
        x, y = comps[0]["cargas"][var] * escala, comps[1]["cargas"][var] * escala
        mapa.add_annotation(x=x, y=y, ax=0, ay=0, xref="x", yref="y", axref="x", ayref="y", showarrow=True,
                            arrowhead=2, arrowwidth=1.3, arrowcolor="rgba(120,120,120,.9)")
        mapa.add_annotation(x=x * 1.18, y=y * 1.18, text=var.split("_")[0], showarrow=False,
                            font=dict(size=10, color="rgba(110,110,110,1)"))
    mapa.update_xaxes(title=f"Eje 1: {comps[0]['nombre_negocio'].lower()}", zeroline=False)
    mapa.update_yaxes(title=f"Eje 2: {comps[1]['nombre_negocio'].lower()}", zeroline=False, title_standoff=4)
    mapa.update_layout(hovermode="closest", legend=dict(orientation="h", y=1.08, x=0, yanchor="bottom"))

    perfiles = mv["perfiles"]["perfiles"]
    nombre_perfil = {int(k): v["nombre"] for k, v in perfiles.items()}
    filas = []
    for f in matriz.sort_values("prima_relativa_pct", ascending=False).itertuples():
        filas.append([
            f"<b>{escape(nombre_corto(f.mercado))}</b><br><small>{escape(f.mercado.split(':')[0])}</small>",
            f"<span class='punto' style='--c:{REGION_COLOR.get(f.region, GRIS)}'></span>{escape(f.region)}",
            (f"{f.prima_relativa_pct:+.1f} %", f"{f.prima_relativa_pct:.4f}"),
            (f"{f.volatilidad_cv_pct:.1f} %", f"{f.volatilidad_cv_pct:.4f}"),
            (f"{f.margen_relativo_pct:.1f} %", f"{f.margen_relativo_pct:.4f}"),
            (f"{f.dependencia_michoacan_pct:.0f} %", f"{f.dependencia_michoacan_pct:.4f}"),
            escape(nombre_perfil.get(int(f.perfil), "")),
        ])
    mardia = mv["mardia"]
    sil = mv["perfiles"]["siluetas"].get(str(mv["perfiles"]["k"]), 0)
    anovas = tabla(["Variable", "p (Bonferroni)", "η²"], [
        [escape(mv["_meta"]["variables"][v]), f"{a['p_bonferroni']:.3g}", f"{a['eta2']:.3f}"]
        for v, a in manova["anovas_separados"].items()])
    tecnico = (
        f"<p>{mv['_meta']['mercados']} centrales con ≥ {mv['_meta']['min_cotizaciones_por_mercado']} cotizaciones; "
        "seis variables estandarizadas.</p>"
        + tabla(["Componente", "Nombre", "Varianza", "Acumulada"],
                [[c["componente"], escape(c["nombre_negocio"]), f"{c['varianza_explicada_pct']:.1f} %",
                  f"{c['varianza_acumulada_pct']:.1f} %"] for c in comps[:4]])
        + f"<p><b>Mardia:</b> sesgo p = {mardia['p_sesgo']:.3g}, curtosis p = {mardia['p_curtosis']:.3g}. "
          f"{escape(mardia['interpretacion'])}</p>"
        + f"<p><b>MANOVA por región</b> ({manova['observaciones']} observaciones mercado × trimestre): Λ de Wilks = "
          f"{manova['wilks']['valor']:.3f} (p = {manova['wilks']['p']:.2g}); traza de Pillai = {manova['pillai']['valor']:.3f} "
          f"(p = {manova['pillai']['p']:.2g}); p por permutación de mercados completos = "
          f"{manova['pillai_p_permutacion']:.3f}.</p><p>{escape(manova['por_que_no_varios_anova'])}</p>" + anovas
        + f"<p><b>Perfiles:</b> Ward, k = {mv['perfiles']['k']} por silueta ({sil:.2f}). Una silueta menor a 0.5 "
          "indica perfiles que se traslapan: son tendencias, no grupos tajantes.</p>")
    return (
        "<header class='vista-cab'><h1>¿A qué plaza conviene enviar?</h1>"
        f"<p>{mv['_meta']['mercados']} centrales de abasto comparadas en precio, volatilidad, margen y origen de su fruta.</p></header>"
        "<div class='rejilla mitad'>"
        f"<section class='bloque'><h2>Cuánto paga cada región</h2>"
        f"{lienzo.figura('regiones', barras, 320, 'Prima por región', dict(l=118, r=24))}{lectura(texto_region)}</section>"
        f"<section class='bloque'><h2>Plazas parecidas, juntas</h2>"
        f"{lienzo.figura('mapa', mapa, 340, 'Mapa de centrales', dict(t=40, b=48), dict(orientation='h', y=1.02, x=0, yanchor='bottom'))}"
        + lectura(f"Cada punto es una central; las cercanas se comportan parecido. Los dos ejes resumen "
                  f"{comps[1]['varianza_acumulada_pct']:.0f} % de la información de las seis variables.")
        + "</section></div>"
        "<section class='bloque'><div class='bloque-cab'><h2>Todas las centrales</h2>"
        "<label class='buscar'><span class='sr'>Buscar central</span>"
        "<input type='search' placeholder='Buscar central o estado' data-filtra='tabla-plazas'></label></div>"
        "<div id='tabla-plazas' class='tabla-alta'>"
        + tabla(["Central", "Región", "Prima", "Volatilidad", "Margen mín–máx", "De Michoacán", "Perfil"],
                filas, "plazas", ordenable=True)
        + "</div><p class='nota'>Toca un encabezado para ordenar. Prima = precio frecuente contra la mediana "
          "nacional del mismo día; no incluye flete.</p>"
        + detalle("Estadística del mapa: PCA, Mardia, MANOVA y ANOVAs", tecnico) + "</section>")


def vista_envio(ctx: dict) -> str:
    mv = ctx["mv"]
    if not mv:
        return aviso("Falta el análisis multivariado para calcular primas regionales.")
    medias = pd.DataFrame(mv["manova"]["medias_por_region"]).T
    regiones = medias.sort_values("prima_relativa_pct", ascending=False).index.tolist()
    filas = "".join(
        f"<tr data-region='{escape(r)}' data-prima='{medias.loc[r, 'prima_relativa_pct']:.4f}'>"
        f"<th scope='row'><span class='punto' style='--c:{REGION_COLOR.get(r, GRIS)}'></span>{escape(r)}</th>"
        f"<td>{medias.loc[r, 'prima_relativa_pct']:+.1f} %</td>"
        f"<td><label><span class='sr'>Flete a {escape(r)} en pesos por kilo</span>"
        f"<input type='number' inputmode='decimal' min='0' step='0.1' value='' placeholder='0.00' data-flete></label></td>"
        "<td data-precio></td><td data-neto></td><td data-total></td></tr>" for r in regiones)
    return (
        "<header class='vista-cab'><h1>Simulador de envío</h1>"
        "<p>Escribe cuántas toneladas tienes y lo que te cuesta el flete a cada región. Calculamos cuánto te "
        "quedaría por kilo con la prima que cada región ha pagado sobre el precio nacional.</p></header>"
        "<section class='bloque simulador'>"
        "<div class='entradas'>"
        f"<label>Precio nacional de referencia (MXN/kg)<input type='number' step='0.1' min='0' id='sim-precio' "
        f"value='{ctx['precio_nacional']:.2f}'></label>"
        "<label>Toneladas a enviar<input type='number' step='1' min='0' id='sim-ton' value='10'></label></div>"
        "<div class='tabla-scroll'><table class='sim'><thead><tr><th scope='col'>Región</th>"
        "<th scope='col'>Prima histórica</th><th scope='col'>Tu flete (MXN/kg)</th><th scope='col'>Precio esperado</th>"
        "<th scope='col'>Te queda por kg</th><th scope='col'>Total de la carga</th></tr></thead>"
        f"<tbody>{filas}</tbody></table></div>"
        "<p class='veredicto' id='sim-veredicto' aria-live='polite'></p>"
        + lectura("El precio esperado de cada región es el precio nacional de referencia (mediana de la última "
                  "semana) más la prima que esa región ha pagado en promedio desde 2023. Restamos tu flete y "
                  "multiplicamos por la carga. Es una estimación: la prima de cada semana varía y no incluye "
                  "mermas ni comisiones.")
        + "</section>")


def vista_experimento(ctx: dict, lienzo: Lienzo) -> str:
    exp = ctx["exp"]
    if not exp:
        return aviso("El experimento factorial aún no se ha ejecutado (python -m laboratorio.experimento).")
    c, k = exp["confirmacion"], exp["factorial_2k"]
    medias = pd.DataFrame(k["medias"]).sort_values("mean")
    etiquetas = [f"{'4' if r.procesos > 0 else '1'} proc. · {'html.parser' if r.parser > 0 else 'lxml'} · "
                 f"{'Parquet' if r.formato > 0 else 'CSV'}" for r in medias.itertuples()]
    fig = go.Figure(go.Bar(x=medias["mean"], y=etiquetas, orientation="h",
                           error_x=dict(type="data", array=medias["std"], color="rgba(120,120,120,.7)"),
                           marker_color=[HOJA if i == 0 else "#A9B3A1" for i in range(len(medias))]))
    fig.update_xaxes(title="Tiempo medio por corrida (s)")
    fig.update_layout(hovermode="closest")
    dos = exp["dos_factores"]
    p_formato = k["anova"].get("C(formato, Sum)", {}).get("p")
    filas = [[escape(n.replace(", Sum", "").replace("C(", "").replace(")", "")),
              f"{v['F']:.1f}" if v["F"] is not None else "—", f"{v['p']:.3g}" if v["p"] is not None else "—"]
             for n, v in k["anova"].items() if v["p"] is not None]
    fr = exp["completo_vs_fraccionado"]
    tecnico = (
        f"<p>2³ completo con {exp['_meta']['replicas']} réplicas, orden aleatorio dentro de cada réplica "
        f"(semilla {exp['_meta']['semilla']}) y réplica como bloque. ANOVA en escala {k['escala']} "
        f"(R² = {k['r2']:.3f}); Shapiro-Wilk p = {k['supuestos']['shapiro_p']:.3f}, Levene p = "
        f"{k['supuestos']['levene_p']:.3f}.</p>" + tabla(["Término", "F", "p"], filas)
        + f"<p><b>Dos factores</b> (procesos 1, 2, 4 y 8 × parser): interacción p = "
          f"{dos['anova_log_tiempo'].get('C(procesos_nivel):C(parser_nivel)', {}).get('p', float('nan')):.3g}. "
          f"Pasar a 4 procesos acelera ×{dos['aceleracion_4_vs_1'].get('html.parser', 0):.1f} con html.parser y "
          f"×{dos['aceleracion_4_vs_1'].get('lxml', 0):.1f} con lxml.</p>"
        + f"<p><b>2⁴ frente a 2⁴⁻¹:</b> generador {fr['generador']} ({fr['relacion_definicion']}, resolución "
          f"{fr['resolucion']}), {fr['corridas_fraccionado']} corridas en vez de {fr['corridas_completo']}.</p>"
        + tabla(["Efecto", "Confundido con"], [[a["efecto"], a["confundido_con"]] for a in fr["alias"]]))
    base_txt = (f"Frente a la configuración original ahorra {c['mejora_vs_base_pct']:.0f} %"
                + ("; esa diferencia no es significativa, así que el pipeline ya usaba lo óptimo. "
                   if p_formato is not None and p_formato >= 0.05 else ", una mejora significativa. "))
    return (
        "<header class='vista-cab'><h1>Cómo hicimos rápido y confiable el sistema</h1>"
        f"<p>Experimento factorial sobre nuestro propio extractor con una copia local de {exp['_meta']['paginas']} "
        f"páginas del SNIIM ({exp['_meta']['filas_referencia']:,} filas).</p></header>"
        "<section class='bloque'>"
        f"{lienzo.figura('experimento', fig, 380, 'Tiempo por configuración', dict(l=200, r=24))}"
        + lectura(
            f"La combinación más rápida es <b>{c['configuracion']['procesos']} proceso · {c['configuracion']['parser']} · "
            f"{c['configuracion']['formato'].upper()}</b>: {c['media_s']:.2f} s en cinco corridas de confirmación, dentro "
            f"de lo que predijo el modelo ({c['intervalo_prediccion_95_s'][0]:.2f}–{c['intervalo_prediccion_95_s'][1]:.2f} s), "
            f"{c['mejora_vs_peor_pct']:.0f} % más rápida que la peor y sin errores de lectura. {base_txt}"
            "Paralelizar solo conviene con el parser lento: con lxml, arrancar procesos cuesta más de lo que ahorra.")
        + detalle("Diseño, ANOVA, supuestos, dos factores y fraccionado", tecnico) + "</section>")


def vista_redes(ctx: dict, lienzo: Lienzo) -> str:
    ruta = ctx["oro"] / "redes_metricas_diarias.csv"
    if not ruta.exists():
        return aviso("Sin capturas de redes sociales.")
    r = pd.read_csv(ruta, parse_dates=["fecha"])
    if r.empty:
        return aviso("Sin capturas de redes sociales.")
    sem = r.set_index("fecha")[["menciones_redes", "interacciones_totales"]].resample("W-MON").sum()
    fig = go.Figure()
    fig.add_bar(x=sem.index, y=sem["menciones_redes"], name="Publicaciones por semana", marker_color="#5B7FA6")
    fig.add_scatter(mode="lines", x=sem.index, y=sem["interacciones_totales"], name="Interacciones",
                    yaxis="y2", line=dict(color=HUESO, width=2))
    fig.update_layout(yaxis=dict(title="Publicaciones", rangemode="tozero"),
                      yaxis2=dict(title="Interacciones", overlaying="y", side="right", showgrid=False,
                                  rangemode="tozero", tickmode="auto", nticks=5))
    return (
        "<header class='vista-cab'><h1>Pulso social</h1>"
        "<p>Publicaciones con #aguacate, #palta y #avocado en Mastodon, de la API oficial. Solo conteos: "
        f"sin cuentas ni textos. Ventana observada del {fecha_larga(str(r['fecha'].min()))} al "
        f"{fecha_larga(str(r['fecha'].max()))}.</p></header><section class='bloque'>"
        f"{lienzo.figura('redes', fig, 320, 'Publicaciones por semana', dict(r=64))}"
        + lectura(f"En promedio hubo {r['menciones_redes'].mean():.1f} publicaciones al día. Es una señal de "
                  "conversación pública, global y de bajo volumen: sirve para notar picos de atención (heladas, "
                  "bloqueos, noticias), no para medir la demanda mayorista.")
        + "</section>")


def vista_calidad(ctx: dict) -> str:
    cal, calidad_e3, disp = ctx["cal"], ctx["calidad_e3"], ctx["disp"]
    if not cal:
        return aviso("Falta la evaluación de calidad (python tools/calidad.py).")
    s = cal["sello_tdl"]
    criterios = "".join(
        f"<li class='criterio {ESTADO_CLASE.get(c['estado'], 'pend')}'>"
        f"<span class='criterio-n'>{escape(c['criterio'])}</span>"
        f"<span class='criterio-v'>{'—' if c['valor'] is None else escape(str(c['valor'])) + ((' ' + c['unidad']) if c['unidad'] else '')}"
        f" <small>umbral {escape(c['umbral'])}</small></span>{chip(c['estado'])}"
        f"<a href='{REPO}/blob/main/{c['evidencia']}'>evidencia</a></li>" for c in s["criterios"])
    motivos = calidad_e3.get("motivos_cuarentena", {})
    i = cal["iso25012"]["inherentes"]
    d = cal["iso25012"]["dependientes_del_sistema"]
    iso = tabla(["Característica ISO/IEC 25012", "Métrica", "Resultado"], [
        ["Exactitud", "Registros que cumplen el esquema", f"{i['exactitud_sintactica_pct']:.2f} %"],
        ["Completitud", "Valores presentes / esperados", f"{i['completitud']['completitud_aplicable_pct']:.2f} %"],
        ["Consistencia", "mínimo ≤ frecuente ≤ máximo", f"{i['consistencia_min_frec_max_pct']:.2f} %"],
        ["Unicidad", "Claves duplicadas", i["unicidad_claves_duplicadas"]],
        ["Actualidad", "Última cotización", f"{fecha_larga(i['actualidad_ultima_cotizacion'])}"],
        ["Trazabilidad", "Filas con archivo de origen verificable", f"{d['trazabilidad_bronce_oro_pct']} %"],
        ["Confidencialidad", "Campos personales guardados", d["confidencialidad_campos_personales_en_bronce"]],
        ["Comprensibilidad", "Columnas documentadas", f"{d['comprensibilidad_columnas_documentadas_pct']} %"],
    ])
    disp_txt = ""
    if disp:
        disp_txt = (f"<p>Del {escape(disp['ventana']['desde_utc'][:10])} al {escape(disp['ventana']['hasta_utc'][:10])} "
                    f"el sistema tuvo datos frescos (captura exitosa en menos de {disp['criterio_frescura_horas']} h) "
                    f"el <b>{disp['disponibilidad_pct']} %</b> del tiempo. Éxito por corrida "
                    f"{disp['tasa_exito_corridas_pct']} % ({disp['corridas_exitosas']} de {disp['corridas_programadas']}), "
                    f"MTBF {disp['mtbf_horas']} h, MTTR {disp['mttr_horas']} h.</p>")
    return (
        "<header class='vista-cab'><h1>Por qué confiar en estas cifras</h1>"
        "<p>Cada criterio se mide con herramientas automáticas y enlaza a su evidencia. Si algo no cumple, "
        "se muestra así.</p></header>"
        f"<section class='bloque'><div class='bloque-cab'><h2>Sello TDL</h2><span class='tenue'>{escape(s['resumen'])}</span></div>"
        f"<ul class='criterios'>{criterios}</ul></section>"
        "<div class='rejilla mitad'>"
        "<section class='bloque'><h2>Puerta de calidad de datos</h2>"
        f"<p class='cifra'>{calidad_e3.get('filas_totales_curadas', 0):,} <small>aceptadas</small></p>"
        f"<p class='cifra pequeña'>{calidad_e3.get('rechazos_cuarentena', 0)} <small>apartadas con su motivo</small></p>"
        + (tabla(["Motivo", "Registros"], [[escape(k), v] for k, v in motivos.items()], "compacta") if motivos else "")
        + lectura("Antes de usar un dato se revisan tipos, rangos, claves únicas y que el mínimo no supere al "
                  "frecuente ni este al máximo. Lo que no cumple se aparta; nunca se borra en silencio.")
        + f"</section><section class='bloque'><h2>Calidad de los datos</h2>{iso}</section></div>"
        f"<section class='bloque'><h2>Disponibilidad de la captura</h2>{disp_txt or '<p>Sin medición.</p>'}</section>")


def vista_datos(ctx: dict) -> str:
    fuentes = tabla(["Fuente", "Qué aporta", "Cómo se obtiene", "Licencia"], [
        ["SNIIM, Secretaría de Economía", "Precios mayoristas diarios en 46 centrales",
         "Formulario público; respeta robots.txt y espera 3 s entre acciones", "Información pública"],
        ["Banxico SIE", "Tipo de cambio FIX", "API con token gratuito", "Términos del SIE"],
        ["Open-Meteo", "Temperatura y lluvia en Uruapan, Tancítaro y Ciudad Guzmán", "API sin llave", "CC BY 4.0"],
        ["Mastodon", "Publicaciones con #aguacate, #palta y #avocado", "API pública oficial", "Solo conteos agregados"],
    ])
    return (
        "<header class='vista-cab'><h1>Datos y método</h1><p>De dónde sale cada cifra y cómo reproducirla.</p></header>"
        f"<section class='bloque'><h2>Fuentes</h2>{fuentes}"
        "<p>Los datos pasan por capas: crudos (versionados con huella SHA-256), validados por la puerta de calidad, "
        "integrados para análisis y publicados. La captura corre sola cada día en GitHub Actions y cada cambio al "
        "código pasa por pruebas, linter, auditoría de dependencias y búsqueda de secretos.</p></section>"
        "<div class='rejilla mitad'>"
        "<section class='bloque'><h2>Descargar el dataset</h2><p class='acciones'>"
        f"<a class='boton' href='{REPO}/raw/main/data/curado/precios_aguacate_mexico.csv'>Descargar CSV</a>"
        f"<a class='boton secundario' href='{REPO}/raw/main/data/curado/precios_aguacate_mexico.parquet'>Descargar Parquet</a></p>"
        f"<p>Licencia CC BY 4.0. <a href='{REPO}/blob/main/docs/E3/datasheet.md'>Ficha técnica del dataset</a>.</p></section>"
        "<section class='bloque'><h2>Reproducir todo</h2>"
        f"<pre><code>git clone {REPO}.git\npip install -r requirements-dev.txt\nscripts/actualizar.sh --sin-captura</code></pre>"
        "</section></div>")


# ---------------------------------------------------------------------- página
VISTAS = [
    ("resumen", "Panel", "Panel de decisión"),
    ("pronostico", "Pronóstico", "Pronóstico"),
    ("temporada", "Temporada", "Temporada"),
    ("plazas", "Plazas", "Mapa de plazas"),
    ("envio", "Simulador de envío", "Simulador de envío"),
    ("experimento", "Experimento", "Experimento"),
    ("redes", "Pulso social", "Pulso social"),
    ("calidad", "Calidad", "Por qué confiar"),
    ("datos", "Datos", "Datos y método"),
]

CSS = r"""
:root{
  --fondo:#EEF1E8;--panel:#FFFFFF;--tinta:#1E241B;--suave:#5B6655;--linea:#D5DBCC;
  --cascara:#233021;--cascara-2:#2E3D2B;--cascara-tinta:#DCE5C9;--cascara-suave:#9FB08F;
  --pulpa:#C3D65A;--pulpa-tinta:#1E241B;--hoja:#3E7B4F;--hueso:#8B5A34;--ambar:#B9862B;--mal:#A8432B;
  --codigo:#E4E9DC;--sombra:0 1px 0 rgba(30,36,27,.06);
  color-scheme:light;
}
:root[data-theme="dark"]{
  --fondo:#151B14;--panel:#1C241A;--tinta:#E6ECDD;--suave:#A2AE98;--linea:#2D3829;
  --cascara:#10160F;--cascara-2:#1A2318;--cascara-tinta:#DCE5C9;--cascara-suave:#8A9A7C;
  --pulpa:#C3D65A;--hoja:#6FAF7F;--hueso:#C98E5E;--ambar:#D8AC52;--mal:#E07A5F;--codigo:#232C21;
  color-scheme:dark;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --fondo:#151B14;--panel:#1C241A;--tinta:#E6ECDD;--suave:#A2AE98;--linea:#2D3829;
  --cascara:#10160F;--cascara-2:#1A2318;--cascara-tinta:#DCE5C9;--cascara-suave:#8A9A7C;
  --pulpa:#C3D65A;--hoja:#6FAF7F;--hueso:#C98E5E;--ambar:#D8AC52;--mal:#E07A5F;--codigo:#232C21;color-scheme:dark}}
*{box-sizing:border-box}
html,body{margin:0;height:100%}
body{background:var(--fondo);color:var(--tinta);font:15px/1.55 Archivo,system-ui,-apple-system,"Segoe UI",sans-serif;
  font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
a{color:var(--hoja)}
:focus-visible{outline:2px solid var(--pulpa);outline-offset:2px;border-radius:6px}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.app{display:grid;grid-template-columns:232px 1fr;min-height:100vh}
/* barra lateral */
.lateral{background:var(--cascara);color:var(--cascara-tinta);display:flex;flex-direction:column;
  position:sticky;top:0;height:100vh;padding:18px 12px}
.marca{display:flex;gap:10px;align-items:center;padding:4px 8px 18px;text-decoration:none;color:inherit}
.marca svg{width:30px;height:30px;flex:none}
.marca b{display:block;font-size:15px;font-stretch:112%;font-weight:700;letter-spacing:-.01em}
.marca span{display:block;font-size:12px;color:var(--cascara-suave)}
.nav{display:flex;flex-direction:column;gap:2px}
.nav a{display:flex;gap:10px;align-items:center;padding:8px 10px;border-radius:8px;color:var(--cascara-tinta);
  text-decoration:none;font-size:14px}
.nav a:hover{background:var(--cascara-2)}
.nav a[aria-current="page"]{background:var(--pulpa);color:var(--pulpa-tinta);font-weight:600}
.nav .sep{height:1px;background:var(--cascara-2);margin:8px 6px}
.ico{width:18px;height:18px;flex:none;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.lateral-pie{margin-top:auto;font-size:12px;color:var(--cascara-suave);padding:8px}
.sello-mini{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:10px;border-radius:10px;
  background:var(--cascara-2);color:var(--cascara-tinta);text-decoration:none;margin-bottom:10px;font-size:13px}
.sello-mini b{font-stretch:115%;font-size:16px}
/* área principal */
.principal{min-width:0;display:flex;flex-direction:column}
.barra{position:sticky;top:0;z-index:20;display:flex;align-items:center;gap:12px;padding:10px 28px;
  background:color-mix(in srgb,var(--fondo) 92%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--linea)}
.barra-titulo{font-weight:600;font-size:15px}
.barra .espacio{flex:1}
.frescura{display:inline-flex;align-items:center;gap:7px;font-size:13px;color:var(--suave);
  border:1px solid var(--linea);border-radius:999px;padding:4px 10px;background:var(--panel)}
.frescura i{width:8px;height:8px;border-radius:50%;background:var(--hoja)}
.frescura.vieja i{background:var(--ambar)}
.icono-btn{display:inline-grid;place-items:center;width:34px;height:34px;border-radius:8px;border:1px solid var(--linea);
  background:var(--panel);color:var(--tinta);cursor:pointer;text-decoration:none}
.menu-btn{display:none}
main{padding:24px 28px 56px;max-width:1360px;width:100%;margin:0 auto}
.vista[hidden]{display:none}
.vista-cab{margin:6px 0 18px;max-width:72ch}
.vista-cab h1{font-size:clamp(24px,3vw,32px);line-height:1.15;margin:0 0 6px;font-stretch:118%;font-weight:700;letter-spacing:-.02em}
.vista-cab p{margin:0;color:var(--suave)}
h2{font-size:16px;margin:0 0 10px;font-weight:650}
.bloque{background:var(--panel);border:1px solid var(--linea);border-radius:14px;padding:18px 20px;margin-bottom:16px;min-width:0}
.bloque-cab{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap;margin-bottom:10px}
.bloque-cab h2{margin:0}
.rejilla{display:grid;gap:16px}.rejilla>.bloque{margin-bottom:0}.rejilla{margin-bottom:16px}
.rejilla.mitad{grid-template-columns:1fr 1fr}.rejilla.dos-uno{grid-template-columns:minmax(0,1.7fr) minmax(0,1fr)}
.tenue{color:var(--suave);font-size:13px}
.enlace{font-size:13px}
/* pizarra de precios */
.pizarra{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px;margin-bottom:14px}
.plaza{display:grid;grid-template-columns:minmax(0,1fr);min-width:0;gap:2px 12px;align-content:start;
  background:var(--panel);border:1px solid var(--linea);border-radius:14px;padding:16px 18px;color:inherit;
  text-decoration:none;transition:border-color .15s}
.plaza:hover{border-color:var(--hoja)}
.plaza-nombre{grid-column:1/-1;font-weight:650}
.precio{grid-column:1;font-size:clamp(26px,2.4vw,32px);font-stretch:125%;font-weight:700;letter-spacing:-.02em;line-height:1.1;margin-top:6px;white-space:nowrap}
.precio small{font-size:14px;font-stretch:100%;color:var(--suave);font-weight:500}
.plaza-var{grid-column:1;font-size:13px;display:flex;gap:6px;white-space:nowrap}
.spark{grid-column:1/-1;width:100%;height:34px;margin:8px 0 2px}
.spark polyline{fill:none;stroke:var(--hoja);stroke-width:1.8;vector-effect:non-scaling-stroke}.spark circle{fill:var(--hoja)}
.var{font-weight:650}.var.sube{color:var(--hueso)}.var.baja{color:var(--hoja)}.var.igual{color:var(--suave)}
.senal{grid-column:1/-1;margin-top:12px;padding:10px 12px;border-radius:10px;display:flex;flex-direction:column;gap:2px;
  border-left:4px solid var(--c);background:color-mix(in srgb,var(--c) 10%,transparent)}
.senal strong{font-size:15px}.senal span{font-size:13px;color:var(--suave)}
.senal.esperar{--c:var(--hueso)}.senal.vender{--c:var(--hoja)}.senal.neutral{--c:var(--suave)}
.prox{grid-column:1/-1;margin:8px 0 0;font-size:14px}
/* calendario de temporada: el elemento distintivo */
.calendario{list-style:none;padding:0;margin:6px 0 10px;display:grid;grid-template-columns:repeat(12,1fr);gap:6px}
.mes{position:relative;border-radius:10px;padding:12px 4px 10px;text-align:center;
  background:color-mix(in srgb,var(--c) calc(var(--a)*100%),var(--panel));
  color:var(--tinta)}
.mes-n{display:block;font-size:12px;text-transform:capitalize}
.mes-v{display:block;font-size:15px;font-stretch:115%;font-weight:700}
.mes.hoy{outline:2.5px solid var(--tinta);outline-offset:2px}
.mes-hoy{position:absolute;top:-9px;left:50%;transform:translateX(-50%);background:var(--tinta);color:var(--panel);
  font-size:10px;padding:1px 6px;border-radius:999px}
.nota{font-size:13px;color:var(--suave);margin:8px 0 0}
.hallazgos{display:grid;grid-template-columns:repeat(3,1fr);gap:0}
.hallazgo{padding:4px 16px;border-left:1px solid var(--linea);color:inherit;text-decoration:none;display:flex;flex-direction:column;gap:4px}
.hallazgo:first-child{border-left:0;padding-left:0}
.hallazgo b{font-size:15px}.hallazgo span{font-size:13.5px;color:var(--suave)}
.hallazgo:hover b{color:var(--hoja)}
.estado-sistema dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:0}
.estado-sistema dt{font-size:12.5px;color:var(--suave)}.estado-sistema dd{margin:2px 0 0;font-size:18px;font-weight:650;font-stretch:110%}
/* controles */
.segmentos{display:inline-flex;flex-wrap:wrap;gap:4px;padding:4px;background:var(--panel);border:1px solid var(--linea);
  border-radius:999px;margin-bottom:14px}
.seg{border:0;background:transparent;color:var(--tinta);padding:7px 14px;border-radius:999px;font:inherit;font-size:14px;cursor:pointer}
.seg[aria-selected="true"]{background:var(--cascara);color:var(--cascara-tinta)}
.buscar input,.entradas input,.sim input{font:inherit;color:var(--tinta);background:var(--fondo);border:1px solid var(--linea);
  border-radius:8px;padding:7px 10px}
.buscar input{width:min(280px,100%)}
.boton{display:inline-block;padding:9px 16px;border-radius:10px;background:var(--cascara);color:var(--cascara-tinta);
  text-decoration:none;font-weight:600;margin:0 8px 8px 0}
.boton.secundario{background:transparent;color:var(--tinta);border:1px solid var(--linea)}
/* tablas */
.tabla-scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--linea);vertical-align:middle}
td[data-orden]{white-space:nowrap}
.tabla-alta{max-height:560px;overflow:auto;border:1px solid var(--linea);border-radius:10px}
.tabla-alta thead th{position:sticky;top:0;background:var(--panel);z-index:1}
.tabla-alta table{margin:0}
th{font-weight:600;color:var(--suave);font-size:12.5px}
td small{color:var(--suave)}
table.compacta td,table.compacta th{padding:6px 8px}
.ordenar{all:unset;cursor:pointer}.ordenar::after{content:" ↕";opacity:.4}
th[aria-sort="ascending"] .ordenar::after{content:" ↑";opacity:1}th[aria-sort="descending"] .ordenar::after{content:" ↓";opacity:1}
.punto{display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--c);margin-right:7px}
/* texto */
.lectura{border-left:3px solid var(--pulpa);padding:2px 0 2px 12px;margin:14px 0 4px;font-size:14.5px;max-width:78ch}
.lectura span{display:block;font-size:12px;font-weight:650;color:var(--hoja)}
.aviso{border-left:3px solid var(--ambar);padding:2px 0 2px 12px;font-size:14px;max-width:78ch;margin:10px 0}
details{border-top:1px solid var(--linea);padding:10px 0 2px;margin-top:10px}
summary{cursor:pointer;font-weight:600;font-size:14px}
.detalle{padding-top:8px;font-size:13.5px}
pre{background:var(--codigo);padding:12px;border-radius:10px;overflow-x:auto;font-size:12.5px}
.cifra{font-size:30px;font-weight:700;font-stretch:120%;margin:0}.cifra small{font-size:14px;font-weight:500;color:var(--suave);font-stretch:100%}
.cifra.pequeña{font-size:20px;margin-bottom:8px}
/* sello */
.criterios{list-style:none;margin:0;padding:0}
.criterio{display:grid;grid-template-columns:1fr auto auto auto;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid var(--linea)}
.criterio:last-child{border-bottom:0}
.criterio-v{font-weight:650;font-stretch:110%}.criterio-v small{font-weight:400;color:var(--suave);font-stretch:100%}
.criterio a{font-size:13px}
.chip{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12px;font-weight:650;white-space:nowrap}
.chip.ok{background:color-mix(in srgb,var(--hoja) 16%,transparent);color:var(--hoja)}
.chip.mal{background:color-mix(in srgb,var(--mal) 16%,transparent);color:var(--mal)}
.chip.pend{background:color-mix(in srgb,var(--ambar) 18%,transparent);color:var(--ambar)}
/* simulador */
.entradas{display:flex;flex-wrap:wrap;gap:16px;margin-bottom:14px}
.entradas label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:var(--suave)}
.sim input{width:96px}
.sim tr.mejor{background:color-mix(in srgb,var(--pulpa) 22%,transparent)}
.sim td[data-neto]{font-weight:650}
.veredicto{font-size:16px;margin:14px 0 0;font-weight:600}
.figura{width:100%}
footer{margin-top:auto;padding:18px 28px;border-top:1px solid var(--linea);color:var(--suave);font-size:12.5px}
@media (max-width:1000px){
  .rejilla.mitad,.rejilla.dos-uno{grid-template-columns:1fr}
  .hallazgos{grid-template-columns:1fr}.hallazgo{border-left:0;padding:8px 0;border-top:1px solid var(--linea)}
  .hallazgo:first-child{border-top:0}
}
@media (max-width:820px){
  .app{grid-template-columns:1fr}
  .lateral{position:fixed;inset:0 auto 0 0;width:260px;z-index:40;transform:translateX(-100%);transition:transform .2s}
  .app.menu-abierto .lateral{transform:none}
  .menu-btn{display:inline-grid}
  .barra,main,footer{padding-left:16px;padding-right:16px}
  .calendario{grid-template-columns:repeat(6,1fr)}
  .criterio{grid-template-columns:1fr auto}.criterio a{grid-column:1}
  .frescura span{display:none}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = r"""
(() => {
  const figuras = JSON.parse(document.getElementById('figuras').textContent);
  const datos = JSON.parse(document.getElementById('datos-app').textContent);
  const raiz = document.documentElement;
  const dibujadas = new Set();
  const oscuro = () => raiz.dataset.theme ? raiz.dataset.theme === 'dark'
    : matchMedia('(prefers-color-scheme: dark)').matches;
  const tema = () => oscuro() ? {font: '#D8DFCF', grid: 'rgba(200,210,190,.14)'}
                              : {font: '#3A4436', grid: 'rgba(60,70,55,.12)'};

  function dibujar(div) {
    const clave = div.dataset.figura, f = figuras[clave];
    if (!f || !window.Plotly) return;
    const t = tema();
    const layout = Object.assign({}, f.layout, {font: Object.assign({}, f.layout.font, {color: t.font})});
    layout.yaxis = Object.assign({}, f.layout.yaxis, {gridcolor: t.grid});
    if (dibujadas.has(clave)) { Plotly.relayout(div, {'font.color': t.font, 'yaxis.gridcolor': t.grid}); Plotly.Plots.resize(div); return; }
    Plotly.newPlot(div, f.data, layout, {displaylogo: false, responsive: true,
      modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d']});
    dibujadas.add(clave);
  }
  const dibujarVisibles = (cont) => cont.querySelectorAll('.figura').forEach(d => { if (d.offsetParent) dibujar(d); });

  // Navegación entre vistas (#ruta)
  const vistas = [...document.querySelectorAll('.vista')];
  function ir() {
    const id = (location.hash || '#resumen').slice(1).split('?')[0];
    const vista = vistas.find(v => v.id === id) || vistas[0];
    vistas.forEach(v => v.hidden = v !== vista);
    document.querySelectorAll('.nav a').forEach(a => { if (a.getAttribute('href') !== '#' + vista.id) a.removeAttribute('aria-current'); else a.setAttribute('aria-current', 'page'); });
    document.querySelector('.barra-titulo').textContent = vista.dataset.titulo;
    document.title = vista.dataset.titulo + ' · Observatorio del Aguacate Hass';
    document.querySelector('.app').classList.remove('menu-abierto');
    requestAnimationFrame(() => dibujarVisibles(vista));
    window.scrollTo({top: 0});
  }
  addEventListener('hashchange', ir);

  // Selector de plaza en Pronóstico
  function elegir(panelId) {
    document.querySelectorAll('.seg').forEach(b => b.setAttribute('aria-selected', String(b.dataset.panel === panelId)));
    document.querySelectorAll('#pronostico .panel').forEach(p => p.hidden = p.id !== panelId);
    const panel = document.getElementById(panelId);
    if (panel) requestAnimationFrame(() => dibujarVisibles(panel));
  }
  document.querySelectorAll('.seg').forEach(b => b.addEventListener('click', () => elegir(b.dataset.panel)));
  document.querySelectorAll('.plaza[data-mercado]').forEach(a => a.addEventListener('click', () => {
    setTimeout(() => elegir('m' + a.dataset.mercado), 0);
  }));

  // Tablas ordenables y filtro
  document.querySelectorAll('th .ordenar').forEach((btn) => btn.addEventListener('click', () => {
    const th = btn.closest('th'), tabla = th.closest('table'), idx = [...th.parentNode.children].indexOf(th);
    const asc = th.getAttribute('aria-sort') !== 'ascending';
    tabla.querySelectorAll('th').forEach(x => x.removeAttribute('aria-sort'));
    th.setAttribute('aria-sort', asc ? 'ascending' : 'descending');
    const filas = [...tabla.tBodies[0].rows];
    const valor = r => { const c = r.cells[idx]; return c.dataset.orden !== undefined ? parseFloat(c.dataset.orden) : c.textContent.trim().toLowerCase(); };
    filas.sort((a, b) => { const x = valor(a), y = valor(b); return (x > y ? 1 : x < y ? -1 : 0) * (asc ? 1 : -1); });
    filas.forEach(r => tabla.tBodies[0].appendChild(r));
  }));
  document.querySelectorAll('[data-filtra]').forEach(inp => inp.addEventListener('input', () => {
    const q = inp.value.trim().toLowerCase();
    document.querySelectorAll('#' + inp.dataset.filtra + ' tbody tr').forEach(r => { r.hidden = q && !r.textContent.toLowerCase().includes(q); });
  }));

  // Simulador de envío
  const mx = (v, d = 2) => '$' + v.toLocaleString('es-MX', {minimumFractionDigits: d, maximumFractionDigits: d});
  function simular() {
    const precio = parseFloat(document.getElementById('sim-precio')?.value) || 0;
    const ton = parseFloat(document.getElementById('sim-ton')?.value) || 0;
    let mejor = null;
    document.querySelectorAll('.sim tbody tr').forEach(tr => {
      const prima = parseFloat(tr.dataset.prima) / 100;
      const flete = parseFloat(tr.querySelector('[data-flete]').value) || 0;
      const esperado = precio * (1 + prima), neto = esperado - flete, total = neto * ton * 1000;
      tr.querySelector('[data-precio]').textContent = mx(esperado);
      tr.querySelector('[data-neto]').textContent = mx(neto);
      tr.querySelector('[data-total]').textContent = mx(total, 0);
      tr.classList.remove('mejor');
      if (!mejor || neto > mejor.neto) mejor = {tr, neto, total, region: tr.dataset.region};
    });
    const v = document.getElementById('sim-veredicto');
    if (!mejor || !v) return;
    mejor.tr.classList.add('mejor');
    const filas = [...document.querySelectorAll('.sim tbody tr')];
    const sinFlete = filas.every(tr => !(parseFloat(tr.querySelector('[data-flete]').value) > 0));
    v.textContent = sinFlete
      ? 'Escribe tu costo de flete a cada región para comparar cuánto te queda.'
      : `Con tus fletes, ${mejor.region} deja más: ${mx(mejor.neto)} por kilo, ${mx(mejor.total, 0)} por la carga.`;
  }
  document.querySelectorAll('#sim-precio, #sim-ton, [data-flete]').forEach(i => i.addEventListener('input', simular));

  // Tema claro/oscuro
  try { const t = localStorage.getItem('tema'); if (t) raiz.dataset.theme = t; } catch (e) {}
  document.getElementById('tema').addEventListener('click', () => {
    raiz.dataset.theme = oscuro() ? 'light' : 'dark';
    try { localStorage.setItem('tema', raiz.dataset.theme); } catch (e) {}
    dibujadas.forEach(clave => { const d = document.querySelector(`[data-figura="${clave}"]`); if (d && d.offsetParent) dibujar(d); });
  });
  document.querySelector('.menu-btn').addEventListener('click', () => document.querySelector('.app').classList.toggle('menu-abierto'));

  simular();
  ir();
})();
"""

AGUACATE = ("<svg viewBox='0 0 32 32' aria-hidden='true'><path d='M16 2c5 0 8 6 9 11 2 8-2 17-9 17S5 21 7 13C8 8 11 2 16 2z' "
            "fill='#4E6B3A'/><path d='M16 6c4 0 6 5 7 9 1 6-2 12-7 12s-8-6-7-12c1-4 3-9 7-9z' fill='#C3D65A'/>"
            "<circle cx='16' cy='19' r='4.6' fill='#8B5A34'/></svg>")


def generar(salidas: list[Path], base: Path = ROOT) -> str:
    oro = base / "data" / "oro"
    semanas = pd.read_csv(oro / "precios_semanales.csv", parse_dates=["semana"])
    evaluacion = _json(oro / "pronostico" / "evaluacion.json") or []
    for n, r in enumerate(evaluacion, start=1):
        r.setdefault("indice", n)
    matriz_csv = oro / "multivariado" / "matriz_mercados.csv"
    cal = _json(base / "calidad" / "evaluacion-calidad.json")
    ultima = semanas["semana"].max()
    objetivo = semanas[semanas["mercado"].isin([r["mercado"] for r in evaluacion])]
    precio_nacional = float(objetivo[objetivo["semana"] == ultima]["precio_frecuente_mxn_kg"].median()
                            if not objetivo.empty else semanas[semanas["semana"] == ultima]["precio_frecuente_mxn_kg"].median())
    ctx = {
        "oro": oro, "semanas": semanas, "evaluacion": evaluacion, "ultima": ultima,
        "est": _json(oro / "estacionalidad.json"),
        "mv": _json(oro / "multivariado" / "resultados_multivariados.json"),
        "matriz": pd.read_csv(matriz_csv) if matriz_csv.exists() else None,
        "exp": _json(oro / "experimento" / "resultados_experimento.json"),
        "calidad_e3": _json(oro / "calidad_e3.json") or {},
        "cal": cal, "sello": cal["sello_tdl"] if cal else None,
        "disp": (_json(base / "calidad" / "disponibilidad.json") or {}).get("ultimos_14_dias"),
        "precio_nacional": precio_nacional,
    }
    est, mv = ctx["est"], ctx["mv"]
    ctx["hallazgos"] = []
    if est:
        ctx["hallazgos"].append(("temporada", "Cuándo vender",
            f"{est['mes_mas_caro'].capitalize()} es el mes más caro "
            f"({est['indice_por_mes'][est['mes_mas_caro']]['promedio'] - 100:+.0f} %) y "
            f"{est['mes_mas_barato']} el más barato ({est['indice_por_mes'][est['mes_mas_barato']]['promedio'] - 100:+.0f} %)."))
    if mv:
        medias = pd.DataFrame(mv["manova"]["medias_por_region"]).T["prima_relativa_pct"]
        ctx["hallazgos"].append(("plazas", "A dónde enviar",
            f"El {medias.idxmax()} paga {medias.max():+.0f} % sobre el precio nacional del día; "
            f"{medias.idxmin()}, {medias.min():+.0f} %."))
    mejores = [r for r in evaluacion if r.get("proyeccion")]
    if mejores:
        r = max(mejores, key=lambda x: x["mejora_vs_ultimo_precio_pct"])
        ctx["hallazgos"].append(("pronostico", "Cuánto anticipar",
            f"En {nombre_corto(r['mercado'])}, el pronóstico se equivoca "
            f"{pesos(r['metricas'][r['ganador_mae']]['mae'])}/kg, {r['mejora_vs_ultimo_precio_pct']:.0f} % menos "
            "que repetir el último precio."))

    lienzo = Lienzo()
    contenido = {
        "resumen": vista_resumen(ctx), "pronostico": vista_pronostico(ctx, lienzo),
        "temporada": vista_temporada(ctx, lienzo), "plazas": vista_plazas(ctx, lienzo),
        "envio": vista_envio(ctx), "experimento": vista_experimento(ctx, lienzo),
        "redes": vista_redes(ctx, lienzo), "calidad": vista_calidad(ctx), "datos": vista_datos(ctx),
    }
    nav = []
    for clave, etiqueta, _ in VISTAS:
        if clave == "envio":
            nav.append("<div class='sep' role='separator'></div>")
        if clave == "experimento":
            nav.append("<div class='sep' role='separator'></div>")
        nav.append(f"<a href='#{clave}'>{icono(clave)}{etiqueta}</a>")
    vistas = "".join(f"<section class='vista' id='{c}' data-titulo='{escape(t)}' hidden>{contenido[c]}</section>"
                     for c, _, t in VISTAS)
    dias = (pd.Timestamp.now() - ultima).days
    sello_txt = ctx["sello"]["resumen"].split(" criterios")[0] if ctx["sello"] else "—"
    generado = datetime.now(timezone.utc)
    seguro = lambda o: json.dumps(o, ensure_ascii=False, default=str).replace("</", "<\\/")  # noqa: E731
    html = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Observatorio del Aguacate Hass</title>
<meta name="description" content="Precio mayorista del aguacate Hass en las centrales de abasto de México: señal de la semana, pronóstico, temporada, plazas y simulador de envío.">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🥑</text></svg>">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..800&display=swap" rel="stylesheet" media="print" onload="this.media='all'">
<script src="{{PLOTLY}}" charset="utf-8" defer></script>
<style>{CSS}</style></head>
<body><div class="app">
<aside class="lateral" aria-label="Navegación">
<a class="marca" href="#resumen">{AGUACATE}<span><b>Observatorio Hass</b><span>Trusted Data Lab</span></span></a>
<nav class="nav">{''.join(nav)}</nav>
<div class="lateral-pie">
<a class="sello-mini" href="#calidad"><span>Sello TDL</span><b>{escape(sello_txt)}</b></a>
<p>Datos abiertos CC BY 4.0.<br><a href="{REPO}" style="color:inherit">Código en GitHub</a></p></div>
</aside>
<div class="principal">
<header class="barra">
<button type="button" class="icono-btn menu-btn" aria-label="Abrir menú"><svg class="ico" viewBox="0 0 20 20"><path d="M3 5h14M3 10h14M3 15h14"/></svg></button>
<span class="barra-titulo">Panel de decisión</span><span class="espacio"></span>
<span class="frescura{' vieja' if dias > 10 else ''}" title="Generado el {generado:%d/%m/%Y %H:%M} UTC"><i></i><span>Precios al {fecha_larga(str(ultima.date()))}</span></span>
<button type="button" class="icono-btn" id="tema" aria-label="Cambiar tema claro u oscuro"><svg class="ico" viewBox="0 0 20 20"><path d="M10 3a7 7 0 100 14 5.5 5.5 0 010-14z"/></svg></button>
<a class="icono-btn" href="{REPO}" aria-label="Repositorio en GitHub"><svg class="ico" viewBox="0 0 20 20"><path d="M7 15c-3 1-3-1.5-4.5-2M12.5 17v-2.6c0-.8.1-1.3-.4-1.8 2.2-.2 4.4-1 4.4-4.8a3.7 3.7 0 00-1-2.6 3.4 3.4 0 00-.1-2.6s-.8-.3-2.7 1a9.3 9.3 0 00-5 0C5.8 2.3 5 2.6 5 2.6a3.4 3.4 0 00-.1 2.6 3.7 3.7 0 00-1 2.6c0 3.8 2.2 4.6 4.4 4.8-.5.5-.5 1-.4 1.8V17"/></svg></a>
</header>
<main id="contenido">{vistas}</main>
<footer>{' · '.join(EQUIPO)}. Tecnológico Nacional de México, campus Colima. Los pronósticos son estimaciones con
incertidumbre y no constituyen asesoría financiera.</footer>
</div></div>
<script type="application/json" id="figuras">{seguro(lienzo.figuras)}</script>
<script type="application/json" id="datos-app">{seguro({"precio_nacional": precio_nacional})}</script>
<script>window.addEventListener('DOMContentLoaded', () => {{ {JS} }});</script>
</body></html>"""
    # Plotly se sirve desde el mismo sitio (docs/assets): funciona sin internet y no
    # depende de un CDN externo durante una demo en vivo.
    plotly_js = base / "docs" / "assets" / f"plotly-{get_plotlyjs_version()}.min.js"
    if not plotly_js.exists():
        plotly_js.parent.mkdir(parents=True, exist_ok=True)
        for viejo in plotly_js.parent.glob("plotly-*.min.js"):
            viejo.unlink()
        plotly_js.write_text(get_plotlyjs(), encoding="utf-8")
    for ruta in salidas:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        relativo = Path(os.path.relpath(plotly_js, ruta.parent)).as_posix()
        ruta.write_text(html.replace("{PLOTLY}", relativo), encoding="utf-8")
    return html


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, nargs="*",
                        default=[ROOT / "docs" / "index.html", ROOT / "data" / "oro" / "pronostico" / "tablero.html"])
    args = parser.parse_args()
    generar(args.salida)
    for ruta in args.salida:
        print(f"Tablero escrito en {ruta}")
