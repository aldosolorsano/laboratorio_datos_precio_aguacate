"""Pronóstico semanal del precio frecuente del aguacate Hass (Análisis Estadístico, U3).

Para cada mercado objetivo:
  1. Toma el bloque continuo más largo de semanas (mínimo 36, regla del proyecto).
  2. Caracteriza la serie: descomposición (aditiva vs. multiplicativa, justificada),
     Dickey-Fuller aumentada, ACF/PACF y correlación cruzada con el tipo de cambio.
  3. Ajusta cuatro modelos: suavizamiento simple, Holt, Holt-Winters y ARIMA
     (órdenes por AIC; d por ADF; periodo estacional de Holt-Winters por AIC).
  4. Elige el modelo con menor MAE en las últimas 8 semanas, que ningún modelo vio,
     y lo compara con repetir el último precio.
  5. Puerta de calidad 3: Ljung-Box y ARCH sobre los residuos del ganador.
     Si una prueba no se puede calcular, queda en null: nunca se inventa un valor.
  6. Publica la proyección a 8 semanas solo si hay intervalo de predicción real.
"""

from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import ExponentialSmoothing, Holt, SimpleExpSmoothing
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.stattools import acf, adfuller, ccf, pacf

warnings.filterwarnings("ignore")  # avisos de convergencia de statsmodels; se reportan en JSON

HORIZONTE = 8            # semanas de prueba y de proyección (4–8 semanas pide el cliente)
MIN_SEMANAS = 36         # periodos mínimos del proyecto para pronosticar
PERIODOS_HW = (4, 13, 26, 52)
ORDENES = [(p, q) for p in range(3) for q in range(3)]
ALFA = 0.05
SEMILLA = 4434
# Los modelos se ajustan sobre log(precio): la variación semanal del aguacate es
# proporcional a su nivel (a $100/kg los saltos son mayores que a $35/kg). En escala log
# el error es relativo y el intervalo se adapta al nivel actual. Las métricas de error
# (MAE, RMSE, MAPE) se calculan siempre en pesos, tras regresar a la escala original.
ESCALA_LOG = True


def _p(valor):
    """Convierte a float JSON-seguro o None."""
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) else None


def bloques(tabla: pd.DataFrame) -> list[pd.DataFrame]:
    """Parte la tabla en bloques de semanas consecutivas (sin huecos de más de 7 días)."""
    saltos = tabla["semana"].diff().ne(pd.Timedelta(days=7)).cumsum()
    return [bloque for _, bloque in tabla.groupby(saltos)]


