"""Fixtures compartidas: el pipeline corre una vez sobre la capa bronce versionada y
escribe todo en una carpeta temporal, para que las pruebas no dependan de archivos
generados previamente ni modifiquen el repositorio."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline import e1, e3

ROOT = Path(__file__).resolve().parent.parent
BRONCE = ROOT / "data" / "bronce"


@pytest.fixture(scope="session")
def salida(tmp_path_factory) -> Path:
    destino = tmp_path_factory.mktemp("datos")
    e1.ejecutar(BRONCE, destino)
    e3.ejecutar(BRONCE, destino)
    return destino


@pytest.fixture(scope="session")
def curado(salida) -> Path:
    return salida / "curado" / "precios_aguacate_mexico.csv"


@pytest.fixture()
def serie_semanal(tmp_path) -> Path:
    """Dos mercados sintéticos: uno con 70 semanas continuas y otro con un hueco."""
    rng = np.random.default_rng(4434)
    semanas = pd.date_range("2024-01-01", periods=70, freq="W-MON")
    precio = 40 + np.cumsum(rng.normal(0, 1.2, len(semanas))) + 3 * np.sin(np.arange(70) / 4)
    largo = pd.DataFrame({"mercado": "Prueba: Mercado largo", "semana": semanas,
                          "precio_frecuente_mxn_kg": precio, "dias_cotizados": 5,
                          "fix_mxn_usd": 18 + rng.normal(0, 0.1, len(semanas))})
    corto = largo.assign(mercado="Prueba: Mercado corto").drop(index=range(32, 36))  # tramos de 32 y 34
    ruta = tmp_path / "precios_semanales.csv"
    pd.concat([largo, corto]).to_csv(ruta, index=False)
    return ruta


@pytest.fixture()
def muestra_html(tmp_path) -> Path:
    """Copia local de dos páginas reales del SNIIM para el experimento."""
    carpeta = tmp_path / "muestra"
    carpeta.mkdir()
    for ruta in sorted((BRONCE / "sniim" / "2026-11-09").glob("*.html"))[:2]:
        shutil.copy(ruta, carpeta / ruta.name)
    return carpeta


def escribir_json(ruta: Path, datos) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return ruta
