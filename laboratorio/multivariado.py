"""Mapa multivariado de las centrales de abasto (Análisis Estadístico, unidad 5).

Responde la pregunta analítica de E3 planteada en E0: ¿qué perfiles de centrales de
abasto existen según su nivel de precio, volatilidad, margen mín–máx y dependencia
del origen (Michoacán vs. Jalisco)?

Unidad de análisis: cada central de abasto (mercado). Todas las variables salen de
las cotizaciones SNIIM validadas por la puerta de calidad; no se imputa nada.

  1. Matriz multivariada (6 variables), vector de medias, covarianzas y correlaciones.
  2. Normalidad multivariada: Mardia (sesgo y curtosis) y Q-Q de Mahalanobis.
  3. PCA estandarizado: sedimentación, varianza explicada, cargas, nombres de negocio
     derivados de las cargas y biplot.
  4. Perfiles (clusters) con Ward sobre las variables estandarizadas; k por silueta.
  5. MANOVA por región (Wilks y Pillai) sobre mercado × trimestre, con p-valor por
     permutación de regiones entre mercados completos (no depende de la normalidad),
     y la comparación con ANOVAs separados (corrección de Bonferroni).

Salida en data/oro/multivariado/.
"""

from __future__ import annotations

import json
import pathlib

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import stats
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from statsmodels.formula.api import ols
from statsmodels.multivariate.manova import MANOVA
from statsmodels.stats.anova import anova_lm

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSV_CURADO = ROOT / "data" / "curado" / "precios_aguacate_mexico.csv"
OUT = ROOT / "data" / "oro" / "multivariado"
SEMILLA = 4434
MIN_COTIZACIONES = 100       # mercados con menos datos no forman un perfil confiable
PERMUTACIONES = 999

VARIABLES = {
    "prima_relativa_pct": "Prima de precio vs. mediana nacional del mismo día (%)",
    "volatilidad_cv_pct": "Volatilidad: coeficiente de variación del precio semanal (%)",
    "margen_relativo_pct": "Margen mín–máx relativo al precio frecuente (%)",
    "dependencia_michoacan_pct": "Cotizaciones con origen Michoacán (%)",
    "diversidad_origenes": "Diversidad de orígenes (entropía de Shannon, bits)",
    "actividad_dias_semana": "Días cotizados por semana activa",
}
# Frases de negocio para nombrar componentes según el signo de la carga dominante.
FRASES = {
    "prima_relativa_pct": ("plazas caras", "plazas baratas"),
    "volatilidad_cv_pct": ("precio inestable", "precio estable"),
    "margen_relativo_pct": ("margen amplio", "margen estrecho"),
    "dependencia_michoacan_pct": ("abasto michoacano", "abasto diversificado"),
    "diversidad_origenes": ("muchos orígenes", "pocos orígenes"),
    "actividad_dias_semana": ("cotización frecuente", "cotización esporádica"),
}
REGIONES = {
    "Norte": ["Baja California", "Baja California Sur", "Chihuahua", "Coahuila", "Durango",
              "Nuevo León", "Sinaloa", "Sonora", "Tamaulipas"],
    "Occidente-Bajío": ["Aguascalientes", "Colima", "Guanajuato", "Jalisco", "Michoacán",
                        "Nayarit", "Querétaro", "San Luis Potosí", "Zacatecas"],
    "Centro": ["DF", "México", "Hidalgo", "Morelos", "Puebla", "Guerrero"],
    "Sur-Sureste": ["Campeche", "Chiapas", "Oaxaca", "Quintana Roo", "Tabasco", "Veracruz",
                    "Yucatán"],
}
ESTADO_A_REGION = {estado: region for region, estados in REGIONES.items() for estado in estados}
COLORES = ["#2f7d4f", "#c0632b", "#3b6ea8", "#8a5aa8", "#b8902a", "#4a8f8f"]


def region(mercado: str) -> str:
    estado = mercado.split(":")[0].strip()
    return ESTADO_A_REGION.get(estado, "Sin región")


def _entropia(serie: pd.Series) -> float:
    p = serie.value_counts(normalize=True).to_numpy()
    return float(-(p * np.log2(p)).sum())


