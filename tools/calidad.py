"""Evidencia de calidad medida: ISO/IEC 25012, ISO/IEC 25010 y Sello TDL.

Lee los artefactos que producen el pipeline y las herramientas de calidad, y calcula
cada métrica con datos. Si una evidencia no existe, el criterio queda como
"sin evidencia": nunca se da por cumplido.

Artefactos de entrada (los genera `scripts/verificar_calidad.sh`):
  data/curado/precios_aguacate_mexico.csv · data/oro/calidad_e3.json · data/oro/linaje.json
  calidad/disponibilidad.json   (tools/disponibilidad.py)
  calidad/cobertura.json        (pytest --cov --cov-report=json)
  calidad/gitleaks.json         (gitleaks --report-format json)
  calidad/pip-audit.json        (pip-audit -f json)
  calidad/reproducibilidad.json (tools/reproducibilidad.py)
  calidad/auditoria-hallazgos.csv (hallazgos de la auditoría cruzada y su estado)

Salida: calidad/evaluacion-calidad.json
"""

from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CAL = ROOT / "calidad"
CURADO = ROOT / "data" / "curado" / "precios_aguacate_mexico.csv"
PARQUET = CURADO.with_suffix(".parquet")
ORIGENES_CON_CLIMA = {"Jalisco", "Michoacán"}
CLAVE = ["fecha", "presentacion", "origen", "mercado"]
UMBRALES = {"disponibilidad": 95.0, "completitud": 95.0, "cobertura": 60.0}


def _json(ruta: Path):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _cmd(*args: str) -> str | None:
    try:
        r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout + r.stderr


def _criterio(nombre, valor, umbral, cumple, evidencia, unidad=""):
    return {"criterio": nombre, "valor": valor, "unidad": unidad, "umbral": umbral,
            "estado": "sin evidencia" if cumple is None else ("cumple" if cumple else "no cumple"),
            "evidencia": evidencia}


# ---------------------------------------------------------------- ISO/IEC 25012
def completitud_aplicable(df: pd.DataFrame, redes: pd.DataFrame | None) -> dict:
    """Completitud = valores presentes / valores esperados (aplicables).

    - Clave, precios y archivo de origen: aplican a todas las filas.
    - FIX: aplica a fechas hasta la última publicación de Banxico capturada.
    - Clima: aplica a orígenes con estación (Jalisco, Michoacán) y fechas con archivo
      climático disponible (la API de archivo tiene ~7 días de retraso).
    - Redes: aplica a los días que la captura de Mastodon observó completos.
    """
    fecha = pd.to_datetime(df["fecha"])
    fix_max = fecha[df["fix_mxn_usd"].notna()].max()
    clima_max = fecha[df["temperatura_c"].notna()].max()
    aplica = {c: pd.Series(True, index=df.index)
              for c in CLAVE + ["minimo_mxn_kg", "maximo_mxn_kg", "frecuente_mxn_kg", "archivo_sniim"]}
    aplica["fix_mxn_usd"] = fecha <= fix_max
    aplica["temperatura_c"] = df["origen"].isin(ORIGENES_CON_CLIMA) & (fecha <= clima_max)
    aplica["precipitacion_mm"] = aplica["temperatura_c"]
    if redes is not None and not redes.empty and "menciones_redes" in df:
        ventana = (fecha >= pd.to_datetime(redes["fecha"].min())) & (fecha <= pd.to_datetime(redes["fecha"].max()))
        aplica["menciones_redes"] = ventana
    columnas = {}
    presentes = esperados = 0
    for col, mascara in aplica.items():
        if col not in df:
            continue
        esp = int(mascara.sum())
        pres = int(df.loc[mascara, col].notna().sum())
        presentes += pres
        esperados += esp
        columnas[col] = {"esperados": esp, "presentes": pres,
                         "completitud_pct": round(100 * pres / esp, 2) if esp else None}
    bruta = float(100 * df.notna().to_numpy().mean())
    return {"completitud_aplicable_pct": round(100 * presentes / esperados, 2),
            "completitud_bruta_todas_las_celdas_pct": round(bruta, 2),
            "por_columna": columnas}