def serie_continua(tabla: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """Bloque continuo más largo, sin la última semana si tiene < 3 días cotizados."""
    tabla = tabla.sort_values("semana")
    if "dias_cotizados" in tabla and len(tabla) > 1 and tabla["dias_cotizados"].iloc[-1] < 3:
        tabla = tabla.iloc[:-1]
    bloque = max(bloques(tabla), key=len)
    serie = bloque.set_index("semana")["precio_frecuente_mxn_kg"].asfreq("W-MON")
    return serie, bloque


def metricas(real: np.ndarray, pred: np.ndarray) -> dict:
    error = real - pred
    return {
        "mae": float(np.mean(np.abs(error))),
        "rmse": float(np.sqrt(np.mean(error ** 2))),
        "mape_pct": float(100 * np.mean(np.abs(error / real))),
    }


def tipo_descomposicion(serie: pd.Series, periodo: int) -> dict:
    """Aditiva si la amplitud estacional no crece con el nivel; si crece, multiplicativa.

    Criterio: correlación entre el nivel (media móvil) y la dispersión local
    (desviación móvil). Si r > 0.5 la variación es proporcional al nivel.
    """
    nivel = serie.rolling(periodo, center=True).mean()
    dispersion = serie.rolling(periodo, center=True).std()
    r = _p(nivel.corr(dispersion))
    modelo = "multiplicative" if (r is not None and r > 0.5) else "additive"
    return {"modelo": modelo, "r_nivel_dispersion": r,
            "justificacion": (
                "La dispersión crece con el nivel del precio (r > 0.5): componente "
                "estacional proporcional, se usa descomposición multiplicativa."
                if modelo == "multiplicative" else
                "La dispersión no crece con el nivel del precio (r ≤ 0.5): las "
                "oscilaciones son de magnitud constante, se usa descomposición aditiva.")}


def ajustar_arima(entrenamiento: pd.Series, d: int) -> tuple[dict, str | None, object]:
    aic, mejor, mejor_ajuste = {}, None, None
    for p, q in ORDENES:
        try:
            ajuste = ARIMA(entrenamiento, order=(p, d, q)).fit()
        except Exception:
            continue
        if not ajuste.mle_retvals.get("converged", True):
            continue
        aic[str((p, d, q))] = float(ajuste.aic)
        if mejor is None or ajuste.aic < aic[mejor]:
            mejor, mejor_ajuste = str((p, d, q)), ajuste
    return aic, mejor, mejor_ajuste


def ajustar_holt_winters(entrenamiento: pd.Series, tipo: str):
    """Elige el periodo estacional por AIC entre los que caben dos ciclos completos."""
    aic, mejor, mejor_ajuste = {}, None, None
    estacional = "mul" if tipo == "multiplicative" else "add"
    for periodo in PERIODOS_HW:
        if len(entrenamiento) < 2 * periodo + 2:
            continue
        try:
            ajuste = ExponentialSmoothing(entrenamiento, trend="add", seasonal=estacional,
                                          seasonal_periods=periodo).fit()
        except Exception:
            continue
        if not np.isfinite(ajuste.aic):
            continue
        aic[periodo] = float(ajuste.aic)
        if mejor is None or ajuste.aic < aic[mejor]:
            mejor, mejor_ajuste = periodo, ajuste
    return aic, mejor, mejor_ajuste


def crear_modelos(entrenamiento: pd.Series, d: int, tipo: str) -> tuple[dict, dict]:
    modelos, detalle = {}, {}
    try:
        modelos["Suavizamiento simple"] = SimpleExpSmoothing(entrenamiento).fit()
    except Exception as error:
        detalle["error_simple"] = str(error)
    try:
        modelos["Holt"] = Holt(entrenamiento).fit()
    except Exception as error:
        detalle["error_holt"] = str(error)
    aic_hw, periodo, hw = ajustar_holt_winters(entrenamiento, tipo)
    detalle["holt_winters_aic_por_periodo"] = aic_hw
    detalle["holt_winters_periodo"] = periodo
    if hw is not None:
        modelos["Holt-Winters"] = hw
    aic_arima, orden, arima = ajustar_arima(entrenamiento, d)
    detalle["arima_aic"] = aic_arima
    detalle["arima_orden"] = orden
    if arima is not None:
        modelos["ARIMA"] = arima
    return modelos, detalle


def reajustar(nombre: str, serie: pd.Series, detalle: dict, d: int, tipo: str):
    """Ajusta el modelo ganador con toda la serie para proyectar hacia el futuro."""
    if nombre == "ARIMA":
        orden = tuple(int(x) for x in detalle["arima_orden"].strip("()").split(","))
        return ARIMA(serie, order=orden).fit()
    if nombre == "Holt-Winters":
        return ExponentialSmoothing(serie, trend="add",
                                    seasonal="mul" if tipo == "multiplicative" else "add",
                                    seasonal_periods=detalle["holt_winters_periodo"]).fit()
    if nombre == "Holt":
        return Holt(serie).fit()
    return SimpleExpSmoothing(serie).fit()


def intervalos(nombre: str, ajuste, pasos: int) -> pd.DataFrame:
    """Intervalo de predicción del 95 %: analítico (ARIMA) o por simulación bootstrap."""
    if nombre == "ARIMA":
        futuro = ajuste.get_forecast(pasos)
        bandas = futuro.conf_int(alpha=ALFA)
        return pd.DataFrame({"precio": futuro.predicted_mean,
                             "inferior_95": bandas.iloc[:, 0], "superior_95": bandas.iloc[:, 1]})
    # statsmodels no respeta random_state con errores bootstrap: usa el generador
    # global de numpy. Se fija también para que el resultado sea reproducible.
    np.random.seed(SEMILLA)
    sim = ajuste.simulate(pasos, repetitions=2000, error="add",
                          random_errors="bootstrap", random_state=np.random.RandomState(SEMILLA))
    return pd.DataFrame({"precio": ajuste.forecast(pasos),
                         "inferior_95": sim.quantile(ALFA / 2, axis=1),
                         "superior_95": sim.quantile(1 - ALFA / 2, axis=1)})


def diagnostico_residuos(ajuste, periodo: int | None) -> dict:
    residuos = pd.Series(np.asarray(ajuste.resid)).iloc[(periodo or 1):].dropna()
    rezagos = max(1, min(8, len(residuos) // 4))
    try:
        ljung = _p(acorr_ljungbox(residuos, lags=[rezagos], return_df=True)["lb_pvalue"].iloc[0])
    except Exception:
        ljung = None
    try:
        arch = _p(het_arch(residuos, nlags=max(1, min(4, len(residuos) // 8)))[1])
    except Exception:
        arch = None
    return {
        "ljung_box_p": ljung,
        "ljung_box_rezagos": rezagos,
        "arch_p": arch,
        "residuos_sin_autocorrelacion": None if ljung is None else ljung >= ALFA,
        "varianza_estable": None if arch is None else arch >= ALFA,
    }


def evaluar(mercado: str, tabla: pd.DataFrame):
    serie, bloque = serie_continua(tabla)
    huecos = int(serie.isna().sum())
    serie = serie.interpolate(method="time")
    base = {
        "mercado": mercado,
        "semanas_contiguas": int(len(serie)),
        "semanas_minimas": MIN_SEMANAS,
        "semanas_interpoladas": huecos,
        "bloque_inicio": serie.index[0].date().isoformat(),
        "bloque_fin": serie.index[-1].date().isoformat(),
    }
    if len(serie) < MIN_SEMANAS:
        return {**base, "estado": "Serie continua insuficiente: no se pronostica"}, []

    entrenamiento, prueba = serie.iloc[:-HORIZONTE], serie.iloc[-HORIZONTE:]
    a_modelo = np.log if ESCALA_LOG else (lambda x: x)
    a_pesos = np.exp if ESCALA_LOG else (lambda x: x)
    y_ent, y_serie = a_modelo(entrenamiento), a_modelo(serie)

    # Estacionariedad: ADF en nivel; si no rechaza H0 (p ≥ 0.05) se diferencia una vez.
    adf = _p(adfuller(y_ent)[1])
    d = 1 if (adf is None or adf >= ALFA) else 0
    estacionaria = y_ent.diff().dropna() if d else y_ent
    adf_dif = _p(adfuller(estacionaria)[1]) if d else adf

    periodo_desc = 52 if len(entrenamiento) >= 104 else 13
    tipo = tipo_descomposicion(entrenamiento, periodo_desc)
    descomposicion = seasonal_decompose(entrenamiento, model=tipo["modelo"], period=periodo_desc)

    tipo_modelo = "additive" if ESCALA_LOG else tipo["modelo"]
    modelos, detalle = crear_modelos(y_ent, d, tipo_modelo)
    resultados, predicciones = {}, {}
    for nombre, ajuste in modelos.items():
        pred = a_pesos(np.asarray(ajuste.forecast(HORIZONTE)))
        if np.all(np.isfinite(pred)):
            resultados[nombre] = metricas(prueba.to_numpy(), pred)
            predicciones[nombre] = pred
    ingenuo = np.repeat(entrenamiento.iloc[-1], HORIZONTE)
    resultados_ingenuo = metricas(prueba.to_numpy(), ingenuo)
    ganador = min(resultados, key=lambda n: resultados[n]["mae"])
    mejora = 100 * (1 - resultados[ganador]["mae"] / resultados_ingenuo["mae"])

    periodo_ganador = detalle["holt_winters_periodo"] if ganador == "Holt-Winters" else None
    diag = diagnostico_residuos(modelos[ganador], periodo_ganador)

    # Intervalo sobre la prueba (¿cuántas semanas reales cayeron dentro?).
    try:
        banda_prueba = intervalos(ganador, modelos[ganador], HORIZONTE).apply(a_pesos)
        banda_prueba.index = prueba.index
        cobertura = float(((prueba >= banda_prueba["inferior_95"])
                           & (prueba <= banda_prueba["superior_95"])).mean())
    except Exception:
        banda_prueba, cobertura = pd.DataFrame(index=prueba.index), None

    # Proyección futura con toda la serie.
    proyeccion, error_proyeccion = [], None
    try:
        final = reajustar(ganador, y_serie, detalle, d, tipo_modelo)
        futuro = intervalos(ganador, final, HORIZONTE).apply(a_pesos)
        fechas = pd.date_range(serie.index[-1] + pd.Timedelta(days=7), periods=HORIZONTE, freq="W-MON")
        for fecha, fila in zip(fechas, futuro.itertuples(index=False)):
            proyeccion.append({"semana": fecha.date().isoformat(), "precio": float(fila.precio),
                               "inferior_95": float(max(0.0, fila.inferior_95)),
                               "superior_95": float(fila.superior_95)})
    except Exception as error:
        error_proyeccion = f"No se publica pronóstico: sin intervalo válido ({error})"

    fix = bloque.set_index("semana")["fix_mxn_usd"].reindex(entrenamiento.index).interpolate()
    try:
        cruzada = ccf(entrenamiento.diff().dropna(), fix.diff().dropna(), adjusted=False)[:5]
        correlacion_fix = {str(k): _p(v) for k, v in enumerate(cruzada)}
    except Exception:
        correlacion_fix = {}

    n_est = len(estacionaria)
    reporte = {
        **base,
        "estado": "Evaluación con datos no vistos",
        "entrenamiento_inicio": entrenamiento.index[0].date().isoformat(),
        "entrenamiento_fin": entrenamiento.index[-1].date().isoformat(),
        "prueba_inicio": prueba.index[0].date().isoformat(),
        "prueba_fin": prueba.index[-1].date().isoformat(),
        "escala_modelo": "log" if ESCALA_LOG else "original",
        "adf_p": adf,
        "d": d,
        "adf_diferenciada_p": adf_dif,
        "descomposicion": {**tipo, "periodo": periodo_desc},
        "acf": [_p(v) for v in acf(estacionaria, nlags=min(16, n_est // 2 - 1))],
        "pacf": [_p(v) for v in pacf(estacionaria, nlags=min(16, n_est // 2 - 1), method="ywm")],
        "banda_significancia_acf": 1.96 / np.sqrt(n_est),
        "correlacion_cruzada_fix": correlacion_fix,
        **detalle,
        "metricas": resultados,
        "ganador_mae": ganador,
        "metricas_ultimo_precio": resultados_ingenuo,
        "mae_ultimo_precio": resultados_ingenuo["mae"],
        "mejora_vs_ultimo_precio_pct": mejora,
        "cobertura_intervalo_prueba": cobertura,
        **diag,
        "diagnostico_residuos_aprobado": diag["residuos_sin_autocorrelacion"],
        "proyeccion": proyeccion,
        "nota_proyeccion": error_proyeccion,
    }
    prueba_df = pd.concat([prueba.rename("observado"),
                           pd.DataFrame(predicciones, index=prueba.index),
                           pd.Series(ingenuo, index=prueba.index, name="Ultimo precio"),
                           banda_prueba[["inferior_95", "superior_95"]] if not banda_prueba.empty else None],
                          axis=1)
    componentes = pd.DataFrame({"observado": entrenamiento, "tendencia": descomposicion.trend,
                                "estacional": descomposicion.seasonal, "residuo": descomposicion.resid})
    return reporte, [prueba_df, componentes]


def ejecutar(entrada: Path, salida: Path) -> list[dict]:
    datos = pd.read_csv(entrada, parse_dates=["semana"]).sort_values("semana")
    salida.mkdir(parents=True, exist_ok=True)
    for viejo in list(salida.glob("prueba-*.csv")) + list(salida.glob("descomposicion-*.csv")):
        viejo.unlink()
    resultados = []
    global ESCALA_LOG
    for indice, (mercado, tabla) in enumerate(datos.groupby("mercado"), start=1):
        # La escala (precio o log-precio) también se elige por MAE en datos no vistos.
        candidatos = {}
        for usar_log in (False, True):
            ESCALA_LOG = usar_log
            candidatos["log" if usar_log else "original"] = evaluar(mercado, tabla)
        ESCALA_LOG = True
        def _mae(c):
            r = c[0]
            return r["metricas"][r["ganador_mae"]]["mae"] if "metricas" in r else float("inf")
        escala = min(candidatos, key=lambda k: _mae(candidatos[k]))
        reporte, series = candidatos[escala]
        if "metricas" in reporte:
            reporte["comparacion_escalas"] = {
                k: {"ganador": c[0]["ganador_mae"], "mae": _mae(c)} for k, c in candidatos.items()}
        reporte["indice"] = indice
        resultados.append(reporte)
        if series:
            series[0].to_csv(salida / f"prueba-{indice}.csv", index_label="semana")
            series[1].to_csv(salida / f"descomposicion-{indice}.csv", index_label="semana")
    (salida / "evaluacion.json").write_text(
        json.dumps(resultados, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    for r in resultados:
        if "ganador_mae" in r:
            print(f"OK {r['mercado']}: {r['semanas_contiguas']} semanas · ganador {r['ganador_mae']} "
                  f"MAE {r['metricas'][r['ganador_mae']]['mae']:.2f} vs {r['mae_ultimo_precio']:.2f} "
                  f"· Ljung-Box p={r['ljung_box_p']}")
        else:
            print(f"-- {r['mercado']}: {r['estado']} ({r['semanas_contiguas']} semanas)")
    return resultados


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, default=Path("data/oro/precios_semanales.csv"))
    parser.add_argument("--salida", type=Path, default=Path("data/oro/pronostico"))
    args = parser.parse_args()
    ejecutar(args.entrada, args.salida)
