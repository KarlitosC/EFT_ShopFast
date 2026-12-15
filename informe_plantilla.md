# Informe técnico · ShopFast

Integrantes: ____________________   Fecha: __________

> **Cómo usar este borrador:** el texto está escrito a partir del caso y del código del paquete. Todo lo marcado **[COMPLETAR]** son números o capturas que deben salir de *sus* mediciones (Hito 2 y 5). Revisen cada frase: en la defensa tienen que poder explicarla como propia. Declaren el uso de IA en la sección 1.9.

## 1.1 Introducción y objetivos (IE1, IE2)
- **Problema y meta:** ShopFast es una tienda online de electrónica con 50.000 clientes activos y 5.000 productos. Las ventas llevan 6 meses estancadas: la conversión es 2,3 % y el ticket promedio US$ 85, porque los clientes no encuentran productos relevantes. La meta es llegar a 4 % de conversión y US$ 120 de ticket con recomendaciones personalizadas.
- **Stakeholders:** (a) *ShopFast / dirección comercial*: quiere más conversión y ticket con costo controlado; (b) *clientes*: quieren ver productos relevantes rápido; (c) *equipo técnico*: necesita un sistema simple de operar, monitorear y reentrenar; (d) *docente/evaluador*: verifica que la solución cumpla los requisitos mínimos.
- **Restricciones:** respuesta < 500 ms; historial de 50.000 usuarios; disponibilidad 99 % en horario comercial; costo AWS ≤ US$ 200/mes. Datos del proyecto son sintéticos (5.000 usuarios, 500 productos, 150.000 interacciones).
- **Por qué responde al objetivo:** un modelo de filtrado colaborativo (SVD) entrega "Recomendado para ti" (home) y "También te puede interesar" (página de producto) por una API REST segura que la tienda consume en tiempo real. Se mide con latencia (p95), tasa de error y, en producción real, conversión y ticket promedio.

## 1.2 Contexto y alcance (IE9, IE21)
**API REST (5 rutas):**

| Ruta | Para qué sirve | Protegida |
|---|---|---|
| `GET /salud` | Estado del servicio (health check) | No |
| `GET /v1/recomendaciones/{usuario_id}?n=10` | Top-N para el usuario; usuario nuevo → más vendidos | Sí |
| `GET /v1/productos/{producto_id}/similares?n=5` | Productos parecidos; 404 si no existe | Sí |
| `POST /v1/interacciones` | Registra vista, carrito o compra (201 / 422) | Sí |
| `GET /v1/metricas` | Contadores y latencia p50/p95/p99 | Sí |

**Diagrama C4 nivel 1 (contexto):**

```mermaid
flowchart LR
  cliente(["Cliente<br/>navega y compra"]):::p
  equipo(["Equipo técnico<br/>opera y monitorea"]):::p
  tienda["Tienda web ShopFast<br/>[Sistema externo]"]:::e
  gh["GitHub Actions<br/>[Sistema externo]"]:::e
  sr["Sistema de recomendación<br/>recomienda por usuario y busca similares"]:::s
  cliente -->|"HTTPS"| tienda
  tienda -->|"REST/JSON + X-API-Key (HTTPS)"| sr
  equipo -->|"dashboard y métricas"| sr
  gh -->|"build, test, deploy"| sr
  classDef p fill:#08427b,color:#fff,stroke:#052e56
  classDef s fill:#1168bd,color:#fff,stroke:#0b4884
  classDef e fill:#999,color:#fff,stroke:#6b6b6b
```

- **Interfaces y flujo de datos:** la tienda llama a la API con `X-API-Key` por HTTPS; la API consulta al modelo por `POST /invocations` (red interna) y devuelve JSON con productos, motivo y latencia. Las interacciones (`POST /v1/interacciones`) quedan en memoria de la API y sirven, en una versión productiva, para el reentrenamiento semanal.