def preparar(cot: pd.DataFrame) -> pd.DataFrame:
    """Agrega variables derivadas por cotización: prima vs. nacional y margen."""
    cot = cot.dropna(subset=["frecuente_mxn_kg", "minimo_mxn_kg", "maximo_mxn_kg"]).copy()
    cot["fecha"] = pd.to_datetime(cot["fecha"])
    nacional = cot.groupby("fecha")["frecuente_mxn_kg"].transform("median")
    cot["prima_relativa_pct"] = 100 * (cot["frecuente_mxn_kg"] / nacional - 1)
    cot["margen_relativo_pct"] = 100 * (cot["maximo_mxn_kg"] - cot["minimo_mxn_kg"]) / cot["frecuente_mxn_kg"]
    cot["michoacan"] = cot["origen"].eq("Michoacán")
    cot["semana"] = cot["fecha"] - pd.to_timedelta(cot["fecha"].dt.dayofweek, unit="D")
    cot["trimestre"] = cot["fecha"].dt.to_period("Q").astype(str)
    cot["region"] = cot["mercado"].map(region)
    return cot


def perfil(grupo: pd.DataFrame) -> pd.Series:
    """Las seis variables de un grupo de cotizaciones (un mercado o mercado-trimestre)."""
    semanal = grupo.groupby("semana")["frecuente_mxn_kg"].median()
    dias = grupo.groupby("semana")["fecha"].nunique()
    return pd.Series({
        "prima_relativa_pct": grupo["prima_relativa_pct"].median(),
        "volatilidad_cv_pct": 100 * semanal.std() / semanal.mean() if len(semanal) > 2 else np.nan,
        "margen_relativo_pct": grupo["margen_relativo_pct"].median(),
        "dependencia_michoacan_pct": 100 * grupo["michoacan"].mean(),
        "diversidad_origenes": _entropia(grupo["origen"]),
        "actividad_dias_semana": dias.mean(),
        "cotizaciones": len(grupo),
    })


def matriz_mercados(cot: pd.DataFrame) -> pd.DataFrame:
    conteo = cot["mercado"].value_counts()
    validos = conteo[conteo >= MIN_COTIZACIONES].index
    tabla = (cot[cot["mercado"].isin(validos)]
             .groupby("mercado")[cot.columns.tolist()]
             .apply(perfil))
    tabla["region"] = [region(m) for m in tabla.index]
    return tabla.dropna(subset=list(VARIABLES))


def mardia(X: np.ndarray) -> tuple[dict, np.ndarray]:
    """Prueba de Mardia: sesgo (chi²) y curtosis (z) multivariados."""
    n, p = X.shape
    Xc = X - X.mean(axis=0)
    S = np.cov(X, rowvar=False, bias=True)
    G = Xc @ np.linalg.pinv(S) @ Xc.T
    d2 = np.diag(G)
    b1 = float((G ** 3).sum() / n ** 2)
    b2 = float((d2 ** 2).sum() / n)
    gl = p * (p + 1) * (p + 2) / 6
    p_sesgo = float(stats.chi2.sf(n * b1 / 6, gl))
    z = (b2 - p * (p + 2)) / np.sqrt(8 * p * (p + 2) / n)
    p_curtosis = float(2 * stats.norm.sf(abs(z)))
    normal = p_sesgo >= 0.05 and p_curtosis >= 0.05
    return {
        "n": n, "p": p,
        "b1p_sesgo": b1, "chi2_sesgo": n * b1 / 6, "gl_sesgo": gl, "p_sesgo": p_sesgo,
        "b2p_curtosis": b2, "z_curtosis": float(z), "p_curtosis": p_curtosis,
        "normal_multivariada": normal,
        "interpretacion": (
            "No se rechaza la normalidad multivariada (p ≥ 0.05 en sesgo y curtosis)."
            if normal else
            "Se rechaza la normalidad multivariada. Por eso la significancia del MANOVA "
            "se confirma con una prueba de permutación que no depende de ese supuesto, "
            "y el PCA se usa como herramienta descriptiva."),
    }, d2


def nombrar(cargas: pd.Series) -> str:
    """Nombre de negocio a partir de las dos cargas de mayor magnitud."""
    top = cargas.abs().sort_values(ascending=False).index[:2]
    partes = [FRASES[v][0 if cargas[v] > 0 else 1] for v in top]
    return f"{partes[0].capitalize()} y {partes[1]}"