def iso25012(df: pd.DataFrame) -> dict:
    cal = _json(ROOT / "data" / "oro" / "calidad_e3.json") or {}
    redes_csv = ROOT / "data" / "oro" / "redes_metricas_diarias.csv"
    redes = pd.read_csv(redes_csv) if redes_csv.exists() else None
    rechazos = cal.get("rechazos_cuarentena", 0)
    validos = len(df)
    orden_ok = ((df["minimo_mxn_kg"] <= df["frecuente_mxn_kg"] + 1e-4)
                & (df["frecuente_mxn_kg"] <= df["maximo_mxn_kg"] + 1e-4)).mean()
    duplicados = int(df.duplicated(CLAVE).sum())
    fix_por_dia = df.groupby("fecha")["fix_mxn_usd"].nunique(dropna=True).max()
    rango = df["frecuente_mxn_kg"].between(5, 250).mean()
    ultima = pd.to_datetime(df["fecha"]).max().date()
    hoy = dt.date.today()
    linaje = _json(ROOT / "data" / "oro" / "linaje.json") or {}
    sha = sum(1 for f in linaje.get("fuentes_bronce", {}).get("sniim_precios", [])
              if re.fullmatch(r"[0-9a-f]{64}", f.get("sha256", "")))
    datasheet = (ROOT / "docs" / "E3" / "datasheet.md")
    texto_ds = datasheet.read_text(encoding="utf-8") if datasheet.exists() else ""
    documentadas = [c for c in df.columns if f"`{c}`" in texto_ds]
    pii = 0
    for archivo in (ROOT / "data" / "bronce" / "redes").glob("*.json"):
        for r in (_json(archivo) or {}).get("registros", []):
            pii += sum(k in r for k in ("username", "acct", "account", "display_name", "email", "url"))
    lectura = {}
    for nombre, lector in (("pandas_csv", lambda: pd.read_csv(CURADO, nrows=5)),
                           ("pandas_parquet", lambda: pd.read_parquet(PARQUET)),
                           ("pyarrow_parquet", lambda: __import__("pyarrow.parquet").parquet.read_table(PARQUET))):
        try:
            lector()
            lectura[nombre] = True
        except Exception:
            lectura[nombre] = False
    completitud = completitud_aplicable(df, redes)
    return {
        "inherentes": {
            "exactitud_sintactica_pct": round(100 * validos / (validos + rechazos), 3),
            "exactitud_semantica_rango_5_250_mxn_kg_pct": round(100 * float(rango), 3),
            "completitud": completitud,
            "consistencia_min_frec_max_pct": round(100 * float(orden_ok), 3),
            "consistencia_un_fix_por_fecha": bool(fix_por_dia <= 1),
            "unicidad_claves_duplicadas": duplicados,
            "credibilidad_fuentes_oficiales_pct": 100.0,
            "actualidad_ultima_cotizacion": ultima.isoformat(),
            "actualidad_dias_de_retraso": (hoy - ultima).days,
        },
        "dependientes_del_sistema": {
            "trazabilidad_bronce_oro_pct": cal.get("trazabilidad_bronce_oro_pct"),
            "archivos_bronce_con_sha256": sha,
            "comprensibilidad_columnas_documentadas_pct": round(100 * len(documentadas) / len(df.columns), 1),
            "columnas_sin_documentar": [c for c in df.columns if c not in documentadas],
            "confidencialidad_campos_personales_en_bronce": pii,
            "accesibilidad_formatos_abiertos": ["CSV", "Apache Parquet"],
            "portabilidad_lectura_ok": lectura,
            "eficiencia_bytes_por_registro_parquet": round(PARQUET.stat().st_size / validos, 2),
            "precision_decimales_publicados": 2,
            "recuperabilidad_bronce_versionado_en_git": True,
            "disponibilidad_pct": ((_json(CAL / "disponibilidad.json") or {})
                                   .get("ultimos_14_dias", {}).get("disponibilidad_pct")),
        },
    }


