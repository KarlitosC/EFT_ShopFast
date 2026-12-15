"""ShopFast. API REST de recomendaciones y métricas."""
from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore
import os
import secrets
import time
from collections import defaultdict, deque
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field


class Interaccion(BaseModel):
    """Cuerpo de POST /v1/interacciones (ya validado por pydantic: tipo solo puede ser vista, carrito o compra)."""
    usuario_id: int = Field(ge=1, examples=[12])
    producto_id: int = Field(ge=1, examples=[40])
    tipo: Literal["vista", "carrito", "compra"]


class BackendLocal:
    """Usa el modelo dentro del mismo proceso (para probar sin Docker)."""
    nombre = "local"

    def __init__(self):
        from app.modelo import Recomendador
        self.m = Recomendador.cargar()

    def invocar(self, entrada):
        return self.m.invocar(entrada)


class BackendHttp:
    """Llama al contenedor del modelo por red (asi funciona en Docker y asi funcionaria con SageMaker)."""
    nombre = "http"

    def __init__(self, url):
        self.url = url.rstrip("/")
        # Limitar también la espera por DNS. Una consulta que sigue en segundo
        # plano conserva su cupo hasta terminar, sin crear una cola sin límite.
        self.pool = ThreadPoolExecutor(max_workers=24)
        self.cupos = BoundedSemaphore(24)

    def invocar(self, entrada):
        if not self.cupos.acquire(blocking=False):
            raise TimeoutError("Modelo ocupado")
        try:
            tarea = self.pool.submit(self._solicitar, entrada)
        except Exception:
            self.cupos.release()
            raise
        tarea.add_done_callback(lambda _: self.cupos.release())
        return tarea.result(timeout=0.30)

    def _solicitar(self, entrada):
        import requests
        r = requests.post(f"{self.url}/invocations", json=entrada, timeout=(0.2, 0.3))
        if r.status_code == 404:
            raise KeyError(entrada)          # producto desconocido
        r.raise_for_status()
        return r.json()


def percentil(vals, p):
    """percentil([10, 20, 30, 40], 95) -> el valor bajo el cual queda el 95 % de las mediciones."""
    if not vals:
        return 0.0
    v = sorted(vals)
    return round(v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))], 1)


