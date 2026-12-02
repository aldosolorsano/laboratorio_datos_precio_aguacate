# Pitch del Demo Day (7 min) y preparación de preguntas cruzadas (5 min)

**Regla del jurado:** responder con evidencia *de dónde salen los datos*, *cómo sabemos que es cierto* y *por qué confiar en el sistema*. Al minuto 7 se corta.
**Antes de entrar:** correr `python demo.py --sin-red --no-abrir` una vez para calentar cachés, y abrir el tablero en una pestaña. Tener listo el video de plan B.

## Guion cronometrado

| Tiempo | Quién | Pantalla | Qué decir (ideas clave, no leer) |
|---|---|---|---|
| 0:00–0:40 | **Luis** | Portada del tablero | "En febrero el aguacate Hass cuesta 18 % menos que su tendencia; en julio, 25 % más. Un productor que corta en el mes equivocado deja ese dinero en la mesa. Hoy esa decisión se toma con grupos de WhatsApp. Nosotros la tomamos con 30,020 cotizaciones oficiales validadas." |
| 0:40–2:00 | **Aldo** · *¿De dónde salen los datos?* | Sección *Datos y método* | Cuatro fuentes reales: SNIIM (46 centrales, con robots.txt respetado y 3 s entre acciones), Banxico, Open-Meteo y Mastodon (solo conteos, cero datos personales). Capas bronce → plata → oro → curado. La captura corre sola en GitHub Actions. "Detectamos que el SNIIM nos devolvía incompletos los meses de noviembre a abril; corregimos el extractor y pasamos de 28 a **160 semanas continuas**." |
| 2:00–3:30 | **Elías** · *¿Cómo sabemos que es cierto?* | Pronóstico de Iztapalapa y estacionalidad | Cuatro modelos probados con 8 semanas que no vieron. En Iztapalapa, ARIMA se equivoca $0.83/kg, **43 % menos** que repetir el último precio. En Felipe Ángeles **no gana**, y lo decimos. Los residuos pasan Ljung-Box. Estacionalidad: julio +25 % y febrero −18 %, Kruskal-Wallis p = 0.008. Mapa de 42 centrales: el Norte paga **+19 %**, MANOVA confirmado con permutación. |
| 3:30–4:30 | **Luis** · *¿Por qué confiar?* | Sección *Por qué confiar* | Tres puertas: pandera (8 registros en cuarentena con motivo), CI (74 % de cobertura, gitleaks, pip-audit) y supuestos estadísticos. ISO/IEC 25012: 99.96 % de completitud, 100 % de trazabilidad. "El Sello lo mostramos tal cual: **4 de 6**. Nos faltan la auditoría cruzada que no hicimos en E2 y la disponibilidad: hubo una caída de 26 h y la medimos, 92 %. Preferimos mostrar un 4 de 6 verdadero que un 6 de 6 falso." |
| 4:30–6:15 | **Los tres** · *Demo en vivo* | Terminal → tablero | `python demo.py`: (1) captura en vivo de SNIIM y Mastodon; (2) **inyectamos un registro defectuoso y la puerta lo rechaza frente al jurado** con su motivo; (3) se reentrenan los modelos y se regenera el tablero. Aldo narra la terminal, Elías el pronóstico actualizado y Luis la cuarentena. |
| 6:15–7:00 | **Elías** | *Simulador de envío* y modelo de negocio | Escribir en vivo el flete a cada región: el simulador dice a dónde conviene mandar la carga y cuánto deja. "Esto es lo que paga el cliente." Suscripción de $1,500/mes para empacadoras; el costo de operación es ≈ $2,400/mes con horas de analista incluidas, así que **con 2 clientes** se cubre. "Una sola carga vendida en la región y el mes correctos paga el año de suscripción." |

**Si la demo falla:** decirlo en una frase ("el SNIIM no responde en este momento"), correr `python demo.py --sin-red`, que usa la última captura válida. Si todo falla, reproducir el video de 2 minutos. La rúbrica baja la demo a la mitad con video, así que se intenta primero el modo sin red.

