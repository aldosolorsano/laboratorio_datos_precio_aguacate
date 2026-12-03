"""Laboratorio estadístico: pronóstico, multivariado, experimento y tablero."""

import json

import numpy as np
import pandas as pd
import pytest

from laboratorio import estacionalidad, experimento, multivariado, pronostico, tablero
from tests.conftest import escribir_json


# ------------------------------------------------------------------ pronóstico
def test_pronostico_cuatro_modelos_y_eleccion_por_error(serie_semanal, tmp_path):
    resultados = pronostico.ejecutar(serie_semanal, tmp_path)
    largo = next(r for r in resultados if r["mercado"].endswith("largo"))
    assert set(largo["metricas"]) == {"Suavizamiento simple", "Holt", "Holt-Winters", "ARIMA"}
    ganador = min(largo["metricas"], key=lambda n: largo["metricas"][n]["mae"])
    assert largo["ganador_mae"] == ganador
    assert largo["escala_modelo"] in {"original", "log"}
    assert set(largo["comparacion_escalas"]) == {"original", "log"}
    assert len(largo["proyeccion"]) == pronostico.HORIZONTE
    for semana in largo["proyeccion"]:
        assert semana["inferior_95"] <= semana["precio"] <= semana["superior_95"]
    # El diagnóstico se calcula: es el resultado de Ljung-Box, no una constante.
    assert largo["diagnostico_residuos_aprobado"] == (largo["ljung_box_p"] >= 0.05)
    assert (tmp_path / f"prueba-{largo['indice']}.csv").exists()
    json.loads((tmp_path / "evaluacion.json").read_text(encoding="utf-8"))


def test_pronostico_no_se_publica_con_serie_corta(serie_semanal, tmp_path):
    resultados = pronostico.ejecutar(serie_semanal, tmp_path)
    corto = next(r for r in resultados if r["mercado"].endswith("corto"))
    assert "metricas" not in corto and "insuficiente" in corto["estado"]
    assert corto["semanas_contiguas"] < pronostico.MIN_SEMANAS


def test_valores_no_calculables_quedan_nulos():
    assert pronostico._p(float("nan")) is None
    assert pronostico._p("x") is None
    assert pronostico._p(0.25) == 0.25


def test_descomposicion_justificada():
    semanas = pd.date_range("2024-01-01", periods=60, freq="W-MON")
    nivel = np.linspace(10, 100, 60)
    proporcional = pd.Series(nivel * (1 + 0.2 * np.sin(np.arange(60))), index=semanas)
    constante = pd.Series(50 + 3 * np.sin(np.arange(60)), index=semanas)
    assert pronostico.tipo_descomposicion(proporcional, 8)["modelo"] == "multiplicative"
    assert pronostico.tipo_descomposicion(constante, 8)["modelo"] == "additive"


def test_estacionalidad_sobre_dataset_real(curado, tmp_path):
    r = estacionalidad.ejecutar(curado, tmp_path / "est.json")
    assert r["meses_observados"] >= 24
    assert len(r["indice_por_mes"]) == 12
    assert 0 <= r["kruskal_wallis"]["p"] <= 1
    promedio = np.mean([m["promedio"] for m in r["indice_por_mes"].values()])
    assert 90 < promedio < 110      # el índice se centra en 100


# --------------------------------------------------------------- multivariado
@pytest.fixture(scope="module")
def mv(curado, tmp_path_factory):
    out = tmp_path_factory.mktemp("mv")
    return multivariado.ejecutar(curado, out), out


def test_multivariado_matriz_y_salidas(mv):
    res, out = mv
    assert len(res["_meta"]["variables"]) >= 5
    assert res["_meta"]["mercados"] >= 30
    for archivo in ("biplot_pca.html", "qq_mahalanobis.html", "sedimentacion_pca.html",
                    "matriz_mercados.csv", "resultados_multivariados.json"):
        assert (out / archivo).exists()
    corr = pd.DataFrame(res["matrices"]["correlaciones"])
    assert np.allclose(np.diag(corr), 1.0)


def test_mardia_pca_y_manova(mv):
    res, _ = mv
    assert 0 <= res["mardia"]["p_sesgo"] <= 1 and 0 <= res["mardia"]["p_curtosis"] <= 1
    comps = res["pca"]["componentes"]
    assert abs(comps[-1]["varianza_acumulada_pct"] - 100) < 1e-6
    assert all(c["nombre_negocio"] for c in comps)
    m = res["manova"]
    assert 0 < m["wilks"]["valor"] < 1 and 0 < m["pillai"]["valor"] < 4
    assert 0 < m["pillai_p_permutacion"] <= 1
    assert set(m["anovas_separados"]) == set(res["_meta"]["variables"])


def test_perfiles_con_al_menos_tres_mercados(mv):
    res, _ = mv
    assert all(p["n"] >= 3 for p in res["perfiles"]["perfiles"].values())


