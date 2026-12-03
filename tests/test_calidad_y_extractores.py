"""Sistema de calidad (disponibilidad, ISO 25012, Sello TDL, reproducibilidad) y
extractores con la red simulada: las pruebas nunca consultan sitios externos."""

import datetime as dt
import json
from types import SimpleNamespace

import pandas as pd
import pytest

from src.extractores import banxico, inegi, openmeteo, redes_sociales, sniim
from tests.conftest import escribir_json
from tools import calidad, disponibilidad, reproducibilidad


# --------------------------------------------------------------- disponibilidad
def _corrida(inicio, conclusion, evento="schedule", workflow="captura-bronce"):
    fin = (dt.datetime.fromisoformat(inicio) + dt.timedelta(minutes=3)).isoformat()
    return {"id": 1, "workflow": workflow, "evento": evento, "inicio_utc": inicio + "+00:00",
            "fin_utc": fin + "+00:00", "conclusion": conclusion, "url": "u"}


def test_disponibilidad_mide_frescura_mtbf_y_mttr():
    corridas = [_corrida(f"2026-11-{d:02d}T12:00:00", "success") for d in range(1, 11)]
    corridas[5]["conclusion"] = "failure"        # 6 nov falla
    corridas[6]["conclusion"] = "failure"        # 7 nov falla → 2 días sin captura nueva
    hasta = dt.datetime(2026, 11, 10, 23, tzinfo=dt.timezone.utc)
    r = disponibilidad.calcular(corridas, hasta, dias=7)
    assert r["corridas_programadas"] == 7 and r["corridas_exitosas"] == 5
    assert r["episodios_de_falla"] == 1
    assert 0 < r["disponibilidad_pct"] < 100
    assert r["disponibilidad_mtbf_mttr_pct"] == r["disponibilidad_pct"]
    assert len(r["fallas"]) == 2


def test_disponibilidad_ignora_otros_workflows_y_ejecuciones_manuales():
    corridas = [_corrida(f"2026-11-{d:02d}T12:00:00", "success") for d in range(1, 9)]
    corridas += [_corrida("2026-11-05T13:00:00", "failure", workflow="otro"),
                 _corrida("2026-11-05T14:00:00", "failure", evento="workflow_dispatch")]
    r = disponibilidad.calcular(corridas, dt.datetime(2026, 11, 8, 23, tzinfo=dt.timezone.utc), dias=5)
    assert r["disponibilidad_pct"] == 100.0 and r["tasa_exito_corridas_pct"] == 100.0


def test_disponibilidad_main_con_bitacora(tmp_path):
    bitacora = escribir_json(tmp_path / "b.json",
                             [_corrida(f"2026-11-{d:02d}T12:00:00", "success") for d in range(1, 20)])
    r = disponibilidad.main(["--bitacora", str(bitacora), "--hasta", "2026-11-15",
                             "--salida", str(tmp_path / "d.json")])
    assert r["ultimos_14_dias"]["cumple_objetivo"]
    assert (tmp_path / "d.json").exists()


# ------------------------------------------------------------ ISO 25012 / sello
def test_completitud_solo_cuenta_valores_aplicables():
    df = pd.DataFrame({
        "fecha": ["2026-11-01", "2026-11-02", "2026-11-03"],
        "presentacion": "Kilogramo", "origen": ["Jalisco", "Puebla", "Michoacán"], "mercado": "M",
        "minimo_mxn_kg": 1.0, "maximo_mxn_kg": 3.0, "frecuente_mxn_kg": 2.0, "archivo_sniim": "a",
        "fix_mxn_usd": [18.0, 18.1, None],          # 3 nov: aún no publicado → no aplica
        "temperatura_c": [20.0, None, 21.0],        # Puebla no tiene estación → no aplica
        "precipitacion_mm": [0.0, None, 1.0],
    })
    r = calidad.completitud_aplicable(df, None)
    assert r["completitud_aplicable_pct"] == 100.0
    assert r["completitud_bruta_todas_las_celdas_pct"] < 100
    assert r["por_columna"]["temperatura_c"]["esperados"] == 2


def test_sello_sin_evidencia_nunca_se_da_por_cumplido(tmp_path, monkeypatch):
    monkeypatch.setattr(calidad, "CAL", tmp_path)
    d25012 = {"inherentes": {"completitud": {"completitud_aplicable_pct": 99.0}}}
    d25010 = {"mantenibilidad": {"cobertura_pruebas_pct": None}, "seguridad": {"secretos_en_historial": None}}
    s = calidad.sello(d25012, d25010)
    estados = {c["criterio"]: c["estado"] for c in s["criterios"]}
    assert estados["Completitud de la capa oro (ISO/IEC 25012)"] == "cumple"
    assert list(estados.values()).count("sin evidencia") == 5
    assert s["otorgable"] is False


def test_sello_lee_hallazgos_de_auditoria(tmp_path, monkeypatch):
    monkeypatch.setattr(calidad, "CAL", tmp_path)
    pd.DataFrame({"id": ["H1", "H2"], "severidad": ["Crítico", "Menor"],
                  "estado": ["Cerrado", "Abierto"]}).to_csv(tmp_path / "auditoria-hallazgos.csv", index=False)
    escribir_json(tmp_path / "disponibilidad.json", {"ultimos_14_dias": {"disponibilidad_pct": 97.0}})
    escribir_json(tmp_path / "reproducibilidad.json", {"coinciden_pct": 100.0})
    s = calidad.sello({"inherentes": {"completitud": {"completitud_aplicable_pct": 99.0}}},
                      {"mantenibilidad": {"cobertura_pruebas_pct": 75.0}, "seguridad": {"secretos_en_historial": 0}})
    assert s["otorgable"] is True and s["resumen"].startswith("6 de 6")