def pca(Z: np.ndarray, columnas: list[str]) -> tuple[dict, np.ndarray, PCA]:
    modelo = PCA().fit(Z)
    scores = modelo.transform(Z)
    componentes = []
    for i, var in enumerate(modelo.explained_variance_ratio_):
        cargas = pd.Series(modelo.components_[i], index=columnas)
        # Convención: la carga de mayor magnitud es positiva (signo interpretable).
        if cargas[cargas.abs().idxmax()] < 0:
            cargas, scores[:, i] = -cargas, -scores[:, i]
            modelo.components_[i] = -modelo.components_[i]
        componentes.append({
            "componente": f"PC{i + 1}",
            "nombre_negocio": nombrar(cargas),
            "valor_propio": float(modelo.explained_variance_[i]),
            "varianza_explicada_pct": float(100 * var),
            "varianza_acumulada_pct": float(100 * modelo.explained_variance_ratio_[: i + 1].sum()),
            "cargas": cargas.round(4).to_dict(),
        })
    kaiser = int((modelo.explained_variance_ > 1).sum())
    return {"componentes": componentes, "retener_kaiser": kaiser}, scores, modelo


def perfiles(Z: np.ndarray, tabla: pd.DataFrame) -> dict:
    """Clusters jerárquicos de Ward; k entre 2 y 6 por silueta.

    Solo se aceptan particiones en las que cada perfil tiene al menos 3 mercados:
    un "perfil" de uno o dos mercados describe casos aislados, no un tipo de plaza.
    """
    enlace = linkage(Z, method="ward")
    siluetas, admisibles = {}, []
    for k in range(2, min(7, len(Z))):
        etiquetas = fcluster(enlace, k, "maxclust")
        siluetas[k] = float(silhouette_score(Z, etiquetas))
        if np.bincount(etiquetas)[1:].min() >= 3:
            admisibles.append(k)
    k = max(admisibles or siluetas, key=siluetas.get)
    etiquetas = fcluster(enlace, k, "maxclust")
    medias = tabla.assign(perfil=etiquetas).groupby("perfil")[list(VARIABLES)].mean()
    global_ = tabla[list(VARIABLES)].mean()
    desc = {}
    for perfil_id, fila in medias.iterrows():
        z = (fila - global_) / tabla[list(VARIABLES)].std()
        rasgos = [FRASES[v][0 if z[v] > 0 else 1] for v in z.abs().sort_values(ascending=False).index[:2]]
        miembros = tabla.index[etiquetas == perfil_id].tolist()
        desc[int(perfil_id)] = {
            "nombre": f"{rasgos[0].capitalize()}, {rasgos[1]}",
            "mercados": miembros,
            "n": len(miembros),
            "medias": fila.round(2).to_dict(),
        }
    return {"k": k, "siluetas": siluetas, "etiquetas": etiquetas.tolist(), "perfiles": desc}


def _pillai(Y: np.ndarray, grupos: np.ndarray) -> float:
    media = Y.mean(axis=0)
    H = np.zeros((Y.shape[1], Y.shape[1]))
    E = np.zeros_like(H)
    for g in np.unique(grupos):
        Yg = Y[grupos == g]
        d = (Yg.mean(axis=0) - media)[:, None]
        H += len(Yg) * d @ d.T
        R = Yg - Yg.mean(axis=0)
        E += R.T @ R
    return float(np.trace(H @ np.linalg.pinv(H + E)))


