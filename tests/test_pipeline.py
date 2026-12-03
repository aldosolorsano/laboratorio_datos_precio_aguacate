"""Puerta de calidad 1 y capas plata/oro/curado (Ingeniería de Datos)."""

import json
from pathlib import Path

import pandas as pd

from pipeline import e1, e3
from src.transformadores import integrar_redes


def test_e1_genera_capas_y_cuarentena_con_motivo(salida):
    plata = pd.read_csv(salida / "plata" / "precios_sniim.csv")
    cuarentena = pd.read_csv(salida / "cuarentena" / "precios_sniim.csv")
    assert len(plata) > 15000
    assert cuarentena["motivo"].notna().all() and (cuarentena["motivo"].str.len() > 0).all()
    assert not plata.duplicated(e1.CLAVE).any()
    calidad = json.loads((salida / "oro" / "calidad.json").read_text(encoding="utf-8"))
    assert calidad["cotizaciones_validas"] == len(plata)
    assert calidad["rechazos"] == len(cuarentena)


def test_e3_aplica_la_misma_puerta_que_e1(salida):
    plata_e1 = pd.read_csv(salida / "plata" / "precios_sniim.csv")
    curado = pd.read_csv(salida / "curado" / "precios_aguacate_mexico.csv")
    calidad = json.loads((salida / "oro" / "calidad_e3.json").read_text(encoding="utf-8"))
    assert len(curado) == len(plata_e1)
    assert calidad["rechazos_cuarentena"] == len(pd.read_csv(salida / "cuarentena" / "precios_sniim.csv"))
    assert calidad["trazabilidad_bronce_oro_pct"] == 100.0
    orden = (curado["minimo_mxn_kg"] <= curado["frecuente_mxn_kg"] + 1e-4) & \
            (curado["frecuente_mxn_kg"] <= curado["maximo_mxn_kg"] + 1e-4)
    assert orden.all()


def test_dataset_curado_dual_y_tipos_optimizados(salida):
    csv = pd.read_csv(salida / "curado" / "precios_aguacate_mexico.csv")
    parquet = pd.read_parquet(salida / "curado" / "precios_aguacate_mexico.parquet")
    assert len(csv) == len(parquet)
    assert str(parquet["frecuente_mxn_kg"].dtype) == "float32"
    assert str(parquet["mercado"].dtype) == "category"
    tam_csv = (salida / "curado" / "precios_aguacate_mexico.csv").stat().st_size
    tam_parquet = (salida / "curado" / "precios_aguacate_mexico.parquet").stat().st_size
    assert tam_parquet < 0.3 * tam_csv
    assert "archivo_reddit" not in csv.columns   # fuente descartada en E2: sin columnas vacías


def test_linaje_con_sha256(salida):
    linaje = json.loads((salida / "oro" / "linaje.json").read_text(encoding="utf-8"))
    archivos = linaje["fuentes_bronce"]["sniim_precios"]
    assert archivos and all(len(a["sha256"]) == 64 for a in archivos)


def _bronce_falso(tmp_path, filas):
    archivo = tmp_path / "sniim" / "2026-01-01" / "x.html"
    archivo.parent.mkdir(parents=True)
    archivo.write_text("", encoding="utf-8")
    return {fila: archivo for fila in filas}, archivo


def test_puerta_rechaza_cada_tipo_de_defecto(tmp_path, monkeypatch):
    buena = ("01/10/2026", "Kilogramo", "Jalisco", "M1", "20.00", "40.00", "30.00", "")
    filas = [
        buena,
        ("01/10/2026", "Kilogramo", "Jalisco", "M2", "50.00", "40.00", "45.00", ""),   # mín > frec
        ("01/10/2026", "Bulto", "Jalisco", "M3", "20.00", "40.00", "30.00", ""),       # sin peso
        ("01/10/2026", "Kilogramo", "Jalisco", "M4", "N.D.", "40.00", "30.00", ""),    # formato
        ("31/02/2026", "Kilogramo", "Jalisco", "M5", "20.00", "40.00", "30.00", ""),   # fecha inválida
        ("02/10/2026", "Kilogramo", "Jalisco", "M6", "20.00", "40.00", "30.00", ""),   # clave repetida…
        ("02/10/2026", "Kilogramo", "Jalisco", "M6", "21.00", "41.00", "31.00", ""),   # …con otros precios
        ("03/10/2026", "Caja de 10 kg.", "Michoacán", "M7", "300.00", "500.00", "400.00", ""),
    ]
    cotizaciones, _ = _bronce_falso(tmp_path, filas)
    monkeypatch.setattr(e3, "leer_capturas", lambda *a, **k: ({}, cotizaciones, len(filas)))
    plata, cuarentena, repetidas = e3.limpiar_optimizado(tmp_path)
    assert set(plata["mercado"]) == {"M1", "M7"}
    assert abs(float(plata.loc[plata["mercado"] == "M7", "frecuente_mxn_kg"].iloc[0]) - 40.0) < 1e-6
    motivos = dict(zip(cuarentena["mercado"], cuarentena["motivo"]))
    assert "mínimo ≤ frecuente ≤ máximo" in motivos["M2"]
    assert "presentación" in motivos["M3"]
    assert "formato" in motivos["M4"]
    assert "fecha" in motivos["M5"]
    assert "misma clave" in motivos["M6"]
    assert len(cuarentena) == 6 and repetidas == 0


def test_redes_rellena_ceros_solo_en_la_ventana_observada(tmp_path):
    registros = [{"id": str(i), "tag_busqueda": "aguacate", "fecha": f"2026-11-{d:02d}",
                  "respuestas": 1, "compartidos": 0, "favoritos": 2, "interacciones_totales": 3}
                 for i, d in enumerate([20, 20, 23])]
    carpeta = tmp_path / "data" / "bronce" / "redes"
    carpeta.mkdir(parents=True)
    (carpeta / "redes_aguacate_2026-11-25.json").write_text(json.dumps({
        "_meta": {"capturado_utc": "2026-11-25T12:00:00+00:00", "fuente": "mastodon"},
        "registros": registros}), encoding="utf-8")
    plata, oro = integrar_redes.ejecutar(carpeta, tmp_path / "salida")
    por_dia = plata.set_index("fecha")["menciones_redes"]
    assert por_dia["2026-11-20"] == 2 and por_dia["2026-11-21"] == 0 and por_dia["2026-11-23"] == 1
    assert plata["fecha"].min() == "2026-11-20" and plata["fecha"].max() == "2026-11-25"
    assert Path(tmp_path / "salida" / "oro" / "redes_metricas_diarias.csv").exists()


def test_perfil_marca_atipicos_sin_borrarlos(salida):
    perfil = pd.read_csv(salida / "oro" / "perfil_precios.csv")
    plata = pd.read_csv(salida / "plata" / "precios_sniim.csv")
    assert len(perfil) == len(plata)
    assert perfil["atipico_iqr"].sum() > 0
