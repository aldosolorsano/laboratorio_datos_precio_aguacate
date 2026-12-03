#!/usr/bin/env bash
# Genera toda la evidencia de calidad del observatorio en calidad/ (Linux/macOS).
# Uso: scripts/verificar_calidad.sh   (desde la raíz, con el entorno virtual activo)
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python}

echo "[1/7] Linter";              $PY -m ruff check .
echo "[2/7] Pruebas + cobertura"; $PY -m pytest -q --cov --cov-report=term --cov-report=json:calidad/cobertura.json
echo "[3/7] Dependencias";        $PY -m pip_audit -r requirements-e3.txt -r requirements-sniim.txt -f json -o calidad/pip-audit.json || true
echo "[4/7] Secretos (gitleaks)"
if command -v gitleaks >/dev/null; then
  gitleaks git . --redact --no-banner --report-format json --report-path calidad/gitleaks.json
elif command -v docker >/dev/null; then
  docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:v8.24.3 git /repo --redact --no-banner \
    --report-format json --report-path /repo/calidad/gitleaks.json
else
  echo "  gitleaks no disponible: el criterio queda 'sin evidencia'"
fi
echo "[5/7] Disponibilidad";      $PY tools/disponibilidad.py
echo "[6/7] Reproducibilidad";    $PY tools/reproducibilidad.py
echo "[7/7] ISO 25010/25012 y Sello TDL"; $PY tools/calidad.py
