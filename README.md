# ShopFast - Sistema de Recomendación de Productos

## Evaluación Final Transversal 
**Asignatura:** Arquitectura de Sistemas IA  
**Institución:** Duoc UC  
**Sección:** 001D  
**Equipo:** 8  
**Profesor:** Gonzalo Eduardo Perez Correa  

### Integrantes

- Carlos Navarrete
- Agustin Fernandez

## 1. Descripción del proyecto

ShopFast es una tienda de comercio electrónico especializada en productos tecnológicos que busca mejorar la experiencia de compra de sus clientes mediante recomendaciones personalizadas.

El proyecto consiste en implementar una arquitectura de inteligencia artificial basada en filtrado colaborativo mediante SVD, exponiendo sus funcionalidades a través de una API REST y utilizando contenedores Docker para facilitar su ejecución, integración y escalabilidad.

Los objetivos comerciales son aumentar la tasa de conversión del 2,3 % al 4 % y el ticket promedio de 85 USD a 120 USD.

## 2. Arquitectura del sistema

El sistema está compuesto por cuatro servicios principales.

| Servicio | Tecnología | Función |
|---|---|---|
| Modelo | Python, NumPy y SVD | Generación de recomendaciones |
| API | FastAPI | Comunicación, autenticación y gestión de solicitudes |
| Gateway | Nginx | HTTPS y distribución de solicitudes |
| Dashboard | Streamlit | Visualización de recomendaciones y métricas |

Los servicios se encuentran integrados mediante Docker Compose y se comunican a través de una red interna.

## 3. Dataset y modelo

El proyecto utiliza datos sintéticos proporcionados para la evaluación.

| Característica | Cantidad |
|---|---:|
| Usuarios | 5.000 |
| Productos | 500 |
| Interacciones | 150.000 |

Se realizaron experimentos con tres configuraciones del modelo SVD.

| Factores | RMSE | Precisión@10 | Tiempo |
|---:|---:|---:|---:|
| 3 | 0,913 | 8,02 % | 3,7 s |
| 8 | 0,906 | 7,39 % | 3,5 s |
| 30 | 0,963 | 3,99 % | 6,5 s |

Se seleccionó el modelo de 3 factores debido a que obtuvo la mayor Precisión@10, superando el 5,43 % alcanzado por el método de recomendación basado en popularidad.

Las métricas corresponden a datos sintéticos y deben interpretarse considerando las limitaciones de la evaluación experimental.

## 4. Requisitos de instalación

- Docker Desktop.
- Docker Compose.
- Python 3.13 para entrenamiento y pruebas locales.
- Git.

## 5. Ejecución del proyecto

Clonar el repositorio.

```bash
git clone https://github.com/KarlitosC/EFT_ShopFast.git
cd EFT_ShopFast
```

Iniciar Docker Desktop y ejecutar el siguiente comando.

```bash
docker compose up --build -d
```

Comprobar el estado de los contenedores.

```bash
docker compose ps
```

### Acceso a los servicios

| Servicio | Dirección |
|---|---|
| Dashboard | http://localhost:8501 |
| Documentación Swagger | https://localhost:8443/docs |
| Estado de la API | https://localhost:8443/salud |

El entorno local utiliza un certificado HTTPS autofirmado.

Para detener los servicios:

```bash
docker compose down
```