def test_evaluacion_completa_sobre_dataset_real(salida, curado, monkeypatch, tmp_path):
    monkeypatch.setattr(calidad, "CURADO", curado)
    monkeypatch.setattr(calidad, "PARQUET", curado.with_suffix(".parquet"))
    monkeypatch.setattr(calidad, "CAL", tmp_path)
    r = calidad.ejecutar(tmp_path / "eval.json")
    i = r["iso25012"]["inherentes"]
    assert i["unicidad_claves_duplicadas"] == 0
    assert i["consistencia_min_frec_max_pct"] == 100.0
    assert r["iso25012"]["dependientes_del_sistema"]["confidencialidad_campos_personales_en_bronce"] == 0
    assert len(r["iso25010"]) == 8
    assert len(r["iso25010"]["adecuacion_funcional"]["requisitos"]) == 10


def test_reproducibilidad_ignora_solo_marcas_de_tiempo(tmp_path):
    a = escribir_json(tmp_path / "a.json", {"x": 1.0000001, "generado_utc": "hoy", "l": [{"_procesado_utc": 1}]})
    b = escribir_json(tmp_path / "b.json", {"x": 1.0000002, "generado_utc": "ayer", "l": [{"_procesado_utc": 2}]})
    c = escribir_json(tmp_path / "c.json", {"x": 2.0, "generado_utc": "hoy", "l": [{}]})
    assert reproducibilidad.huella(a) == reproducibilidad.huella(b)
    assert reproducibilidad.huella(a) != reproducibilidad.huella(c)
    assert reproducibilidad.huella(tmp_path / "no.json") is None


# ------------------------------------------------------------------ extractores
class Respuesta:
    def __init__(self, datos=None, status=200, texto="", url="https://x"):
        self._datos, self.status_code, self.text, self.url = datos, status, texto, url

    def json(self):
        return self._datos

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(f"HTTP {self.status_code}")


def test_openmeteo_reintenta_y_guarda_metadatos(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(openmeteo.time, "sleep", lambda s: None)
    llamadas = []

    def falso_get(url, params, headers, timeout):
        llamadas.append(params["latitude"])
        if len(llamadas) == 1:
            return Respuesta(status=429)
        return Respuesta({"daily": {"time": ["2026-11-01"], "temperature_2m_mean": [20],
                                    "precipitation_sum": [0]}})
    monkeypatch.setattr(openmeteo.requests, "get", falso_get)
    openmeteo.main()
    archivos = list((tmp_path / "data/bronce/openmeteo").glob("*.json"))
    assert len(archivos) == 3 and len(llamadas) == 4
    meta = json.loads(archivos[0].read_text(encoding="utf-8"))["_meta"]
    assert meta["licencia"].startswith("CC BY") and meta["capturado_utc"]


def test_banxico_exige_token_y_guarda(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("BANXICO_TOKEN", raising=False)
    with pytest.raises(SystemExit):
        banxico.main()
    monkeypatch.setenv("BANXICO_TOKEN", "t")
    monkeypatch.setattr(banxico.requests, "get", lambda *a, **k: Respuesta(
        {"bmx": {"series": [{"datos": [{"fecha": "01/11/2026", "dato": "18.0"}]}]}}))
    banxico.main()
    assert len(list((tmp_path / "data/bronce/banxico").glob("usdmxn_*.json"))) == 1


def test_inegi_se_omite_sin_token(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("INEGI_TOKEN", raising=False)
    inegi.main()
    assert "se omite" in capsys.readouterr().out


def test_redes_solo_guarda_conteos_y_respeta_pausa(tmp_path, monkeypatch):
    pausas = []
    monkeypatch.setattr(redes_sociales.time, "sleep", pausas.append)
    toot = {"id": "1", "created_at": "2026-11-20T10:00:00Z", "replies_count": 1, "reblogs_count": 2,
            "favourites_count": 3, "account": {"username": "persona"}, "content": "texto"}
    monkeypatch.setattr(redes_sociales.requests, "get",
                        lambda url, **k: Respuesta([toot] if "max_id" not in url else []))
    registros = redes_sociales.extraer_metricas_reales()
    assert len(registros) == 1 and registros[0]["interacciones_totales"] == 6
    assert not {"account", "content", "username"} & set(registros[0])
    assert pausas and min(pausas) >= 1.0
    archivo = redes_sociales.guardar_bronce(registros, tmp_path)
    assert json.loads(archivo.read_text(encoding="utf-8"))["_meta"]["total_publicaciones"] == 1


def test_sniim_ventanas_y_robots(tmp_path, monkeypatch):
    v = list(sniim.ventanas(dt.date(2026, 1, 1), dt.date(2026, 1, 25)))
    assert v[0][0] == dt.date(2026, 1, 1) and v[-1][1] == dt.date(2026, 1, 25)
    assert all(b >= a for a, b in v)
    monkeypatch.setattr(sniim.requests, "get", lambda *a, **k: Respuesta(texto="User-agent: *\nDisallow: /privado\n"))
    assert sniim.robots_ok(tmp_path) is True
    assert (tmp_path / "robots.txt").exists()
    monkeypatch.setattr(sniim.requests, "get", lambda *a, **k: Respuesta(texto="User-agent: *\nDisallow: /\n"))
    assert sniim.robots_ok(tmp_path) is False


def test_sniim_lee_marcador_de_pagina():
    class Pagina:
        def locator(self, selector):
            return SimpleNamespace(count=lambda: 1, inner_text=lambda: "Página 2 de 5")
    assert sniim.pagina_actual(Pagina()) == (2, 5)
