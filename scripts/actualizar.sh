#!/usr/bin/env bash
# Actualización completa del observatorio (Linux/macOS). Equivalente de actualizar_semanal.bat.
# Uso: scripts/actualizar.sh [--sin-captura]
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python}
if [[ "${1:-}" != "--sin-captura" ]]; then
  echo "[captura] Open-Meteo";  $PY src/extractores/openmeteo.py || echo "  aviso: Open-Meteo no respondió"
  echo "[captura] Banxico";     $PY src/extractores/banxico.py   || echo "  aviso: Banxico omitido (¿falta BANXICO_TOKEN?)"
  echo "[captura] Mastodon";    $PY src/extractores/redes_sociales.py || echo "  aviso: Mastodon no respondió"
  echo "[captura] SNIIM (21 días)"
  SNIIM_DESDE=$(date -d '21 days ago' +%F 2>/dev/null || date -v-21d +%F) SNIIM_VENTANA_DIAS=10 \
    $PY src/extractores/sniim.py || echo "  aviso: SNIIM incompleto; se usa la última captura válida"
fi
echo "[1/5] Pipeline E1 (plata, oro semanal)";      $PY -m pipeline.e1
echo "[2/5] Pipeline E3 (curado CSV + Parquet)";    $PY -m pipeline.e3
echo "[3/5] Pronósticos y estacionalidad";          $PY -m laboratorio.pronostico; $PY -m laboratorio.estacionalidad
echo "[4/5] Análisis multivariado";                 $PY -m laboratorio.multivariado
echo "[5/5] Tablero";                               $PY -m laboratorio.tablero
echo "Listo: docs/index.html"
