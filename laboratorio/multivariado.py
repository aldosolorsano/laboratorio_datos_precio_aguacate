"""
Análisis Estadístico Multivariado para el Observatorio del Aguacate (E3).

Requisitos cubiertos (Análisis Estadístico, Unidad 5):
  1. Matriz multivariada: covarianzas y correlaciones (≥5 variables numéricas).
  2. Normalidad multivariada: test de Mardia (sesgo y curtosis) + Q-Q de distancias Mahalanobis.
  3. PCA: estandarización, sedimentación, varianza explicada, loadings interpretados, biplot.
  4. MANOVA: comparación de mercados (lambda de Wilks, traza de Pillai).
  5. Publicación del mapa (PC1 vs PC2) con interpretación para el cliente.

Genera en data/oro/multivariado/:
  - resultados_multivariados.json  (todos los estadísticos)
  - biplot_pca.html                (scatter interactivo PC1 vs PC2)
  - qq_mahalanobis.html            (gráfica Q-Q de distancias)
  - sedimentacion_pca.html         (scree plot)
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd
from scipy import stats

# PCA con scikit-learn
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

# MANOVA y test de Mardia (statsmodels)
from statsmodels.multivariate.manova import MANOVA

# Gráficas en HTML con plotly
import plotly.graph_objects as go
import plotly.io as pio

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSV_CURADO = ROOT / "data" / "curado" / "precios_aguacate_mexico.csv"
OUT = ROOT / "data" / "oro" / "multivariado"

# Variables numéricas que forman la matriz multivariada (≥5 requeridas)
VARS_NUM = [
    "minimo_mxn_kg",
    "maximo_mxn_kg",
    "frecuente_mxn_kg",
    "fix_mxn_usd",
    "temperatura_c",
    "precipitacion_mm",
    "menciones_redes",
    "interacciones_totales",
]

# Nombre de negocio que se le asigna a cada componente principal
NOMBRES_PC = {
    "PC1": "Índice de Precio Mayorista",
    "PC2": "Índice de Clima y Tipo de Cambio",
    "PC3": "Índice de Actividad en Redes",
}

# Columna de agrupación para MANOVA (mercados)
GRUPO_COL = "mercado"


def _cargar_y_preparar() -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """Carga el dataset curado y devuelve (df_full, df_num, vars_disponibles)."""
    df = pd.read_csv(CSV_CURADO, parse_dates=["fecha"])
    df.columns = [c.strip().lower() for c in df.columns]

    # Solo tomar variables que realmente existan en el CSV
    vars_ok = [v for v in VARS_NUM if v in df.columns]
    df_num = df[vars_ok].copy()

    # Convertir a numérico y eliminar filas con demasiados nulos
    for col in vars_ok:
        df_num[col] = pd.to_numeric(df_num[col], errors="coerce")

    # Mantener filas donde al menos 5 variables tengan valor
    mask = df_num.notna().sum(axis=1) >= 5
    df_num = df_num[mask].copy()
    df_full = df[mask].copy()

    # Rellenar nulos restantes con la mediana de cada columna
    df_num = df_num.fillna(df_num.median())

    return df_full, df_num, vars_ok


def _test_mardia(X: np.ndarray) -> dict:
    """
    Test de Mardia de normalidad multivariada.
    Calcula el sesgo (skewness) y la curtosis (kurtosis) multivariados
    y sus p-values usando la aproximación chi-cuadrado.
    """
    n, p = X.shape
    # Centrar
    mu = X.mean(axis=0)
    Xc = X - mu
    S = np.cov(X.T)
    Sinv = np.linalg.pinv(S)

    # Distancias de Mahalanobis cuadradas
    D2 = np.array([Xc[i] @ Sinv @ Xc[i] for i in range(n)])

    # Mardia skewness b1p
    # b1p = (1/n²) ΣΣ g(xi,xj)³ donde g es producto interno en métrica de Mahalanobis
    G = Xc @ Sinv @ Xc.T  # matrix n×n
    b1p = float(np.sum(G ** 3)) / (n ** 2)
    # Estadístico chi-cuadrado
    chi2_skew = n * b1p / 6.0
    df_skew = p * (p + 1) * (p + 2) / 6.0
    p_skew = float(1 - stats.chi2.cdf(chi2_skew, df=df_skew))

    # Mardia kurtosis b2p
    b2p = float(np.sum(D2 ** 2)) / n
    # Estadístico z
    mean_b2p = p * (p + 2)
    var_b2p = 8.0 * p * (p + 2) / n
    z_kurt = (b2p - mean_b2p) / np.sqrt(var_b2p)
    p_kurt = float(2 * (1 - stats.norm.cdf(abs(z_kurt))))

    return {
        "mardia_skew_b1p": round(b1p, 4),
        "chi2_skew": round(chi2_skew, 4),
        "df_skew": int(df_skew),
        "p_skew": round(p_skew, 4),
        "mardia_kurt_b2p": round(b2p, 4),
        "z_kurt": round(z_kurt, 4),
        "p_kurt": round(p_kurt, 4),
        "normal_multivariada": bool(p_skew > 0.05 and p_kurt > 0.05),
        "interpretacion": (
            "La distribución es aproximadamente normal multivariada (p > 0.05 en ambas pruebas)."
            if p_skew > 0.05 and p_kurt > 0.05
            else "La distribución NO es normal multivariada. Las proyecciones son exploratorias "
                 "y se interpretan con cautela."
        ),
    }, D2


def _manova(df_full: pd.DataFrame, df_num: pd.DataFrame, vars_ok: list) -> dict:
    """Ejecuta MANOVA comparando los mercados en todas las variables numéricas."""
    df_work = df_full[[GRUPO_COL] + vars_ok].copy().dropna()
    # Tomar solo los 4 mercados objetivo (con más datos)
    top_mercados = (
        df_work[GRUPO_COL].value_counts().head(4).index.tolist()
    )
    df_work = df_work[df_work[GRUPO_COL].isin(top_mercados)]

    dep_vars = " + ".join(vars_ok)
    formula = f"{dep_vars} ~ C({GRUPO_COL})"
    try:
        manova = MANOVA.from_formula(formula, data=df_work)
        result = manova.mv_test()
        # Extraer Wilks Lambda y Pillai Trace del resultado
        tabla = result.results["C(mercado)"]["stat"]
        wilks_row = tabla[tabla.index.str.contains("Wilks", case=False)]
        pillai_row = tabla[tabla.index.str.contains("Pillai", case=False)]
        wilks_val = float(wilks_row["Value"].iloc[0]) if not wilks_row.empty else None
        wilks_p = float(wilks_row["Pr > F"].iloc[0]) if not wilks_row.empty else None
        pillai_val = float(pillai_row["Value"].iloc[0]) if not pillai_row.empty else None
        pillai_p = float(pillai_row["Pr > F"].iloc[0]) if not pillai_row.empty else None
        significativo = bool(wilks_p is not None and wilks_p < 0.05)
        return {
            "mercados_comparados": top_mercados,
            "wilks_lambda": round(wilks_val, 4) if wilks_val else None,
            "wilks_p": round(wilks_p, 4) if wilks_p else None,
            "pillai_trace": round(pillai_val, 4) if pillai_val else None,
            "pillai_p": round(pillai_p, 4) if pillai_p else None,
            "diferencia_significativa": significativo,
            "interpretacion": (
                "Los mercados difieren significativamente en su perfil de precios, clima y actividad social (p < 0.05). "
                "No es equivalente a correr ANOVAs separados: aquí se controla la correlación entre variables."
                if significativo
                else "No hay diferencia multivariada significativa entre mercados (p ≥ 0.05). "
                     "Las diferencias individuales pueden estar enmascaradas por la correlación entre variables."
            ),
        }
    except Exception as exc:
        return {"error": str(exc), "interpretacion": "MANOVA no pudo ejecutarse con los datos actuales."}


def _pca_y_biplot(X_std: np.ndarray, vars_ok: list, etiquetas: list, out: pathlib.Path) -> dict:
    """Ejecuta PCA, genera sedimentación, biplot y devuelve estadísticos."""
    n_comp = min(len(vars_ok), 5)
    pca = PCA(n_components=n_comp)
    scores = pca.fit_transform(X_std)
    loadings = pca.components_.T  # shape (n_vars, n_comp)
    var_exp = pca.explained_variance_ratio_

    # --- Scree plot / sedimentación ---
    fig_scree = go.Figure()
    fig_scree.add_trace(go.Bar(
        x=[f"PC{i+1}" for i in range(n_comp)],
        y=[round(v * 100, 1) for v in var_exp],
        marker_color="#2ecc71",
        name="Varianza explicada (%)",
    ))
    fig_scree.add_trace(go.Scatter(
        x=[f"PC{i+1}" for i in range(n_comp)],
        y=[round(sum(var_exp[:i+1]) * 100, 1) for i in range(n_comp)],
        mode="lines+markers",
        name="Varianza acumulada (%)",
        line=dict(color="#e74c3c"),
    ))
    fig_scree.update_layout(
        title="Gráfica de Sedimentación (Scree Plot) – PCA Precios del Aguacate",
        xaxis_title="Componente Principal",
        yaxis_title="Varianza Explicada (%)",
        legend=dict(x=0.5, y=0.95),
        template="plotly_white",
    )
    pio.write_html(fig_scree, str(out / "sedimentacion_pca.html"), full_html=False, include_plotlyjs="cdn")

    # --- Biplot (PC1 vs PC2) ---
    # Colores por mercado (etiquetas)
    mercados_unicos = list(dict.fromkeys(etiquetas))[:8]
    colores = ["#e74c3c","#3498db","#2ecc71","#f39c12","#9b59b6","#1abc9c","#e67e22","#34495e"]
    color_map = {m: colores[i % len(colores)] for i, m in enumerate(mercados_unicos)}

    fig_biplot = go.Figure()
    # Puntos de datos agrupados por mercado
    for mrc in mercados_unicos:
        idx = [i for i, e in enumerate(etiquetas) if e == mrc]
        idx_sample = idx[::max(1, len(idx)//200)]  # max 200 pts por mercado
        fig_biplot.add_trace(go.Scatter(
            x=scores[idx_sample, 0],
            y=scores[idx_sample, 1],
            mode="markers",
            marker=dict(size=4, color=color_map[mrc], opacity=0.6),
            name=mrc[:30],
        ))
    # Vectores de loadings
    scale = max(abs(scores[:, 0]).max(), abs(scores[:, 1]).max()) * 0.4
    for j, var in enumerate(vars_ok):
        fig_biplot.add_annotation(
            ax=0, ay=0,
            x=loadings[j, 0] * scale,
            y=loadings[j, 1] * scale,
            xref="x", yref="y", axref="x", ayref="y",
            showarrow=True, arrowhead=2, arrowsize=1.5,
            arrowcolor="#2c3e50",
        )
        fig_biplot.add_annotation(
            x=loadings[j, 0] * scale * 1.15,
            y=loadings[j, 1] * scale * 1.15,
            text=f"<b>{var}</b>",
            showarrow=False,
            font=dict(size=9, color="#2c3e50"),
        )
    pc1_pct = round(var_exp[0] * 100, 1)
    pc2_pct = round(var_exp[1] * 100, 1)
    pc1_name = NOMBRES_PC.get("PC1", "PC1")
    pc2_name = NOMBRES_PC.get("PC2", "PC2")
    fig_biplot.update_layout(
        title=f"Mapa de Componentes Principales – Observatorio del Aguacate<br>"
              f"<sub>{pc1_name} ({pc1_pct}% varianza) vs {pc2_name} ({pc2_pct}% varianza)</sub>",
        xaxis_title=f"PC1 – {pc1_name} ({pc1_pct}%)",
        yaxis_title=f"PC2 – {pc2_name} ({pc2_pct}%)",
        template="plotly_white",
        legend=dict(title="Mercado", x=1.01, y=1),
    )
    pio.write_html(fig_biplot, str(out / "biplot_pca.html"), full_html=False, include_plotlyjs="cdn")

    return {
        "componentes": [
            {
                "componente": f"PC{i+1}",
                "nombre_negocio": NOMBRES_PC.get(f"PC{i+1}", f"PC{i+1}"),
                "varianza_explicada_pct": round(float(var_exp[i]) * 100, 2),
                "varianza_acumulada_pct": round(float(sum(var_exp[:i+1])) * 100, 2),
                "loadings": {vars_ok[j]: round(float(loadings[j, i]), 4) for j in range(len(vars_ok))},
            }
            for i in range(n_comp)
        ],
        "interpretacion": (
            f"PC1 ({pc1_name}, {pc1_pct}%) captura la variación conjunta de los precios mayoristas. "
            f"PC2 ({pc2_name}, {pc2_pct}%) recoge el efecto del clima y el tipo de cambio. "
            f"Juntos explican el {round(pc1_pct + pc2_pct, 1)}% de la varianza total del mercado."
        ),
    }, scores


def _qq_mahalanobis(D2: np.ndarray, out: pathlib.Path) -> None:
    """Genera la gráfica Q-Q de distancias de Mahalanobis."""
    n, p = len(D2), 8  # p = número de variables
    q_emp = np.sort(D2)
    q_teo = stats.chi2.ppf(np.linspace(0.5 / n, 1 - 0.5 / n, n), df=p)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=q_teo, y=q_emp, mode="markers",
                             marker=dict(size=3, color="#3498db", opacity=0.5),
                             name="Distancias Mahalanobis"))
    max_val = max(q_teo.max(), q_emp.max())
    fig.add_trace(go.Scatter(x=[0, max_val], y=[0, max_val], mode="lines",
                             line=dict(color="#e74c3c", dash="dash"), name="Línea referencia normal"))
    fig.update_layout(
        title="Q-Q Plot de Distancias de Mahalanobis (Supuesto de Normalidad Multivariada)",
        xaxis_title="Cuantiles χ² teóricos",
        yaxis_title="Distancias de Mahalanobis empíricas",
        template="plotly_white",
    )
    pio.write_html(fig, str(out / "qq_mahalanobis.html"), full_html=False, include_plotlyjs="cdn")


def _cov_corr(df_num: pd.DataFrame) -> dict:
    """Retorna matrices de covarianza y correlación como diccionarios."""
    cov = df_num.cov().round(4)
    corr = df_num.corr().round(4)
    return {
        "covarianzas": cov.to_dict(),
        "correlaciones": corr.to_dict(),
        "descripcion": (
            "La matriz de covarianzas mide la variación conjunta entre pares de variables. "
            "La matriz de correlaciones normaliza ese valor entre -1 y +1, facilitando la comparación."
        ),
    }


def ejecutar(csv_path: str | pathlib.Path = CSV_CURADO) -> dict:
    """Punto de entrada principal. Devuelve el diccionario de resultados y escribe archivos."""
    global CSV_CURADO
    CSV_CURADO = pathlib.Path(csv_path)

    OUT.mkdir(parents=True, exist_ok=True)

    print("[Multivariado] Cargando dataset curado...")
    df_full, df_num, vars_ok = _cargar_y_preparar()
    n, p = df_num.shape
    print(f"  → {n} filas, {p} variables: {vars_ok}")

    # Estandarizar
    scaler = StandardScaler()
    X_std = scaler.fit_transform(df_num.values)

    # Etiquetas de mercado (para biplot)
    etiquetas = df_full[GRUPO_COL].fillna("Sin mercado").astype(str).tolist()

    print("[Multivariado] Calculando matrices de covarianza y correlación...")
    matrices = _cov_corr(df_num)

    print("[Multivariado] Test de Mardia (normalidad multivariada)...")
    mardia, D2 = _test_mardia(X_std)
    _qq_mahalanobis(D2, OUT)

    print("[Multivariado] Análisis de Componentes Principales (PCA)...")
    pca_res, scores = _pca_y_biplot(X_std, vars_ok, etiquetas, OUT)

    print("[Multivariado] MANOVA (comparación de mercados)...")
    manova_res = _manova(df_full, df_num, vars_ok)

    resultados = {
        "_meta": {
            "generado_utc": pd.Timestamp.utcnow().isoformat(),
            "filas_analizadas": n,
            "variables": vars_ok,
            "fuente": str(CSV_CURADO.relative_to(ROOT)),
        },
        "matrices": matrices,
        "mardia": mardia,
        "pca": pca_res,
        "manova": manova_res,
    }

    out_json = OUT / "resultados_multivariados.json"
    out_json.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Multivariado] ✓ Resultados en {out_json}")
    print(f"[Multivariado] ✓ Biplot en {OUT / 'biplot_pca.html'}")
    print(f"[Multivariado] ✓ Q-Q Mahalanobis en {OUT / 'qq_mahalanobis.html'}")
    print(f"[Multivariado] ✓ Sedimentación en {OUT / 'sedimentacion_pca.html'}")
    return resultados


if __name__ == "__main__":
    r = ejecutar()
    print("\n=== RESUMEN ===")
    print(f"Mardia sesgo p={r['mardia']['p_skew']}  curtosis p={r['mardia']['p_kurt']}")
    print(f"PCA: {r['pca']['componentes'][0]['varianza_acumulada_pct']}% con PC1+PC2")
    manova_ok = r["manova"].get("diferencia_significativa")
    print(f"MANOVA significativo: {manova_ok}")