## 1.3 Estrategia de solución (IE11, IE2)
- **Arquitectura elegida:** microservicios ligeros en contenedores: `gateway` (nginx, TLS) → `api` (FastAPI) → `modelo` (servidor con contrato SageMaker `/ping` e `/invocations`) + `dashboard` (Streamlit). La API no carga el modelo: lo invoca por HTTP. Así el modelo se escala, reemplaza o migra a SageMaker sin tocar la API.
- **Alternativas descartadas:** (1) *monolito* con el modelo dentro de la API: más simple, pero no se escala ni se cambia por separado y no calza con el contrato SageMaker; (2) *servidores EC2 encendidos 24/7* (opción B de costos): ~US$ 80+/mes vs ~US$ 2 serverless para 250.000 solicitudes/mes, y hay que operar los servidores; (3) *red neuronal / GPU*: innecesaria para 150.000 interacciones, SVD entrena en segundos en CPU.
- **Principios de diseño:**
  - *Escalabilidad:* la API se replica con `--scale`. Cada réplica mantiene sus propias métricas, interacciones, límites y respaldo en memoria; el gateway reparte la carga (reemplazo de ALB/Auto Scaling).
  - *Flexibilidad:* modelo como contenedor independiente con contrato estándar; configuración por variables de entorno (`API_KEY`, `MODELO_URL`, `LIMITE_POR_MINUTO`).
  - *Seguridad:* clave de API comparada en tiempo constante, límite de 100 solicitudes/min (429), HTTPS en el gateway.
  - *Observabilidad:* `/v1/metricas` (p50/p95/p99, errores), dashboard, `docker stats` y `docker compose logs`.
  - *Confiabilidad:* timeout de 2 s hacia el modelo, error 502 controlado y **respaldo** con los más vendidos en memoria si el modelo se cae; healthcheck del modelo antes de arrancar la API.

## 1.4 Bloques de construcción (IE9)
**C4 nivel 2 (contenedores):**

```mermaid
flowchart TB
  cliente(["Cliente / Tienda web"]):::p
  equipo(["Equipo técnico"]):::p
  subgraph SR["Sistema de recomendación (docker compose)"]
    direction TB
    gw["gateway · nginx<br/>HTTPS 8443, balanceo"]:::c
    api["api · FastAPI<br/>auth, límite 429, rutas /v1, métricas, respaldo"]:::c
    mod["modelo · SVD (numpy)<br/>GET /ping · POST /invocations :8080"]:::c
    dash["dashboard · Streamlit<br/>:8501"]:::c
  end
  cliente -->|"HTTPS 8443"| gw
  gw -->|"HTTP 8000"| api
  api -->|"POST /invocations (timeout 2 s)"| mod
  equipo -->|"navegador"| dash
  dash -->|"REST + X-API-Key"| api
  classDef p fill:#08427b,color:#fff,stroke:#052e56
  classDef c fill:#438dd5,color:#fff,stroke:#2e6295
```

| Contenedor | Qué hace | Equivalente AWS |
|---|---|---|
| gateway | TLS + balanceo | ALB / API Gateway |
| api | Seguridad, rutas, métricas, respaldo | Lambda / ECS |
| modelo | Predice (`/invocations`) | Endpoint SageMaker |
| dashboard | Visualiza resultados | Dashboard CloudWatch / QuickSight |

*(Opcional, puntos extra)* **C4 nivel 3 (componentes de la API):**

```mermaid
flowchart LR
  R[Rutas /v1/...] --> A[autenticar: X-API-Key + límite/min]
  R --> C[consultar: mide latencia y cuenta errores]
  C --> B[Backend: Http o Local]
  C --> F[respaldo: más vendidos en memoria]
  R --> M[estadísticas en memoria: contadores, percentiles]
```

