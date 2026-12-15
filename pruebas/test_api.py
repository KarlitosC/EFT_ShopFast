"""Tus pruebas de la API (Hito 5).  pytest pruebas -q
Ya hay 2 de ejemplo. Escribe AL MENOS 5 mas (una por cada cosa que tu API promete):
  - sin clave da 401              - n=3 devuelve 3 productos         - producto inexistente da 404
  - interaccion invalida da 422   - usuario nuevo recibe los mas vendidos
Copia el patron de las de ejemplo; cada nombre de funcion debe decir que caso cubre."""
import pytest
from fastapi.testclient import TestClient

from app.api import BackendLocal, crear_app

H = {"X-API-Key": "k"}


@pytest.fixture(scope="module")
def c():
    return TestClient(crear_app(BackendLocal(), "k", limite_por_minuto=1000))


def test_salud_responde_sin_clave(c):
    assert c.get("/salud").status_code == 200


def test_recomendaciones_devuelve_10_productos(c):
    j = c.get("/v1/recomendaciones/10", headers=H).json()
    assert len(j["recomendaciones"]) == 10


def test_sin_clave_da_401(c):
    assert c.get("/v1/recomendaciones/10").status_code == 401


def test_clave_incorrecta_da_401(c):
    assert c.get("/v1/recomendaciones/10", headers={"X-API-Key": "mala"}).status_code == 401


def test_n_igual_3_devuelve_3_productos(c):
    j = c.get("/v1/recomendaciones/10?n=3", headers=H).json()
    assert len(j["recomendaciones"]) == 3


def test_n_fuera_de_rango_da_422(c):
    assert c.get("/v1/recomendaciones/10?n=0", headers=H).status_code == 422


def test_usuario_nuevo_recibe_los_mas_vendidos(c):
    j = c.get("/v1/recomendaciones/888888", headers=H).json()
    assert j["origen"] == "mas_vendidos" and len(j["recomendaciones"]) == 10


def test_similares_devuelve_5_productos(c):
    j = c.get("/v1/productos/40/similares", headers=H).json()
    assert len(j["similares"]) == 5


def test_producto_inexistente_da_404(c):
    assert c.get("/v1/productos/99999/similares", headers=H).status_code == 404


def test_interaccion_valida_da_201(c):
    r = c.post("/v1/interacciones", json={"usuario_id": 1, "producto_id": 2, "tipo": "compra"}, headers=H)
    assert r.status_code == 201 and r.json()["registrada"] is True


def test_interaccion_con_tipo_invalido_da_422(c):
    r = c.post("/v1/interacciones", json={"usuario_id": 1, "producto_id": 2, "tipo": "regalo"}, headers=H)
    assert r.status_code == 422


def test_metricas_trae_percentiles(c):
    c.get("/v1/recomendaciones/10", headers=H)
    j = c.get("/v1/metricas", headers=H).json()
    assert set(j["latencia_ms"]) == {"p50", "p95", "p99"} and j["solicitudes_ok"] >= 1


def test_limite_por_minuto_da_429():
    app = TestClient(crear_app(BackendLocal(), "k", limite_por_minuto=3))
    codigos = [app.get("/v1/recomendaciones/10", headers=H).status_code for _ in range(5)]
    assert codigos[:3] == [200, 200, 200] and 429 in codigos[3:]


class ModeloCaido:
    """Backend de mentira que siempre falla: simula que el contenedor del modelo se cayo."""
    nombre = "caido"

    def __init__(self, antes=None):
        self.antes, self.vivo = antes, True

    def invocar(self, entrada):
        if self.vivo and self.antes:
            return self.antes.invocar(entrada)
        raise ConnectionError("modelo caido")


def test_modelo_caido_usa_respaldo_de_mas_vendidos():
    b = ModeloCaido(BackendLocal())
    app = TestClient(crear_app(b, "k", limite_por_minuto=1000))   # precarga el respaldo mientras el modelo vive
    b.vivo = False
    j = app.get("/v1/recomendaciones/10", headers=H).json()
    assert j["origen"] == "respaldo" and len(j["recomendaciones"]) == 10


def test_modelo_caido_sin_respaldo_da_502():
    app = TestClient(crear_app(ModeloCaido(), "k", limite_por_minuto=1000))
    assert app.get("/v1/recomendaciones/10", headers=H).status_code == 502


def test_swagger_permite_autorizar(c):
    esquema = c.get("/openapi.json").json()
    assert esquema["components"]["securitySchemes"]["APIKeyHeader"]["name"] == "X-API-Key"
    assert esquema["paths"]["/v1/metricas"]["get"]["security"]
    assert not esquema["paths"]["/salud"]["get"].get("security")


def test_respaldo_conserva_lista_y_mide_espera():
    import time
    b = ModeloCaido(BackendLocal())
    cliente = TestClient(crear_app(b, "k"))
    assert len(cliente.get("/v1/recomendaciones/888888?n=3", headers=H).json()["recomendaciones"]) == 3

    def caida(entrada):
        time.sleep(0.01)
        raise ConnectionError()

    b.invocar = caida
    j = cliente.get("/v1/recomendaciones/10?n=10", headers=H).json()
    assert j["origen"] == "respaldo"
    assert len(j["recomendaciones"]) == 10
    assert j["latencia_ms"] > 0