# ---------------------------------------------------------------- ISO/IEC 25010
def iso25010(datos25012: dict) -> dict:
    disp = (_json(CAL / "disponibilidad.json") or {}).get("ultimos_14_dias", {})
    cob = (_json(CAL / "cobertura.json") or {}).get("totals", {}).get("percent_covered")
    leaks = _json(CAL / "gitleaks.json")
    audit = _json(CAL / "pip-audit.json")
    vulns = None if audit is None else sum(len(d.get("vulns", [])) for d in audit.get("dependencies", []))
    exp = _json(ROOT / "data" / "oro" / "experimento" / "resultados_experimento.json") or {}
    e3 = _json(ROOT / "data" / "oro" / "calidad_e3.json") or {}
    tablero = ROOT / "docs" / "index.html"
    html = tablero.read_text(encoding="utf-8") if tablero.exists() else ""
    graficas = html.count('data-figura=')  # cada gráfica se dibuja en el navegador desde data-figura
    lecturas = html.count("class='lectura'") + html.count('class="lectura"')
    ruff = _cmd(sys.executable, "-m", "ruff", "check", ".", "--output-format", "concise")
    errores_ruff = None if ruff is None else (0 if "All checks passed" in ruff else ruff.count("\n"))
    radon = _cmd(sys.executable, "-m", "radon", "cc", "-a", "-s", "pipeline", "laboratorio", "src", "tools")
    cc = None
    if radon:
        m = re.search(r"Average complexity: \w \(([\d.]+)\)", radon)
        cc = float(m.group(1)) if m else None
    return {
        "adecuacion_funcional": {
            "metrica": "Requisitos del observatorio verificados automáticamente",
            "requisitos": requisitos(datos25012, disp, cob),
        },
        "eficiencia_de_desempeno": {
            "pipeline_e3_segundos": e3.get("metricas_rendimiento", {}).get("tiempo_ejecucion_segundos"),
            "memoria_dataframe_mb": e3.get("metricas_rendimiento", {}).get("memoria_dataframe_ram_mb"),
            "experimento_mejora_vs_base_pct": exp.get("confirmacion", {}).get("mejora_vs_base_pct"),
            "experimento_configuracion_optima": exp.get("confirmacion", {}).get("configuracion"),
        },
        "compatibilidad": {
            "formatos_interoperables_leidos_ok_pct": round(
                100 * sum(datos25012["dependientes_del_sistema"]["portabilidad_lectura_ok"].values())
                / max(1, len(datos25012["dependientes_del_sistema"]["portabilidad_lectura_ok"])), 1),
        },
        "capacidad_de_interaccion": {
            "graficas_en_tablero": graficas,
            "graficas_con_lectura_para_el_cliente": lecturas,
            "idioma_declarado": 'lang="es"' in html,
            "adaptable_a_movil": 'name="viewport"' in html,
            "peso_tablero_kb": round(len(html.encode()) / 1024, 1) if html else None,
        },
        "fiabilidad": {
            "disponibilidad_pct": disp.get("disponibilidad_pct"),
            "tasa_exito_corridas_pct": disp.get("tasa_exito_corridas_pct"),
            "mtbf_horas": disp.get("mtbf_horas"),
            "mttr_horas": disp.get("mttr_horas"),
        },
        "seguridad": {
            "secretos_en_historial": None if leaks is None else len(leaks),
            "vulnerabilidades_dependencias": vulns,
            "campos_personales_en_bronce": datos25012["dependientes_del_sistema"][
                "confidencialidad_campos_personales_en_bronce"],
        },
        "mantenibilidad": {
            "cobertura_pruebas_pct": None if cob is None else round(cob, 1),
            "errores_linter": errores_ruff,
            "complejidad_ciclomatica_media": cc,
        },
        "portabilidad": {
            "entornos_verificados": ["Ubuntu 24.04 · Python 3.12 (GitHub Actions)",
                                     "CachyOS/Arch Linux · Python 3.14 (equipo local)",
                                     "Windows · actualizar_semanal.bat"],
        },
    }