def manova(cot: pd.DataFrame, mercados: list[str]) -> dict:
    """MANOVA región sobre mercado × trimestre, con permutación por mercado completo."""
    sub = cot[cot["mercado"].isin(mercados)]
    panel = sub.groupby(["mercado", "trimestre"])[sub.columns.tolist()].apply(perfil)
    panel = panel[panel["cotizaciones"] >= 20].dropna(subset=list(VARIABLES)).reset_index()
    panel["region"] = panel["mercado"].map(region)
    variables = list(VARIABLES)
    Z = panel[variables].apply(lambda s: (s - s.mean()) / s.std())
    datos = Z.assign(region=panel["region"].to_numpy())
    prueba = MANOVA.from_formula(" + ".join(variables) + " ~ C(region)", data=datos).mv_test()
    tabla = prueba.results["C(region)"]["stat"]

    def fila(nombre):
        r = tabla.loc[nombre]
        return {"valor": float(r["Value"]), "F": float(r["F Value"]),
                "gl_num": float(r["Num DF"]), "gl_den": float(r["Den DF"]), "p": float(r["Pr > F"])}

    # Permutación: se barajan las regiones entre mercados completos, para respetar que
    # los trimestres de un mismo mercado no son independientes.
    Y = Z.to_numpy()
    obs = _pillai(Y, panel["region"].to_numpy())
    reg_mercado = panel.drop_duplicates("mercado").set_index("mercado")["region"]
    rng = np.random.default_rng(SEMILLA)
    mayores = 0
    for _ in range(PERMUTACIONES):
        barajado = dict(zip(reg_mercado.index, rng.permutation(reg_mercado.to_numpy())))
        mayores += _pillai(Y, panel["mercado"].map(barajado).to_numpy()) >= obs
    p_perm = (mayores + 1) / (PERMUTACIONES + 1)

    anovas = {}
    for v in variables:
        modelo = ols(f"{v} ~ C(region)", data=panel).fit()
        p = float(anova_lm(modelo, typ=2).loc["C(region)", "PR(>F)"])
        anovas[v] = {"p": p, "p_bonferroni": min(1.0, p * len(variables)),
                     "eta2": float(modelo.rsquared)}
    medias = panel.groupby("region")[variables].mean().round(2)
    return {
        "unidad": "mercado × trimestre",
        "observaciones": int(len(panel)),
        "mercados": int(panel["mercado"].nunique()),
        "grupos": panel["region"].value_counts().to_dict(),
        "wilks": fila("Wilks' lambda"),
        "pillai": fila("Pillai's trace"),
        "pillai_p_permutacion": p_perm,
        "permutaciones": PERMUTACIONES,
        "significativo": bool(p_perm < 0.05),
        "anovas_separados": anovas,
        "medias_por_region": medias.to_dict(orient="index"),
        "por_que_no_varios_anova": (
            f"Con {len(variables)} ANOVAs separados al 5 % la probabilidad de al menos un "
            f"falso positivo sube a {100 * (1 - 0.95 ** len(variables)):.0f} %, y cada ANOVA "
            "ignora que las variables están correlacionadas. MANOVA prueba todas a la vez "
            "con un solo nivel de significancia y usa la matriz de covarianzas."),
    }


# ----------------------------------------------------------------- gráficas
def _layout(fig, titulo, x, y):
    fig.update_layout(title=titulo, xaxis_title=x, yaxis_title=y, template="plotly_white",
                      font=dict(family="Inter, system-ui, sans-serif", size=13),
                      margin=dict(l=60, r=20, t=60, b=50), legend=dict(orientation="h", y=-0.2))
    return fig


def graficas(res: dict, tabla: pd.DataFrame, scores: np.ndarray, d2: np.ndarray, modelo: PCA,
             out: pathlib.Path = OUT) -> None:
    comps = res["pca"]["componentes"]
    nombres = [c["componente"] for c in comps]
    scree = go.Figure()
    scree.add_bar(x=nombres, y=[c["varianza_explicada_pct"] for c in comps],
                  name="Varianza explicada", marker_color="#2f7d4f")
    scree.add_scatter(x=nombres, y=[c["varianza_acumulada_pct"] for c in comps],
                      name="Acumulada", mode="lines+markers", line=dict(color="#c0632b"))
    _layout(scree, "Sedimentación del PCA", "Componente", "% de varianza")
    scree.write_html(out / "sedimentacion_pca.html", include_plotlyjs="cdn", full_html=False)

    n, p = d2.shape[0], len(VARIABLES)
    teo = stats.chi2.ppf((np.arange(1, n + 1) - 0.5) / n, df=p)
    qq = go.Figure()
    qq.add_scatter(x=teo, y=np.sort(d2), mode="markers", name="Mercados",
                   marker=dict(color="#3b6ea8", size=8))
    lim = float(max(teo.max(), d2.max()))
    qq.add_scatter(x=[0, lim], y=[0, lim], mode="lines", name="Normal multivariada",
                   line=dict(dash="dash", color="#888"))
    _layout(qq, "Q-Q de distancias de Mahalanobis", f"Cuantiles χ² ({p} gl)", "Distancia² observada")
    qq.write_html(out / "qq_mahalanobis.html", include_plotlyjs="cdn", full_html=False)

    etiquetas = np.array(res["perfiles"]["etiquetas"])
    bi = go.Figure()
    for i, (pid, info) in enumerate(res["perfiles"]["perfiles"].items()):
        m = etiquetas == pid
        bi.add_scatter(x=scores[m, 0], y=scores[m, 1], mode="markers+text",
                       text=[t.split(":")[0] for t in tabla.index[m]], textposition="top center",
                       textfont=dict(size=9), hovertext=tabla.index[m].tolist(), hoverinfo="text",
                       marker=dict(size=11, color=COLORES[i % len(COLORES)]),
                       name=f"Perfil {pid}: {info['nombre']}")
    escala = float(np.abs(scores[:, :2]).max()) * 0.9
    for j, var in enumerate(VARIABLES):
        x, y = modelo.components_[0, j] * escala, modelo.components_[1, j] * escala
        bi.add_annotation(x=x, y=y, ax=0, ay=0, xref="x", yref="y", axref="x", ayref="y",
                          showarrow=True, arrowhead=2, arrowcolor="#555", arrowwidth=1.4)
        bi.add_annotation(x=x * 1.12, y=y * 1.12, text=var.split("_")[0], showarrow=False,
                          font=dict(size=11, color="#333"))
    _layout(bi, "Mapa de centrales de abasto (biplot PC1 × PC2)",
            f"PC1 · {comps[0]['nombre_negocio']} ({comps[0]['varianza_explicada_pct']:.1f} %)",
            f"PC2 · {comps[1]['nombre_negocio']} ({comps[1]['varianza_explicada_pct']:.1f} %)")
    bi.update_layout(height=620)
    bi.write_html(out / "biplot_pca.html", include_plotlyjs="cdn", full_html=False)


