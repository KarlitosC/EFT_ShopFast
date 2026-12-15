# Guion de defensa · ShopFast (EFT ITY1102)

Formato: **5 min** de presentación grupal con demo en vivo + **10 min** de preguntas individuales (2–3 min por persona). Apoyo visual: máximo 6 láminas.

## 0. Antes de entrar (checklist)
- `docker compose up -d` ya corriendo; `docker compose ps` con 4 servicios `running` (modelo `healthy`).
- Pestañas abiertas: `https://localhost:8443/docs` (certificado ya aceptado), dashboard `http://localhost:8501`, terminal con `verificar_contrato.py`.
- Clave de API a mano (`clave-de-prueba`). Respaldo del proyecto en la nube y capturas por si falla la demo.
- Esperar 60 s tras ensayos (límite 429) o reiniciar la API.

## 1. Láminas sugeridas (6)
1. Caso y objetivo (2,3 % → 4 %; US$ 85 → 120; 500 ms / 99 % / US$ 200)
2. Arquitectura C4 nivel 2 + flujo de una petición
3. Decisiones y patrones (modelo desacoplado, respaldo, gateway)
4. Métricas: tabla de réplicas y latencia p95 (con *sus* números)
5. Costos AWS: serverless vs. servidores, y despliegue en SageMaker
6. Conclusiones, riesgos y mejoras

## 2. Guion de 5 minutos
| Min | Quién (asignen) | Qué decir / mostrar | Indicadores |
|---|---|---|---|
| 0:00–0:40 | Integrante 1 | ShopFast vende electrónica y convierte solo 2,3 %. Nuestro sistema recomienda por usuario con SVD, expuesto por API REST. Mostrar C4 nivel 2: gateway → api → modelo + dashboard. | IE3, IE10 |
| 0:40–3:10 | Integrante 2 y 3 (demo) | 1) `docker compose ps`. 2) En `/docs`: recomendaciones de un usuario conocido (ej. 10) y de uno nuevo (888888 → "más vendidos"). 3) Similares del producto 40 y registrar una interacción (201). 4) Llamada sin clave → **401**. 5) `/v1/metricas` o dashboard con latencia. 6) *(Opcional impactante)* `docker compose stop modelo` y volver a pedir recomendaciones → **respaldo**. | IE18, IE22, IE16 |
| 3:10–4:00 | Integrante 3 | Tabla de rendimiento: 1 vs 2 réplicas, p95 vs meta 500 ms; `pytest` verde y verificador 24/24; pipeline CI/CD. | IE25 |
| 4:00–4:30 | Integrante 4 | Costos: A serverless ≈ US$ 2–3 vs B servidores ≈ US$ 80–90; ambos bajo US$ 200; elegimos A. Despliegue en SageMaker (`/ping`, `/invocations`). | IE20 |
| 4:30–5:00 | Integrante 1 | Impacto: personalización para llegar a 4 % / US$ 120 (en producción se medirá con A/B); limitaciones: datos sintéticos. | IE27 |

*Regla del enunciado: cada integrante presenta al menos una sección técnica que implementó y participa en la demo.*

## 3. Preguntas típicas y respuestas modelo (adáptenlas con sus palabras y números)
1. **¿Por qué esta arquitectura y qué descartaron? (IE3, IE12)** Separamos gateway, API y modelo en contenedores para escalar y reemplazar cada uno por separado; el modelo sigue el contrato de SageMaker, así migrarlo es cambiar una URL. Descartamos un monolito (no escala por partes) y servidores EC2 siempre encendidos (más caros y más operación).
2. **¿Cómo saben que cumple 500 ms? Muéstrenlo. (IE10, IE25)** Locust con 20 usuarios: p95 = **[su número]** ms; también `/v1/metricas` entrega p50/p95/p99. Mostrar la tabla y el CSV de `resultados/`.
3. **¿Qué pasa si el modelo se cae? (IE16, IE18)** La API tiene timeout de 2 s; si falla, responde con los más vendidos guardados en memoria (`origen: "respaldo"`); si aún no hay respaldo responde 502 controlado. Se ve en `/v1/metricas` (`respaldos_usados`). La prueba automatizada está en `test_api.py`.
4. **¿Cuánto costaría en AWS y por qué esa opción? (IE5, IE20)** Con 250.000 solicitudes/mes, 300 ms y 1 GB: serverless ≈ US$ 2–3 y servidores ≈ US$ 80–90 (cálculo en la calculadora AWS, **[su captura]**). Elegimos serverless por carga baja y pago por uso.
5. **¿Qué parte construiste y cómo se conecta? (IE26, IE27)** Cada uno prepare 30 s: qué archivo/hito hizo (api.py, compose, CI, pruebas, informe, costos), cómo se conecta con el resto y una decisión que tomó.
6. **¿Qué mejorarían? (IE25)** Persistir interacciones en una base de datos y reentrenar semanalmente; caché de más vendidos; métricas en CloudWatch; A/B test para medir conversión real; evaluar el modelo con datos reales.

**Preguntas extra posibles:** ¿Qué miden RMSE y Precisión@10 y por qué son optimistas? ¿Por qué CPU y no GPU? ¿Qué hace `compare_digest`? ¿Qué es el 429 y por qué por clave? ¿Qué reemplaza al gateway en AWS? ¿Qué cambia al pasar a SageMaker (IAM, endpoint siempre encendido)?

## 4. Recordatorio sobre IA
Si usaron IA, deben poder explicar **cada línea** como propia y declararla en el informe (ver reglas de uso de IA del enunciado).