## 1.5 Runtime y despliegue (IE17, IE13, IE7)
- **Flujo de una petición de recomendaciones:** (1) la tienda hace `GET /v1/recomendaciones/12` con `X-API-Key` por HTTPS; (2) el gateway termina TLS y envía a una réplica de `api`; (3) `api` valida clave y límite por minuto; (4) `api` llama a `modelo /invocations` (timeout 2 s); (5) el modelo calcula el top-N de productos no vistos; (6) `api` mide la latencia, actualiza contadores y devuelve JSON; (7) la tienda muestra las tarjetas. Si el modelo falla: `api` responde con el respaldo de más vendidos (o 502 si aún no hay respaldo).
- **Balanceo y caída de una réplica:** nginx resuelve `api` por DNS de Docker cada 5 s y reparte entre réplicas; si una cae, deja de recibir tráfico y las demás siguen sirviendo. **[COMPLETAR: prueba hecha con `--scale api=2` y bajando una réplica]**
- **Pipeline CI/CD (GitHub Actions):** *build-y-test* instala dependencias, ejecuta `pytest pruebas -q` y construye las imágenes (`docker compose build`); *deploy* levanta el sistema (`docker compose up -d --build`), espera `/salud` y corre `verificar_contrato.py` por HTTPS (24/24). En AWS el *deploy* sería `sam deploy`/actualización del endpoint de SageMaker.

## 1.6 Recursos y conceptos clave (IE4, IE9, IE15)
- **¿Por qué CPU y no GPU?** El modelo es SVD (factorización de matrices): son productos de matrices pequeñas (5.000 × 8 factores) que entrenan en ~2 s en CPU y predicen en milisegundos. Una GPU subiría el costo sin mejorar la latencia.
- **Dimensionamiento medido:** carga pico del caso = 2.100 solicitudes/hora ≈ 0,6 solicitudes/s, muy por debajo de la capacidad de una réplica. Límites en compose: modelo 1 CPU / 1 GB. **[COMPLETAR con `docker stats --no-stream`: CPU % y MEM por contenedor]**

  | Réplicas (api / modelo) | Usuarios simultáneos | p95 (ms) | Errores | ¿Cumple 500 ms? |
  |---|---|---|---|---|
  | 1 / 1 | 20 | **[COMPLETAR]** | **[COMPLETAR]** | **[COMPLETAR]** |
  | 2 / 2 | 20 | **[COMPLETAR]** | **[COMPLETAR]** | **[COMPLETAR]** |

  Conclusión (3 líneas, **[COMPLETAR con su resultado]**): qué mejoró al subir réplicas, qué no, y qué optimizarían (caché de más vendidos, menos factores, más réplicas). Si hubo `429`, expliquen que se subió `LIMITE_POR_MINUTO` porque la prueba mide capacidad.
- **Seguridad aplicada:** clave de API obligatoria (401), comparación en tiempo constante, límite de 100 solicitudes/min por clave (429), HTTPS (TLS 1.2/1.3) en el gateway; la clave se pasa por variable de entorno (en AWS: Parameter Store/Secrets Manager).
- **Monitoreo:** `/v1/metricas` (solicitudes, errores 4xx/5xx, tasa de error, p50/p95/p99, respaldos usados), dashboard de Streamlit, `docker stats` y logs; en AWS: CloudWatch Metrics/Logs/Alarms.

## 1.7 Decisiones y calidad (IE11, IE2)
1. **Modelo como servicio separado con contrato SageMaker** → permite escalarlo o migrarlo a AIaaS sin cambiar la API (flexibilidad, IL3.2).
2. **SVD en CPU** → suficiente (RMSE y Precisión@10 mejores que "los más vendidos", ver tabla del Hito 2), barato y rápido de entrenar.
3. **Respaldo de más vendidos + timeout de 2 s** → ante caída del modelo el cliente sigue viendo productos (confiabilidad y meta de disponibilidad 99 %).

| Requisito | Meta | Cómo se midió |
|---|---|---|
| Latencia | < 500 ms | p95 de Locust y `/v1/metricas` **[COMPLETAR]** |
| Disponibilidad | 99 % horario comercial | Healthcheck + respaldo; prueba de caída del modelo **[COMPLETAR]** |
| Seguridad | Auth + HTTPS | Verificador (401 / 429) y acceso por 8443 |
| Escalabilidad | 50.000 usuarios | Réplicas + demanda pico 2.100 req/h |

