"""Entrena el recomendador (SVD, filtrado colaborativo) y lo mide.   python entrenamiento/entrenar.py [--factores 20]
Guarda modelo/modelo.npz y modelo/modelo.json (con las metricas)."""
import argparse
import json
import shutil
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse.linalg import svds

RAIZ = Path(__file__).resolve().parent.parent


def matriz(df, n_u, n_p):
    m = np.full((n_u, n_p), np.nan)
    m[df.usuario_id - 1, df.producto_id - 1] = df.rating
    return m


def entrenar_svd(m, factores, iteraciones=15):
    """Centra por usuario (resta su promedio) y factoriza con SVD. Lo desconocido se rellena con 0 al inicio y
    despues con lo que el propio modelo predice (varias vueltas): asi el SVD aprende de los datos que si existen."""
    mu = np.nanmean(m, axis=1)
    mu = np.where(np.isnan(mu), np.nanmean(m), mu)
    conocido = ~np.isnan(m)
    c = np.where(conocido, m - mu[:, None], 0.0)
    rel = c.copy()
    for _ in range(iteraciones):
        u, s, vt = svds(rel, k=factores)
        rel = np.where(conocido, c, (u * s) @ vt)
    return mu, u * s, vt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--factores", type=int, default=8)
    a = ap.parse_args()
    prods = pd.read_csv(RAIZ / "datos/productos.csv")
    inter = pd.read_csv(RAIZ / "datos/interacciones.csv")
    n_u, n_p = int(inter.usuario_id.max()), len(prods)
    # --- evaluacion: se esconde un 20 % de las interacciones y se ve si el modelo las predice
    test = inter.sample(frac=0.2, random_state=1)
    train = inter.drop(test.index)
    t0 = time.time()
    mu, uf, vt = entrenar_svd(matriz(train, n_u, n_p), a.factores)
    pred = np.clip(mu[:, None] + uf @ vt, 1, 5)
    rmse = float(np.sqrt(np.mean((pred[test.usuario_id - 1, test.producto_id - 1] - test.rating) ** 2)))
    base_rmse = float(np.sqrt(np.mean((mu[test.usuario_id - 1] - test.rating) ** 2)))
    # Precision@10: de los 10 recomendados (sin repetir lo que el usuario ya vio), cuantos le gustaron (rating>=4) en el test
    vistos = matriz(train, n_u, n_p)
    puntaje = np.where(np.isnan(vistos), pred, -np.inf)
    top = np.argsort(-puntaje, axis=1)[:, :10]
    ventas = train[train.rating >= 4].producto_id.value_counts()
    top_ventas = np.array([p - 1 for p in ventas.index[:10]])
    gusta = test[test.rating >= 4]
    por_user = gusta.groupby("usuario_id").producto_id.apply(lambda s: set(s - 1))
    p10 = np.mean([len(set(top[u - 1]) & s) / 10 for u, s in por_user.items()])
    p10_base = np.mean([len(set(top_ventas) - set(np.where(~np.isnan(vistos[u - 1]))[0]) & s) / 10 for u, s in por_user.items()])
    # --- modelo final: con todos los datos
    mu, uf, vt = entrenar_svd(matriz(inter, n_u, n_p), a.factores)
    (RAIZ / "modelo").mkdir(exist_ok=True)
    shutil.copy(RAIZ / "datos/productos.csv", RAIZ / "modelo/productos.csv")  # el catalogo viaja junto al modelo
    np.savez_compressed(RAIZ / "modelo/modelo.npz", mu=mu, uf=uf.astype(np.float32), vt=vt.astype(np.float32),
                        vistos=~np.isnan(matriz(inter, n_u, n_p)),
                        mas_vendidos=inter[inter.rating >= 4].producto_id.value_counts().index.to_numpy())
    info = {"factores": a.factores, "interacciones": len(inter), "usuarios": n_u, "productos": n_p,
            "rmse": round(rmse, 3), "rmse_solo_promedio_usuario": round(base_rmse, 3),
            "precision_at_10": round(float(p10), 4), "precision_at_10_mas_vendidos": round(float(p10_base), 4),
            "segundos_entrenamiento": round(time.time() - t0, 1),
            "nota": "Metricas optimistas: datos sinteticos y evaluacion sobre productos ya existentes."}
    (RAIZ / "modelo/modelo.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(info, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
