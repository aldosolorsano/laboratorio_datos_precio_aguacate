# Plan B técnico y defensa de Ingeniería de Datos · Demo Day

Preparado en las Sesiones #54–#55 (2 dic 2026). Lo deben poder explicar **todos** los integrantes.

## 1. Respuesta al jurado: "¿De dónde vienen sus datos y cómo garantizan que sean limpios?"

> Los precios vienen del **SNIIM** de la Secretaría de Economía, la fuente oficial de precios mayoristas: 30,020 cotizaciones de 46 centrales de abasto, de noviembre de 2023 a noviembre de 2026. Les sumamos tres fuentes de contexto: el **tipo de cambio FIX de Banxico**, el **clima de Open-Meteo** en las tres zonas productoras y las **menciones de Mastodon** como señal de atención pública.
>
> La captura es **automática**: GitHub Actions corre el extractor de clima, dólar y redes todos los días y el de SNIIM cada lunes. El SNIIM no tiene API, así que lo automatizamos con Playwright respetando su `robots.txt` y con 3 segundos entre acciones.
>
> El dato pasa por tres capas. En **bronce** guardamos el HTML o JSON tal como llegó, con su hash SHA-256. En **plata** convertimos todo a pesos por kilo y lo pasa una **puerta de calidad con pandera**: tipos, precios positivos, claves únicas y mínimo ≤ frecuente ≤ máximo. Lo que falla no se borra: va a **cuarentena** con su motivo (hoy son 8 registros, 0.03 %). En **oro** se integra con el dólar, el clima y las redes, y cada fila conserva el archivo bronce del que salió. Por eso tenemos 100 % de trazabilidad.

Evidencia para enseñar: [`docs/E3/datasheet.md`](../E3/datasheet.md) · [`data/oro/linaje.json`](../../data/oro/linaje.json) · paso 2 de `python demo.py`.

## 2. Plan B por tipo de falla

| Falla en vivo | Cómo se detecta | Acción inmediata (≤ 30 s) | Por qué funciona |
|---|---|---|---|
| Sin internet en el auditorio | `demo.py` marca ⚠ en la captura | `python demo.py --sin-red` | Bronce está versionado en el repo: el pipeline completo se reconstruye offline en ~19 s |
| SNIIM lento, caído o paginación incompleta | El extractor imprime "Consulta incompleta" y sale con error | La demo sigue con la última captura válida (lo dice en pantalla) | El extractor nunca publica una semana parcial |
| Banxico sin token o límite de peticiones | "aviso: Banxico omitido" | Se usa la última captura `usdmxn_*.json` | 1 sola petición por ejecución; el token vive en GitHub Secrets |
| Open-Meteo responde 429/5xx | Mensajes `[reintento n]` | Reintentos con espera exponencial; si se agotan, última captura | Ya pasó el 1 dic 2026 y el pipeline siguió |
| Mastodon limita peticiones (300 / 5 min) | Aviso "Mastodon no respondió" | Se usan los conteos ya capturados | Máximo 12 peticiones por ejecución, con 1.5 s de pausa |
| Falla la laptop o Python | — | Abrir el tablero publicado en GitHub Pages desde el celular | El tablero es HTML estático y funciona sin backend |
| No hay proyector ni red | — | Reproducir el video de 2 min ([guion](guion-video-2min.md)) descargado en local | Última línea de defensa |

**Checklist 30 min antes:**
1. `git pull` y `source .venv/bin/activate`.
2. `python demo.py --sin-red --no-abrir` una vez, para calentar cachés.
3. Tablero abierto en una pestaña: `docs/index.html` y la URL de GitHub Pages.
4. Pestaña con la última corrida verde de GitHub Actions.
5. Video del plan B descargado en local (no depender de YouTube o Drive).

## 3. Dominio cruzado de roles

Cada integrante explica las tres piezas sin ayuda. Marcar al practicar:

| Pregunta probable del jurado | Aldo | Elías | Luis |
|---|:-:|:-:|:-:|
| ¿Cómo funciona el extractor del SNIIM si no tiene API? (Playwright, ventanas de 10 días, verificación de páginas, robots.txt) | ☐ | ☐ | ☐ |
| ¿Qué regla de limpieza aplican y por qué MXN/kg? (precio ÷ peso de la presentación; se rechaza una presentación sin peso) | ☐ | ☐ | ☐ |
| ¿Qué pasa con un registro inválido? (pandera → cuarentena con motivo; nunca se borra en silencio) | ☐ | ☐ | ☐ |
| ¿Por qué no eliminan atípicos? (111 marcados por IQR; el pico de $100/kg de 2024 fue real) | ☐ | ☐ | ☐ |
| ¿Cómo saben que el dataset no tiene datos personales? (exclusión en origen + prueba automatizada + gitleaks) | ☐ | ☐ | ☐ |
| ¿Qué optimizaron y cuánto? (limpieza 2.85× más rápida, −59 % RAM, −98 % disco; ver [optimización medida](../E3/optimizacion-medida.md)) | ☐ | ☐ | ☐ |