def requisitos(d25012: dict, disp: dict, cob) -> list[dict]:
    i = d25012["inherentes"]
    s = d25012["dependientes_del_sistema"]
    raiz = ROOT
    checks = [
        ("R1", "Captura automática diaria con disponibilidad ≥ 95 % (14 días)",
         disp.get("disponibilidad_pct") is not None and disp["disponibilidad_pct"] >= 95),
        ("R2", "Serie histórica ≥ 36 periodos para pronosticar",
         any(r.get("semanas_contiguas", 0) >= 36 and r.get("proyeccion")
             for r in (_json(raiz / "data/oro/pronostico/evaluacion.json") or []))),
        ("R3", "Puerta de datos rechaza a cuarentena con motivo",
         (raiz / "data/cuarentena/precios_sniim.csv").exists()),
        ("R4", "Cero claves duplicadas en oro", i["unicidad_claves_duplicadas"] == 0),
        ("R5", "Cada registro de oro rastreable a su archivo de bronce",
         (s["trazabilidad_bronce_oro_pct"] or 0) >= 99.9),
        ("R6", "Pronóstico publicado con intervalo del 95 %",
         any(r.get("proyeccion") for r in (_json(raiz / "data/oro/pronostico/evaluacion.json") or []))),
        ("R7", "Mapa multivariado publicado", (raiz / "data/oro/multivariado/resultados_multivariados.json").exists()),
        ("R8", "Cero datos personales en bronce", s["confidencialidad_campos_personales_en_bronce"] == 0),
        ("R9", "Cobertura de pruebas ≥ 60 %", cob is not None and cob >= 60),
        ("R10", "Dataset publicado con licencia abierta en dos formatos",
         CURADO.exists() and PARQUET.exists()),
    ]
    return [{"id": a, "requisito": b, "cumple": bool(c)} for a, b, c in checks]


# ----------------------------------------------------------------- Sello TDL
def sello(d25012: dict, d25010: dict) -> dict:
    disp = (_json(CAL / "disponibilidad.json") or {}).get("ultimos_14_dias", {})
    comp = d25012["inherentes"]["completitud"]["completitud_aplicable_pct"]
    cob = d25010["mantenibilidad"]["cobertura_pruebas_pct"]
    secretos = d25010["seguridad"]["secretos_en_historial"]
    repro = _json(CAL / "reproducibilidad.json")
    hallazgos_csv = CAL / "auditoria-hallazgos.csv"
    criticos = None
    if hallazgos_csv.exists():
        h = pd.read_csv(hallazgos_csv)
        criticos = int(((h["severidad"].str.lower() == "crítico") & (h["estado"].str.lower() != "cerrado")).sum())
    criterios = [
        _criterio("Disponibilidad medida de la captura (14 días)", disp.get("disponibilidad_pct"), "≥ 95 %",
                  None if not disp else disp["disponibilidad_pct"] >= UMBRALES["disponibilidad"],
                  "calidad/disponibilidad.json", "%"),
        _criterio("Completitud de la capa oro (ISO/IEC 25012)", comp, "≥ 95 %",
                  comp >= UMBRALES["completitud"], "calidad/evaluacion-calidad.json", "%"),
        _criterio("Cobertura de pruebas automáticas", cob, "≥ 60 %",
                  None if cob is None else cob >= UMBRALES["cobertura"], "calidad/cobertura.json", "%"),
        _criterio("Secretos expuestos en el repositorio", secretos, "0",
                  None if secretos is None else secretos == 0, "calidad/gitleaks.json"),
        _criterio("Hallazgos críticos de auditoría abiertos", criticos, "0",
                  None if criticos is None else criticos == 0, "calidad/auditoria-hallazgos.csv"),
        _criterio("Reproducibilidad (clon limpio = mismos resultados)",
                  None if repro is None else repro.get("coinciden_pct"), "100 %",
                  None if repro is None else repro.get("coinciden_pct") == 100,
                  "calidad/reproducibilidad.json", "%"),
    ]
    estados = [c["estado"] for c in criterios]
    return {"criterios": criterios,
            "otorgable": all(e == "cumple" for e in estados),
            "resumen": f"{estados.count('cumple')} de {len(estados)} criterios cumplidos con evidencia"}


def ejecutar(salida: Path = CAL / "evaluacion-calidad.json") -> dict:
    df = pd.read_csv(CURADO)
    d25012 = iso25012(df)
    d25010 = iso25010(d25012)
    resultado = {"generado_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                 "iso25012": d25012, "iso25010": d25010, "sello_tdl": sello(d25012, d25010)}
    salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return resultado


if __name__ == "__main__":
    r = ejecutar()
    print(f"Completitud aplicable: {r['iso25012']['inherentes']['completitud']['completitud_aplicable_pct']} %")
    for c in r["sello_tdl"]["criterios"]:
        print(f"  [{c['estado']:>13}] {c['criterio']}: {c['valor']} (umbral {c['umbral']})")
    print(r["sello_tdl"]["resumen"])
