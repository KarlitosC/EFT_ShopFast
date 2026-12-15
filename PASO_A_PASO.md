# EFT ITY1102 · ShopFast · Paso a paso

Sigue los hitos **en orden**. Cada uno termina con una **comprobación** (algo que ves en pantalla) y una **evidencia** (lo que guardas para el informe y la defensa).
Todos los comandos son para **PowerShell**, ejecutados dentro de esta carpeta.

> **Si te trabas:** mira el proyecto de ejemplo (`ejemplo-triage-de-mensajes`). Es otra temática, pero tiene exactamente los mismos pasos, ya resueltos.
> **Regla:** nunca copies números de otro grupo ni de este documento. Las tablas en blanco se llenan con **tus** mediciones.

## Dónde está el peso de la nota

La mayor parte de la nota está en **exponer el modelo por REST** (como en el EP3): que tu API funcione, sea segura, esté en contenedores y puedas mostrarla en vivo. Por eso los hitos 3, 4 y 5 son los más importantes.

| Parte | Hitos | Peso aproximado en la nota final |
|---|---|---|
| **Modelo expuesto por REST** (API, seguridad, contenedores, pruebas) | 2, 3, 4, 5 | **cerca de la mitad** |
| Demostración y preguntas sobre la API en la defensa | 8 | **30 %** (solo IE18 e IE22) |
| Documentación, CI/CD y costos (simplificados) | 6, 7 | el resto |

> No hace falta ser experto en programar: en el hito 3 la API viene **casi armada** y un ejemplo resuelto. Copia el patrón.

## Antes de empezar (una sola vez)

Necesitas **Docker Desktop** abierto (ícono de ballena quieto), **Python 3.13** y **Git**.