## Preguntas cruzadas probables (cada integrante debe poder responder cualquiera)

### Ingeniería de Datos
- **¿Cómo resolvieron los faltantes?** Clima nulo para orígenes sin estación (Puebla, Nayarit…): no aplica, no se imputa. FIX nulo en días sin publicación de Banxico. En la serie semanal hay 0 semanas interpoladas en los tres mercados pronosticados, porque la recaptura cerró los huecos.
- **¿Atípicos?** 111 marcados por IQR y **conservados**: el pico de $100/kg de 2024 fue real. Los 8 rechazos son errores de captura del SNIIM (mínimo > frecuente), no atípicos.
- **¿Por qué Parquet?** Columnar y comprimido: 0.18 MB contra 9.16 MB del CSV (98 % menos), con tipos estrictos.
- **¿Ética de redes?** API oficial, solo conteos por día, 1.5 s entre peticiones y sin cuentas ni textos. Una prueba automática lo verifica en cada cambio.

### Análisis Estadístico
- **¿Por qué ARIMA(2,1,2) en Iztapalapa?** ADF p = 0.32 en nivel, así que se diferencia (d = 1), y tras diferenciar p < 0.001. Se compararon 9 órdenes (p, q ∈ {0, 1, 2}) por AIC; ganó el de menor AIC entre los que convergieron.
- **¿Aditiva o multiplicativa?** Correlación nivel–dispersión de 0.47 en Iztapalapa (< 0.5): la amplitud no crece con el nivel, así que aditiva. Además se probaron precio y log-precio, y por MAE ganó la escala original.
- **¿Por qué intervalos tan anchos?** La volatilidad semanal es real (desviación de ±$4–7 por semana). El intervalo contuvo 8 de 8 semanas de prueba. Es honesto, no un error.
- **¿Por qué MANOVA y no seis ANOVA?** Con 6 ANOVA al 5 %, la probabilidad de un falso positivo sube a 26 %, y se ignora la correlación entre variables. Como Mardia rechaza la normalidad, la significancia se confirmó con 999 permutaciones de regiones entre mercados completos (p = 0.003).
- **¿El experimento?** 2³ con 3 réplicas aleatorizadas y la réplica como bloque. El parser domina (F = 1350) e interactúa con el número de procesos: paralelizar solo conviene con el parser lento. La confirmación cayó dentro del intervalo predicho. El 2⁴⁻¹ (D = ABC, resolución IV) ahorra 50 % de corridas, pero cada efecto principal queda confundido con una interacción triple. *(Detalle en [experimento-factorial.md](experimento-factorial.md).)*

### Calidad
- **¿Cómo midieron la disponibilidad?** Con la bitácora pública de GitHub Actions. Disponible = hay una captura exitosa con menos de 36 h. Últimos 14 días: 92.26 %, MTBF 310 h, MTTR 26 h, por una caída real del 30 nov al 2 dic: el cron de GitHub no se disparó el 30 y Open-Meteo falló el 1; 26 h sin captura fresca. El tablero y el Sello lo muestran tal cual. En la semana de E1 fue 69 %, porque la captura arrancó el 9 de noviembre.
- **¿Qué pasó con la auditoría cruzada?** No se realizó en E2. Lo declaramos en la [revisión interna](revision-interna.md) (H-01) y es uno de los dos criterios que nos faltan.
- **¿MoProSoft/CMMI?** Ver [modelos de proceso](../E3/modelos-proceso-sello-tdl.md). Brecha principal: verificación independiente (PPQA). La revisión interna de E4 es el primer paso para cerrarla.
- **¿ISO 9126 vs. 25010?** 25010 sustituye a 9126 y agrega la calidad de los datos (25012). ISO 9001 asegura el proceso; 25010/25012 evalúan el producto. *(Cuadro en [evaluacion-iso.md](evaluacion-iso.md) §3.)*