## 1.8 Integración y resultados (IE19, IE21)
- **Despliegue en SageMaker:** el contenedor `modelo` ya expone `GET /ping` y `POST /invocations` en el puerto 8080 con comando `serve` y el modelo en `/opt/ml/model`. Se sube la imagen a ECR, el artefacto `modelo/` a S3, se crea un *Model* + *Endpoint* (ml.t3.medium) y la API cambia `MODELO_URL` por la invocación del endpoint (firma SigV4 con `boto3`/IAM). Cambia: autenticación IAM y el costo por hora del endpoint.
- **Costos AWS (supuestos fijos: 250.000 solicitudes/mes, 300 ms, 1 GB, región us-east-1).** *Estimación con precios públicos de lista; verifiquen y capturen el resultado en https://calculator.aws/ antes de entregar.*

  | Opción | Servicios | Costo mensual estimado | ¿Cumple US$ 200? |
  |---|---|---|---|
  | A (serverless) | Lambda: 250.000 × 0,3 s × 1 GB = 75.000 GB-s ≈ US$ 1,25 + solicitudes US$ 0,05; API Gateway REST ≈ US$ 0,88 | **≈ US$ 2–3** (sin capa gratuita) | Sí |
  | B (servidores) | 2 × EC2 t3.medium (≈ US$ 0,0416/h × 730 h ≈ US$ 61) + ALB (≈ US$ 16 + LCU) + EBS | **≈ US$ 80–90** | Sí |

  **Elección:** A (serverless), porque la carga es baja (≈ 0,1 solicitud/s promedio), se paga por uso, escala sola y no hay servidores que operar. B solo conviene con tráfico alto y constante. Para el entrenamiento semanal en SageMaker (ml.t3.medium, ~minutos) el costo es de centavos. Con AIaaS (endpoint siempre encendido) el costo sube a ≈ US$ 40–50/mes, aún bajo el tope.
- **Comunicación entre servicios:** HTTPS cliente→gateway; HTTP/JSON en la red interna de Docker (gateway→api→modelo, aislada). En AWS: VPC privada + TLS + IAM entre servicios.

## 1.9 Riesgos y referencias (IE23)

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| El modelo se cae o tarda | Media | Alto | Timeout 2 s, respaldo de más vendidos, healthcheck, réplicas |
| Fuga o abuso de la clave de API | Media | Alto | Clave por variable de entorno/Parameter Store, límite 100/min, HTTPS, rotación |
| Modelo se degrada con el tiempo (nuevos productos/usuarios) | Alta | Medio | Reentrenamiento semanal, versionado de modelos, monitoreo de métricas de negocio |
| Costo sobre el tope si crece el tráfico | Baja | Medio | Serverless pago por uso, alarma de presupuesto |

**Limitaciones honestas:** los datos son inventados y las métricas son optimistas (evaluadas sobre productos ya existentes, no representan clientes reales); el sistema se ejecutó en Docker local, no en AWS (el despliegue y los costos AWS se explican y calculan en papel); las interacciones se guardan solo en memoria. **[COMPLETAR: lo que no pudieron probar]**

**Uso de IA (declaración obligatoria):** **[COMPLETAR: qué herramienta de IA se usó (p. ej., Claude), para qué (borrador del código de los TODO, estructura del informe, guion) y cómo lo validaron: ejecutaron el verificador 24/24, pytest, revisaron y entienden cada parte]**. Citar según https://bibliotecas.duoc.cl/ia.

**Referencias (APA)** — verifiquen y completen años/URLs consultados:
- Amazon Web Services. (s. f.). *AWS Pricing Calculator*. https://calculator.aws/
- Amazon Web Services. (s. f.). *Use your own inference code with hosting services (SageMaker AI)*. https://docs.aws.amazon.com/sagemaker/
- Brown, S. (s. f.). *The C4 model for visualizing software architecture*. https://c4model.com
- Starke, G., & Hruschka, P. (s. f.). *arc42 architecture documentation template*. https://arc42.org
- Koren, Y., Bell, R., & Volinsky, C. (2009). Matrix factorization techniques for recommender systems. *Computer, 42*(8), 30–37.
- Duoc UC. (2025). *EFT ITY1102: Encargo con presentación* [Documento institucional].
