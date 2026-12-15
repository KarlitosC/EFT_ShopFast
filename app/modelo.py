"""Recomendador de ShopFast. Carga el modelo entrenado (modelo/modelo.npz) y responde dos preguntas:
  - recomendar(usuario_id): "Recomendado para ti" (productos que el usuario aun no ha visto)
  - similares(producto_id): "Tambien te puede interesar" (productos parecidos a uno dado)
Si el usuario es nuevo (no esta en el modelo) devuelve los productos mas vendidos: es el 'fallback' del caso."""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd


class Recomendador:
    def __init__(self, npz, productos: pd.DataFrame):
        self.mu, self.uf, self.vt = npz["mu"], npz["uf"], npz["vt"]
        self.vistos, self.mas_vendidos = npz["vistos"], npz["mas_vendidos"]
        self.prod = productos.set_index("producto_id")
        self.n_usuarios, self.n_productos = self.uf.shape[0], self.vt.shape[1]
        v = self.vt.T                                   # un vector por producto
        self.v_norm = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)

    @classmethod
    def cargar(cls, carpeta=None, datos=None):
        carpeta = Path(carpeta or os.getenv("MODEL_DIR") or Path(__file__).resolve().parent.parent / "modelo")
        datos = Path(datos or os.getenv("DATOS_DIR") or (carpeta / "productos.csv" if (carpeta / "productos.csv").exists()
                     else Path(__file__).resolve().parent.parent / "datos"))
        csv = datos if datos.suffix == ".csv" else datos / "productos.csv"
        return cls(np.load(carpeta / "modelo.npz"), pd.read_csv(csv))

    def _ficha(self, pid: int, puntaje: float, motivo: str) -> dict:
        f = self.prod.loc[pid]
        return {"producto_id": int(pid), "nombre": f.nombre, "categoria": f.categoria,
                "precio_usd": float(f.precio_usd), "puntaje": round(float(puntaje), 3), "motivo": motivo}

    def recomendar(self, usuario_id: int, n: int = 10) -> dict:
        if not 1 <= usuario_id <= self.n_usuarios:
            top = [self._ficha(int(p), 0.0, "Uno de los mas vendidos") for p in self.mas_vendidos[:n]]
            return {"usuario_id": usuario_id, "origen": "mas_vendidos", "recomendaciones": top}
        i = usuario_id - 1
        pred = np.clip(self.mu[i] + self.uf[i] @ self.vt, 1, 5)
        pred[self.vistos[i]] = -np.inf                  # no recomendar lo que ya vio
        idx = np.argsort(-pred)[:n]
        favorita = self.prod.loc[[j + 1 for j in np.where(self.vistos[i])[0]], "categoria"].value_counts()
        pref = favorita.index[0] if len(favorita) else "tus compras"
        top = []
        for j in idx:
            cat = self.prod.loc[j + 1, "categoria"]
            motivo = f"Te gustan los productos de {pref}" if cat == pref else "Le gusto a usuarios con gustos parecidos a los tuyos"
            top.append(self._ficha(j + 1, pred[j], motivo))
        return {"usuario_id": usuario_id, "origen": "modelo", "recomendaciones": top}

    def similares(self, producto_id: int, n: int = 5) -> dict:
        if producto_id not in self.prod.index:
            raise KeyError(producto_id)
        s = self.v_norm @ self.v_norm[producto_id - 1]
        s[producto_id - 1] = -np.inf
        idx = np.argsort(-s)[:n]
        return {"producto_id": producto_id, "origen": "modelo",
                "similares": [self._ficha(j + 1, s[j], "Parecido al producto que estas viendo") for j in idx]}

    def invocar(self, entrada: dict) -> dict:
        """Entrada del contrato SageMaker: {"usuario_id": 12, "n": 10}  o  {"producto_id": 40, "n": 5}"""
        n = int(entrada.get("n", 10))
        if "producto_id" in entrada:
            return self.similares(int(entrada["producto_id"]), n)
        return self.recomendar(int(entrada["usuario_id"]), n)