## 6. Endpoints de la API

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/salud` | Consulta el estado del servicio |
| GET | `/v1/recomendaciones/{usuario_id}` | Obtiene recomendaciones personalizadas |
| GET | `/v1/productos/{producto_id}/similares` | Obtiene productos similares |
| POST | `/v1/interacciones` | Registra vistas, carritos y compras |
| GET | `/v1/metricas` | Consulta métricas de funcionamiento |

Los endpoints protegidos requieren autenticación mediante la cabecera X-API-Key.

La clave predeterminada para las pruebas locales es `clave-de-prueba`. Para otros entornos debe configurarse una clave propia mediante variables de entorno.

## 7. Seguridad y confiabilidad

Se implementaron las siguientes medidas:

- Autenticación mediante API Key.
- Comunicación HTTPS mediante Nginx.
- Límite de 100 solicitudes por minuto por clave y réplica.
- Validación de datos de entrada.
- Manejo de errores HTTP.
- Monitoreo de latencia y solicitudes.
- Recomendaciones por popularidad para usuarios nuevos.
- Mecanismo de respaldo ante la caída del modelo.

La optimización del mecanismo de respaldo permitió reducir la latencia interna observada de aproximadamente 4.007 ms a 300,32 ms durante la prueba de caída del modelo.

## 8. Pruebas automatizadas

Para preparar el entorno de pruebas en Windows mediante PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Ejecutar las pruebas automatizadas:

```powershell
.\.venv\Scripts\python.exe -m pytest pruebas -q
```

Ejecutar el verificador de contrato con los contenedores activos:

```powershell
.\.venv\Scripts\python.exe verificar_contrato.py --url https://localhost:8443 --clave clave-de-prueba --limite 100
```

### Resultados obtenidos

| Prueba | Resultado |
|---|---:|
| Pruebas automatizadas | 27/27 |
| Verificación del contrato HTTPS | 24/24 |

## 9. Rendimiento y escalabilidad

Se realizaron pruebas de carga mediante Locust con 20 usuarios simultáneos durante 60 segundos por configuración.

| Métrica | Una réplica | Dos réplicas |
|---|---:|---:|
| Solicitudes registradas | 1.725 | 1.744 |
| Solicitudes por segundo | 29,49 | 29,39 |
| Latencia promedio | 20,91 ms | 20,72 ms |
| Latencia p50 | 15 ms | 14 ms |
| Latencia p95 | 50 ms | 51 ms |
| Latencia p99 | 67 ms | 78 ms |
| Tasa de errores | 0 % | 0 % |

Ambas configuraciones cumplieron el requisito de latencia p95 inferior a 500 ms.

Durante estas pruebas se aumentó temporalmente el límite de solicitudes para evaluar la capacidad del sistema. Posteriormente se restauró su configuración original.

También se comprobó la continuidad del servicio después de detener una réplica de la API.

Los resultados experimentales se encuentran en la carpeta `resultados/`.

## 10. Integración y despliegue continuo

Se implementó un pipeline mediante GitHub Actions que se ejecuta automáticamente con cada push al repositorio.

El flujo contempla las siguientes etapas:

1. Instalación de dependencias.
2. Ejecución de pruebas automatizadas.
3. Construcción de imágenes Docker.
4. Despliegue temporal mediante Docker Compose.
5. Verificación del contrato mediante HTTPS.
6. Finalización del entorno de pruebas.

[Consultar ejecuciones de GitHub Actions](https://github.com/KarlitosC/EFT_ShopFast/actions)

## 11. Estimación de costos AWS

Se evaluaron dos alternativas de infraestructura mediante AWS Pricing Calculator, considerando 250.000 solicitudes mensuales, 300 ms de duración y 1 GB de memoria para la alternativa serverless.

| Alternativa | Costo mensual | Costo anual |
|---|---:|---:|
| AWS Lambda + API Gateway | US$ 2,18 | US$ 26,16 |
| EC2 + EBS + Application Load Balancer | US$ 80,39 | US$ 964,68 |

Ambas alternativas se encuentran bajo el presupuesto establecido de 200 USD mensuales para los componentes cotizados.

Se seleccionó la alternativa serverless por su menor costo estimado y su capacidad de escalamiento según la demanda.

El proyecto fue ejecutado mediante Docker local, siguiendo las instrucciones de la guía de evaluación. Los costos AWS corresponden a una estimación de infraestructura.

## 12. Estructura del repositorio

| Directorio o archivo | Contenido |
|---|---|
| `app/` | API y lógica del recomendador |
| `dashboard/` | Interfaz de visualización |
| `datos/` | Dataset de entrenamiento |
| `entrenamiento/` | Scripts de generación y entrenamiento |
| `gateway/` | Configuración de Nginx y HTTPS |
| `modelo/` | Modelo entrenado y catálogo |
| `pruebas/` | Pruebas automatizadas y de carga |
| `resultados/` | Resultados experimentales |
| `.github/workflows/` | Automatización CI/CD |
| `docker-compose.yml` | Orquestación de servicios |
| `requirements.txt` | Dependencias del proyecto |
| `verificar_contrato.py` | Verificación funcional de la API |

## 13. Documentación

El informe técnico y la presentación se entregan por separado mediante la plataforma académica. El informe contiene los diagramas C4, la documentación arquitectónica, las decisiones técnicas, las evidencias de funcionamiento y el análisis de resultados.