```powershell
docker --version
python --version
git --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Comprobación:** los tres primeros comandos muestran una versión y el prompt de PowerShell empieza con `(.venv)`.

---

## Hito 1 · Entender el caso (½ día)

**Qué hacer:** lee el caso ShopFast del enunciado y responde por escrito, con tus palabras, en `informe_plantilla.md` (sección 1.1):

1. ¿Cuál es el problema del negocio y cuál es la meta (conversión 2,3 % → 4 %, ticket US$ 85 → 120)?
2. ¿Quiénes son los stakeholders y qué necesita cada uno?
3. ¿Qué restricciones tiene el sistema (500 ms, 99 % de disponibilidad, US$ 200/mes)?

**Comprobación:** puedes explicar en 30 segundos para qué sirve el sistema y cómo sabrías si funciona.

---

## Hito 2 · Ejecutar y medir el modelo (½ día)

Los datos y el modelo **ya vienen listos**. Los datos son **sintéticos** (inventados): no son clientes reales.

**2a. Mira los datos.**

```powershell
python -c "import pandas as pd; print(pd.read_csv('datos/productos.csv').head()); print(pd.read_csv('datos/interacciones.csv').head())"
```

**2b. Entrena el modelo y mide.** `--factores` es la cantidad de "gustos ocultos" que el modelo aprende.

```powershell
python entrenamiento/entrenar.py --factores 8
```

**2c. Prueba con otros valores y completa la tabla** (anota lo que imprime el comando):

| Factores | RMSE (menor es mejor) | Precisión@10 (mayor es mejor) | Segundos |
|---|---|---|---|
| 3 | | | |
| 8 | | | |
| 30 | | | |

Deja el modelo con el valor que elijas y **justifica por qué** (una frase). Cuando termines, vuelve a entrenar con tu valor elegido.

**2d. Pide recomendaciones.**

```powershell
python -c "from app.modelo import Recomendador; import json; print(json.dumps(Recomendador.cargar().recomendar(5), indent=1, ensure_ascii=False)[:900])"
```

**2e. Comprueba que las pruebas del modelo pasan.**

```powershell
pytest pruebas/test_modelo.py -q
```

**Comprobación:** ves `10 passed`. Puedes explicar qué significan RMSE y Precisión@10 y por qué el modelo debe superar a "los más vendidos" (`precision_at_10_mas_vendidos` en `modelo/modelo.json`).

**Ojo:** estas métricas son **optimistas** (datos inventados, medidos sobre productos que ya existían). Dilo en tu informe.

**Evidencia:** la tabla de 2c y la captura de `10 passed`.

---

## Hito 3 · Construir la API (1 día)

Tu trabajo está en `app/api.py`: busca los `TODO`. **No empiezas de cero**: la estructura, un ayudante ya hecho (`consultar`) y la etapa 3 completa vienen resueltos para que copies el patrón. Avanza **por etapas**; después de cada una corre el verificador.

**Probar la API sin Docker** (más rápido para desarrollar):

```powershell
$env:API_KEY = "clave-de-prueba"; $env:BACKEND = "local"
uvicorn app.api:crear_app_desde_entorno --factory --port 8000 --reload
```

Abre <http://localhost:8000/docs>: ahí puedes probar tus rutas con el botón **Try it out**. En **otra** ventana de PowerShell corre el verificador:

```powershell
python verificar_contrato.py --url http://localhost:8000 --clave clave-de-prueba --hasta 1
```

**El contrato (lo que tu API debe cumplir):**

| Método y ruta | Qué hace | Protegida |
|---|---|---|
| `GET /salud` | Estado del servicio | No |
| `GET /v1/recomendaciones/{usuario_id}?n=10` | Top de productos del usuario. Usuario nuevo → los más vendidos | Sí |
| `GET /v1/productos/{producto_id}/similares?n=5` | Productos parecidos | Sí |
| `POST /v1/interacciones` | Registra una vista, carrito o compra | Sí |
| `GET /v1/metricas` | Contadores y latencia p50/p95/p99 | Sí |

Protegida = exige la cabecera `X-API-Key`. **Errores:** `401` sin clave o clave mala · `404` producto desconocido · `422` datos inválidos · `429` más de 100 solicitudes por minuto · `502` modelo caído sin respaldo.

| Etapa | Qué haces | Comando de comprobación |
|---|---|---|
| 1 | Salud: **ya está hecha**, léela como ejemplo | `--hasta 1` |
| 2 | Seguridad con clave de API (TODO 2a y 2b: unas 5 líneas) | `--hasta 2` |
| 3 | Recomendaciones por usuario: **ejemplo resuelto**, solo léela y pruébala | `--hasta 3` |
| 4 | Productos similares (TODO 4): copia la etapa 3 cambiando una línea | `--hasta 4` |
| 5 | Registrar interacciones (TODO 5: 3 líneas) | `--hasta 5` |
| 6 | Métricas (TODO 6) | `--hasta 6` |
| 7 | Límite de solicitudes, 429 (TODO 7, dentro de `autenticar`; las líneas están en el comentario) | `--hasta 7 --limite 100` |

> Cada `TODO` trae **las líneas casi escritas** en el comentario. Si una etapa no pasa, el verificador te dice cuál comprobación falla.

> En la etapa 7 el verificador manda más de 100 solicitudes. Si ya hiciste muchas pruebas en el último minuto, **espera 60 segundos** o reinicia la API.

**Comprobación:** el verificador termina con `24 de 24 comprobaciones correctas`.

**Evidencia:** captura del verificador y de `/docs`.

---

## Hito 4 · Contenedores, HTTPS y dashboard (1 día)

Aquí **no programas: configuras**. Completa los `TODO 4a, 4b y 4c` de `docker-compose.yml` y levanta todo.

```powershell
docker compose up --build
```

La primera vez demora varios minutos (descarga imágenes). Espera a ver `Application startup complete`. En **otra** ventana:

```powershell
docker compose ps
python verificar_contrato.py --url https://localhost:8443 --clave clave-de-prueba --limite 100
```

Abre <https://localhost:8443/docs> (el navegador avisará que el certificado no es de confianza: es **propio**; acepta continuar) y el dashboard en <http://localhost:8501>.

**Comprobación:** `docker compose ps` muestra 4 servicios `running` (el modelo `healthy`), el verificador pasa por **HTTPS** y el dashboard muestra recomendaciones.

**Si algo falla:** `docker compose logs api` (o `modelo`, `gateway`) muestra el error. Un error `502` en el gateway casi siempre es que `api` no arrancó.

**Qué reemplaza a qué en AWS** (para tu informe):

| En tu PC | En AWS |
|---|---|
| `gateway` con HTTPS | Application Load Balancer / API Gateway |
| `docker compose --scale` | Auto Scaling |
| `docker stats` | CloudWatch (CPU y memoria) |
| `docker compose logs` | CloudWatch Logs |
| Contenedor `modelo` (`/ping`, `/invocations`) | Endpoint de SageMaker |

**Evidencia:** captura de `docker compose ps`, del verificador por HTTPS y del dashboard.

---

## Hito 5 · Pruebas y rendimiento (1 día)

**5a. Pruebas automáticas.** En `pruebas/test_api.py` escribe **al menos 5 pruebas** nuevas (hay instrucciones adentro).

```powershell
pytest pruebas -q
```

**5b. Prueba de carga con Locust** (simula usuarios reales). Con el sistema levantado (`docker compose up -d`):

```powershell
locust -f pruebas/locustfile.py --host https://localhost:8443 --headless -u 20 -r 2 -t 1m --csv resultados/carga_1
```

Abre `resultados/carga_1_stats.csv`: busca las columnas **95%** (p95) y **Failure Count**.

**5c. Escala y compara** (repite 5b cambiando `carga_1` por `carga_2`):

```powershell
docker compose up -d --scale modelo=2 --scale api=2
docker stats --no-stream
```

| Réplicas (api / modelo) | Usuarios simultáneos | p95 (ms) | Errores | ¿Cumple 500 ms? |
|---|---|---|---|---|
| 1 / 1 | 20 | | | |
| 2 / 2 | 20 | | | |

Escribe 3 líneas: **qué mejoró, qué no, y qué optimizarías** (por ejemplo, más réplicas, menos factores, caché).

> Ojo: el límite de 100 solicitudes por minuto cuenta por cada réplica de la API. Si ves muchos `429` en la prueba de carga, sube `LIMITE_POR_MINUTO` en el compose **y explícalo** (la prueba mide capacidad, no el límite).

**Comprobación:** `pytest` en verde, la tabla completa y la conclusión escrita.

**Evidencia:** la tabla, `docker stats` y los CSV de `resultados/`.

---

## Hito 6 · CI/CD mínimo (½ día)

Es un archivo corto: completa los `TODO 6a–6d` de `.github/workflows/ci.yml` (cada uno trae el comando exacto en el comentario). Luego:

```powershell
git init
git add .
git commit -m "EFT ShopFast"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/TU_REPO.git
git push -u origin main
```

En GitHub abre la pestaña **Actions**.

**Comprobación:** ves el flujo `ci` con las etapas **build-y-test** y **deploy** en verde (✅). Si sale rojo (❌), abre el paso que falló: ahí está el error.

**Evidencia:** captura de Actions en verde y el archivo `ci.yml`.

---

## Hito 7 · Documentación, dimensionamiento y costos (1 día)

Completa `informe_plantilla.md` (es corto y trae la guía de cada apartado). Lo mínimo:

1. **Diagramas C4 niveles 1 y 2** (el nivel 3 es opcional, suma puntos extra). Puedes usar draw.io, Mermaid o PlantUML. Para el nivel 2 basta dibujar los 4 contenedores de tu `docker-compose.yml` y las flechas entre ellos.
2. **Arquitectura en una página** (resumen tipo arc42): contexto, bloques, qué pasa en una solicitud, despliegue y 3 decisiones. La plantilla ya tiene los títulos.
3. **Dimensionamiento:** con lo que viste en `docker stats`, ¿cuánta CPU y memoria necesita cada contenedor? ¿Cuántas réplicas para 2.100 solicitudes por hora en el pico?
4. **Costos en AWS (en papel):** usa <https://calculator.aws/> con **estos supuestos fijos** (así todos parten igual): 250.000 solicitudes al mes, 300 ms por solicitud, 1 GB de memoria. Calcula **la opción A (serverless: Lambda + API Gateway)** y compárala con la **opción B (2 servidores EC2 `t3.medium` encendidos todo el mes + balanceador)**.

   | Opción | Servicios | Costo mensual estimado | ¿Cumple el tope de US$ 200? |
   |---|---|---|---|
   | A (serverless) | | | |
   | B (servidores) | | | |

   Escribe 2 líneas: cuál eliges y por qué.
5. **AIaaS (SageMaker):** explica en 3 líneas cómo se desplegaría tu modelo ahí. Pista: tu contenedor `modelo` ya responde `/ping` e `/invocations`, que es lo que SageMaker exige.

**Comprobación:** alguien ajeno al grupo entiende tu arquitectura mirando solo los diagramas.

---

## Hito 8 · Preparar la defensa (1 día)

Presentación grupal de **5 minutos** con demo en vivo, y luego **10 minutos de preguntas individuales** (unos 3 por persona).

**La demo en vivo de tu API es lo más importante de la defensa** (ensáyala con cronómetro, 3 minutos):

1. `docker compose ps` con todo en marcha.
2. Pedir recomendaciones desde `/docs` o el dashboard, para un usuario conocido y para uno nuevo (que recibe los más vendidos).
3. Pedir productos similares y registrar una interacción.
4. Forzar un `401` (sin clave) para mostrar la seguridad.
5. Mostrar `/v1/metricas` o el dashboard con la latencia.
6. En los últimos 2 minutos: la tabla de rendimiento y el cálculo de costos.

**Cada integrante** presenta al menos una parte técnica que implementó y debe poder responder:

- ¿Por qué esta arquitectura y qué alternativa descartaron?
- ¿Cómo viaja una solicitud desde el cliente hasta el modelo y de vuelta? (gateway → api → modelo)
- ¿Cómo saben que cumple los 500 ms? Muéstrenlo.
- ¿Qué pasa si el modelo se cae?
- ¿Cuánto costaría en AWS y por qué esa opción?
- ¿Qué parte construiste tú y cómo se conecta con el resto?

---

## Lista final antes de entregar

- [ ] `docker compose up --build` funciona **desde cero** en otro computador del grupo
- [ ] El verificador pasa **24 de 24** por HTTPS
- [ ] `pytest pruebas -q` en verde (con tus 5 pruebas nuevas)
- [ ] Tabla de factores (Hito 2) y tabla de rendimiento (Hito 5) con **tus** números
- [ ] Pipeline en verde en GitHub Actions
- [ ] C4 (niveles 1 y 2), arquitectura en una página y costos de las dos opciones
- [ ] Informe con apartados 1.1 a 1.9 y referencias APA
- [ ] Cada integrante sabe explicar su parte