def crear_app(backend, api_key, limite_por_minuto=100):
    app = FastAPI(title="API de recomendaciones ShopFast", version="1.0.0",
                  description="Recomienda productos por usuario y busca productos similares.")
    # contadores en memoria (los usaras en las etapas 6 y 7)
    est = {"ok": 0, "e4": 0, "e5": 0, "lat": deque(maxlen=2000), "inter": deque(maxlen=1000), "ventanas": defaultdict(deque)}

    # respaldo en memoria (desafio opcional): se llena la primera vez que el modelo entrega "mas_vendidos"
    respaldo = {"mas_vendidos": []}
    est["fallbacks"] = 0
    try:   # intento de precarga al arrancar (usuario inexistente => el modelo responde con los mas vendidos)
        respaldo["mas_vendidos"] = backend.invocar({"usuario_id": 10**9, "n": 50}).get("recomendaciones", [])
    except Exception:  # noqa: BLE001  (si el modelo aun no esta listo, se llena despues)
        pass

    # ================= AYUDANTE YA HECHO: lo usan las etapas 3 y 4 (no lo modifiques) =================
    def consultar(entrada: dict):
        """Le pregunta al modelo, mide cuanto demora y cuenta el resultado.
        - Producto desconocido -> responde 404.      - Modelo caido o lento -> responde 502."""
        t0 = time.perf_counter()
        try:
            res = backend.invocar(entrada)
        except KeyError:
            est["e4"] += 1
            raise HTTPException(404, "Producto desconocido.")
        except Exception:  # noqa: BLE001
            est["e5"] += 1
            raise HTTPException(502, "El modelo no respondio.")
        ms = (time.perf_counter() - t0) * 1000
        est["lat"].append(ms)
        est["ok"] += 1
        return {**res, "latencia_ms": round(ms, 1)}

    # ================= ETAPA 1: salud y documentacion (YA HECHA: leela como ejemplo) =================
    @app.get("/salud", tags=["operacion"])
    def salud():
        return {"estado": "ok", "backend": backend.nombre}

    # ================= ETAPA 2: seguridad (clave de API)  -> TU TRABAJO =================
    cabecera = APIKeyHeader(name="X-API-Key", auto_error=False)

    def autenticar(token: str | None = Depends(cabecera)):
        """Se ejecuta ANTES de cada ruta protegida (dependencies=[Depends(autenticar)]).
        1) Valida la cabecera X-API-Key (401).  2) Aplica el limite de solicitudes por minuto (429)."""
        clave = token or ""
        # compare_digest compara en tiempo constante (evita ataques por tiempo de respuesta)
        if not clave or not secrets.compare_digest(clave.encode(), api_key.encode()):
            est["e4"] += 1
            raise HTTPException(401, "Falta la clave X-API-Key o es incorrecta.")
        # Etapa 7: ventana deslizante de 60 s por clave
        v = est["ventanas"][clave]
        ahora = time.time()
        while v and ahora - v[0] > 60:
            v.popleft()
        if len(v) >= limite_por_minuto:
            est["e4"] += 1
            raise HTTPException(429, "Demasiadas solicitudes.")
        v.append(ahora)

    # ================= ETAPA 3: recomendaciones por usuario (EJEMPLO RESUELTO: copialo para la etapa 4) =================
    @app.get("/v1/recomendaciones/{usuario_id}", tags=["recomendaciones"], dependencies=[Depends(autenticar)],
             summary="Top de productos para un usuario (usuario nuevo = mas vendidos)")
    def recomendaciones(usuario_id: int, n: int = Query(10, ge=1, le=50)):
        inicio = time.perf_counter()
        try:
            res = consultar({"usuario_id": usuario_id, "n": n})
        except HTTPException as e:
            # DESAFIO OPCIONAL: si el modelo no responde (502) devolvemos los mas vendidos guardados en memoria
            if e.status_code == 502 and respaldo["mas_vendidos"]:
                est["fallbacks"] += 1
                # El fallo interno fue recuperado y el cliente recibe HTTP 200.
                est["e5"] -= 1
                est["ok"] += 1
                est["lat"].append((time.perf_counter() - inicio) * 1000)
                return {"usuario_id": usuario_id, "origen": "respaldo", "latencia_ms": round((time.perf_counter() - inicio) * 1000, 2),
                        "recomendaciones": respaldo["mas_vendidos"][:n]}
            raise
        if res.get("origen") == "mas_vendidos" and len(res["recomendaciones"]) >= len(respaldo["mas_vendidos"]):
            respaldo["mas_vendidos"] = res["recomendaciones"]
        return res

    # ================= ETAPA 4: productos similares =================
    @app.get("/v1/productos/{producto_id}/similares", tags=["recomendaciones"], dependencies=[Depends(autenticar)],
             summary="Productos parecidos a uno dado (404 si no existe)")
    def similares(producto_id: int, n: int = Query(5, ge=1, le=50)):
        return consultar({"producto_id": producto_id, "n": n})

    # ================= ETAPA 5: interacciones =================
    @app.post("/v1/interacciones", status_code=201, tags=["interacciones"], dependencies=[Depends(autenticar)],
              summary="Registra una vista, carrito o compra")
    def registrar(i: Interaccion):
        est["inter"].append(i.model_dump())
        return {"registrada": True, "total_guardadas": len(est["inter"])}

    # ================= ETAPA 6: metricas =================
    @app.get("/v1/metricas", tags=["operacion"], dependencies=[Depends(autenticar)],
             summary="Contadores y latencia p50/p95/p99")
    def metricas():
        lat = list(est["lat"])
        total = est["ok"] + est["e4"] + est["e5"]
        return {"solicitudes_ok": est["ok"], "errores_4xx": est["e4"], "errores_5xx": est["e5"],
                "tasa_error": (est["e4"] + est["e5"]) / total if total > 0 else 0.0,
                "interacciones_guardadas": len(est["inter"]),
                "respaldos_usados": est["fallbacks"],
                "latencia_ms": {"p50": percentil(lat, 50), "p95": percentil(lat, 95), "p99": percentil(lat, 99)}}

    return app


def crear_app_desde_entorno():
    """Lee la configuracion de variables de entorno (asi se configura en Docker, sin tocar el codigo)."""
    b = os.getenv("BACKEND", "local")
    backend = BackendHttp(os.environ["MODELO_URL"]) if b == "http" else BackendLocal()
    return crear_app(backend, os.environ["API_KEY"], int(os.getenv("LIMITE_POR_MINUTO", "100")))
