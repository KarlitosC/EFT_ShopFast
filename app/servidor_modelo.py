"""Servidor del modelo con el contrato de SageMaker: GET /ping y POST /invocations en el puerto 8080.
Entrada JSON: {"usuario_id": 12, "n": 10}  o  {"producto_id": 40, "n": 5}.  No lo modifiques: forma parte del contrato."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, model_validator

from app.modelo import Recomendador

_modelo = None


def modelo():
    global _modelo
    if _modelo is None:
        _modelo = Recomendador.cargar()
    return _modelo


@asynccontextmanager
async def vida(_):
    modelo()  # carga al arrancar
    yield


app = FastAPI(title="Modelo de recomendacion", docs_url=None, redoc_url=None, lifespan=vida)


class Entrada(BaseModel):
    usuario_id: int | None = Field(default=None, ge=1)
    producto_id: int | None = Field(default=None, ge=1)
    n: int = Field(default=10, ge=1, le=50)

    @model_validator(mode="after")
    def uno_de_los_dos(self):
        if (self.usuario_id is None) == (self.producto_id is None):
            raise ValueError("Envia usuario_id o producto_id (solo uno).")
        return self


@app.get("/ping")
def ping():
    modelo()
    return {"estado": "ok"}


@app.post("/invocations")
def invocar(e: Entrada):
    try:
        return JSONResponse(modelo().invocar(e.model_dump(exclude_none=True)))
    except KeyError:
        raise HTTPException(404, "Producto desconocido.")
