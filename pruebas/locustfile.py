"""Prueba de carga.  locust -f pruebas/locustfile.py --host https://localhost:8443 --headless -u 20 -r 2 -t 1m --csv resultados/carga"""
import os
import random

from locust import HttpUser, between, task

CLAVE = {"X-API-Key": os.getenv("API_KEY", "clave-de-prueba")}


class Cliente(HttpUser):
    wait_time = between(0.2, 1)

    def on_start(self):
        self.client.verify = False  # certificado autofirmado

    @task(6)
    def home(self):
        self.client.get(f"/v1/recomendaciones/{random.randint(1, 5000)}", headers=CLAVE, name="GET /v1/recomendaciones/{id}")

    @task(3)
    def producto(self):
        self.client.get(f"/v1/productos/{random.randint(1, 500)}/similares", headers=CLAVE, name="GET /v1/productos/{id}/similares")

    @task(1)
    def clic(self):
        self.client.post("/v1/interacciones", json={"usuario_id": random.randint(1, 5000), "producto_id": random.randint(1, 500),
                                                    "tipo": "vista"}, headers=CLAVE, name="POST /v1/interacciones")