def test_todas_las_plazas_tienen_region(curado):
    mercados = pd.read_csv(curado, usecols=["mercado"])["mercado"].unique()
    assert all(multivariado.region(m) != "Sin región" for m in mercados)


def test_nombre_de_componente_sigue_las_cargas():
    cargas = pd.Series({"prima_relativa_pct": 0.8, "volatilidad_cv_pct": -0.5, "margen_relativo_pct": 0.1,
                        "dependencia_michoacan_pct": 0, "diversidad_origenes": 0, "actividad_dias_semana": 0})
    assert multivariado.nombrar(cargas) == "Plazas caras y precio estable"


# --------------------------------------------------------------- experimento
def test_matrices_fraccionadas_y_alias():
    completo = experimento.matriz_2k(list("ABCD"))
    fraccion = experimento.fraccion_2k1(list("ABCD"))
    assert len(completo) == 16 and len(fraccion) == 8
    assert (fraccion["D"] == fraccion["A"] * fraccion["B"] * fraccion["C"]).all()
    assert (fraccion.prod(axis=1) == 1).all()            # I = ABCD
    alias = {a["efecto"]: a["confundido_con"] for a in experimento.alias_2k1()}
    assert alias["A"] == "BCD" and alias["AB"] == "CD" and len(alias) == 7


def test_parsers_coinciden(muestra_html):
    for ruta in muestra_html.glob("*.html"):
        texto = ruta.read_text(encoding="utf-8")
        assert experimento.filas_lxml(texto) == experimento.filas_bs4(texto)


def test_experimento_completo_en_muestra(muestra_html, tmp_path):
    res = experimento.ejecutar(replicas=2, confirmaciones=2, muestra=muestra_html, out=tmp_path)
    assert res["tasa_error_max_pct"] == 0
    corridas = pd.read_csv(tmp_path / "corridas.csv")
    assert len(corridas[corridas["diseno"] == "2^3"]) == 16
    assert set(corridas[corridas["diseno"] == "2^3"]["bloque"]) == {1, 2}
    assert res["confirmacion"]["configuracion"]["parser"] in {"lxml", "html.parser"}
    assert "Shapiro" not in res["factorial_2k"]["supuestos"]  # claves en español
    assert 0 <= res["factorial_2k"]["supuestos"]["shapiro_p"] <= 1
    assert (tmp_path / "interaccion_2k.html").exists()


# ------------------------------------------------------------------- tablero
def test_tablero_se_genera_solo_con_resultados_calculados(salida, curado, serie_semanal, tmp_path, mv):
    base = tmp_path / "base"
    oro = base / "data" / "oro"
    (oro / "multivariado").mkdir(parents=True)
    semanas = pd.read_csv(serie_semanal)
    semanas.to_csv(oro / "precios_semanales.csv", index=False)
    pronostico.ejecutar(serie_semanal, oro / "pronostico")
    res, out_mv = mv
    for archivo in ("resultados_multivariados.json", "matriz_mercados.csv"):
        (oro / "multivariado" / archivo).write_bytes((out_mv / archivo).read_bytes())
    (oro / "calidad_e3.json").write_bytes((salida / "oro" / "calidad_e3.json").read_bytes())
    estacionalidad.ejecutar(curado, oro / "estacionalidad.json")
    pd.DataFrame({"fecha": pd.date_range("2026-11-01", periods=10).strftime("%Y-%m-%d"),
                  "menciones_redes": 1, "interacciones_totales": 3}).to_csv(
        oro / "redes_metricas_diarias.csv", index=False)
    escribir_json(base / "calidad" / "evaluacion-calidad.json", {"sello_tdl": {
        "resumen": "5 de 6 criterios cumplidos con evidencia",
        "criterios": [{"criterio": "Cobertura", "valor": 70, "unidad": "%", "umbral": "≥ 60 %",
                       "estado": "cumple", "evidencia": "calidad/cobertura.json"}]},
        "iso25012": {"inherentes": {"exactitud_sintactica_pct": 99.9, "completitud": {"completitud_aplicable_pct": 99.5},
                                    "consistencia_min_frec_max_pct": 100, "unicidad_claves_duplicadas": 0,
                                    "actualidad_ultima_cotizacion": "2026-11-30", "actualidad_dias_de_retraso": 1},
                     "dependientes_del_sistema": {"trazabilidad_bronce_oro_pct": 100,
                                                  "confidencialidad_campos_personales_en_bronce": 0,
                                                  "comprensibilidad_columnas_documentadas_pct": 100}}})
    html = tablero.generar([tmp_path / "index.html"], base=base)
    assert (tmp_path / "index.html").exists()
    for texto in ("Pronóstico", "Mapa de plazas", "Por qué confiar", "5 de 6", 'lang="es"',
                  "no se publica pronóstico", "Qué significa", "En qué meses"):
        assert texto.lower() in html.lower()
    assert "99.97" not in html   # ninguna cifra escrita a mano
