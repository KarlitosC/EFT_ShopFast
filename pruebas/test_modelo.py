"""Pruebas del MODELO (vienen listas). Cada nombre dice que caso cubre.   pytest pruebas/test_modelo.py"""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.modelo import Recomendador
from app.servidor_modelo import app as app_modelo


@pytest.fixture(scope="module")
def modelo():
    return Recomendador.cargar()


def test_recomienda_10_productos_distintos(modelo):
    r = modelo.recomendar(5)["recomendaciones"]
    assert len(r) == 10 and len({p["producto_id"] for p in r}) == 10


def test_no_recomienda_lo_que_el_usuario_ya_vio(modelo):
    vistos = {j + 1 for j in modelo.vistos[4].nonzero()[0]}
    assert not vistos & {p["producto_id"] for p in modelo.recomendar(5)["recomendaciones"]}


def test_usuario_nuevo_recibe_los_mas_vendidos(modelo):
    r = modelo.recomendar(999999)
    assert r["origen"] == "mas_vendidos" and len(r["recomendaciones"]) == 10


def test_similares_no_incluye_el_mismo_producto(modelo):
    assert 40 not in [p["producto_id"] for p in modelo.similares(40)["similares"]]


def test_producto_inexistente_da_error(modelo):
    with pytest.raises(KeyError):
        modelo.similares(99999)


def test_cada_recomendacion_trae_motivo_y_precio(modelo):
    assert all(p["motivo"] and p["precio_usd"] > 0 for p in modelo.recomendar(7)["recomendaciones"])


def test_el_modelo_supera_al_mas_vendidos():
    m = json.loads((Path(__file__).resolve().parent.parent / "modelo/modelo.json").read_text(encoding="utf-8"))
    assert m["precision_at_10"] > m["precision_at_10_mas_vendidos"] and m["rmse"] < m["rmse_solo_promedio_usuario"]


# --- servidor del modelo (contrato SageMaker) ---
def test_ping_responde_ok():
    with TestClient(app_modelo) as c:
        assert c.get("/ping").status_code == 200


def test_invocations_usuario_y_producto():
    with TestClient(app_modelo) as c:
        assert c.post("/invocations", json={"usuario_id": 3, "n": 4}).json()["recomendaciones"].__len__() == 4
        assert len(c.post("/invocations", json={"producto_id": 3, "n": 2}).json()["similares"]) == 2


def test_invocations_rechaza_entradas_invalidas():
    with TestClient(app_modelo) as c:
        assert c.post("/invocations", json={}).status_code == 422
        assert c.post("/invocations", json={"usuario_id": 1, "producto_id": 2}).status_code == 422
        assert c.post("/invocations", json={"producto_id": 99999}).status_code == 404
