@echo off
chcp 65001 > nul
echo =====================================================================
echo  OBSERVATORIO DE PRECIOS DEL AGUACATE - ACTUALIZACION SEMANAL
echo =====================================================================
echo.
echo [1/7] Obteniendo datos de clima (Open-Meteo)...
.venv\Scripts\python.exe src\extractores\openmeteo.py

echo.
echo [2/7] Obteniendo redes sociales en tiempo real...
.venv\Scripts\python.exe src\extractores\redes_sociales.py

echo.
echo [3/7] Procesando pipelines E1 y E3 (plata, oro, CSV y Parquet)...
.venv\Scripts\python.exe -m pipeline.e1
.venv\Scripts\python.exe -m pipeline.e3

echo.
echo [4/7] Calculando proyecciones para todos los mercados mayoristas...
.venv\Scripts\python.exe -m laboratorio.pronostico
.venv\Scripts\python.exe -m laboratorio.estacionalidad

echo.
echo [5/7] Ejecutando analisis multivariado (PCA, MANOVA, Mardia)...
.venv\Scripts\python.exe -m laboratorio.multivariado

echo.
echo [6/7] Generando tablero web interactivo actualizado...
.venv\Scripts\python.exe -m laboratorio.tablero

echo.
echo [7/7] Verificando pruebas de calidad...
.venv\Scripts\python.exe -m pytest -q

echo.
echo =====================================================================
echo  ACTUALIZACION COMPLETADA CON EXITO.
echo  Puedes abrir el tablero actualizado en: docs\index.html
echo =====================================================================
if "%~1"=="--no-pause" goto :eof
pause