def ejecutar(csv_path: str | pathlib.Path = CSV_CURADO, out: pathlib.Path = OUT) -> dict:
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cot = preparar(pd.read_csv(csv_path))
    tabla = matriz_mercados(cot)
    variables = list(VARIABLES)
    X = tabla[variables].to_numpy(dtype=float)
    Z = StandardScaler().fit_transform(X)

    prueba_mardia, d2 = mardia(Z)
    res_pca, scores, modelo = pca(Z, variables)
    res_perfiles = perfiles(Z, tabla)
    res_manova = manova(cot, tabla.index.tolist())

    tabla_salida = tabla.assign(
        PC1=scores[:, 0], PC2=scores[:, 1], perfil=res_perfiles["etiquetas"])
    tabla_salida.round(4).to_csv(out / "matriz_mercados.csv", index_label="mercado")

    resultados = {
        "_meta": {
            "generado_utc": pd.Timestamp.now(tz="UTC").isoformat(),
            "fuente": pathlib.Path(csv_path).name,
            "unidad_de_analisis": "central de abasto (mercado)",
            "mercados": int(len(tabla)),
            "min_cotizaciones_por_mercado": MIN_COTIZACIONES,
            "variables": VARIABLES,
        },
        "matrices": {
            "vector_medias": tabla[variables].mean().round(4).to_dict(),
            "covarianzas": tabla[variables].cov().round(4).to_dict(),
            "correlaciones": tabla[variables].corr().round(4).to_dict(),
        },
        "mardia": prueba_mardia,
        "pca": res_pca,
        "perfiles": res_perfiles,
        "manova": res_manova,
    }
    graficas(resultados, tabla, scores, d2, modelo, out)
    (out / "resultados_multivariados.json").write_text(
        json.dumps(resultados, ensure_ascii=False, indent=2, default=float), encoding="utf-8")
    return resultados


if __name__ == "__main__":
    r = ejecutar()
    c = r["pca"]["componentes"]
    print(f"Mercados: {r['_meta']['mercados']} · variables: {len(VARIABLES)}")
    print(f"Mardia: p_sesgo={r['mardia']['p_sesgo']:.4f} p_curtosis={r['mardia']['p_curtosis']:.4f}")
    for comp in c[:3]:
        print(f"{comp['componente']} {comp['varianza_explicada_pct']:.1f}% · {comp['nombre_negocio']}")
    print(f"Perfiles (k={r['perfiles']['k']}):")
    for pid, info in r["perfiles"]["perfiles"].items():
        print(f"  {pid}. {info['nombre']} ({info['n']} mercados)")
    m = r["manova"]
    print(f"MANOVA región: Wilks={m['wilks']['valor']:.3f} p={m['wilks']['p']:.2g} · "
          f"Pillai={m['pillai']['valor']:.3f} p={m['pillai']['p']:.2g} · "
          f"p permutación={m['pillai_p_permutacion']:.3f}")
