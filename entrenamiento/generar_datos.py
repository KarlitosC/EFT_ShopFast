"""Genera datos SINTETICOS de ShopFast (no son datos reales).  python entrenamiento/generar_datos.py
Crea datos/productos.csv y datos/interacciones.csv. Es reproducible: la misma semilla da los mismos datos."""
from pathlib import Path

import numpy as np
import pandas as pd

SEMILLA, N_USUARIOS, N_PRODUCTOS, N_INTER, K = 7, 5000, 500, 150_000, 6
CATEGORIAS = {"Celulares": (150, 900), "Laptops": (400, 2200), "Audio": (20, 350), "Gaming": (30, 600),
              "Accesorios": (5, 80), "Hogar inteligente": (15, 250), "Camaras": (60, 1200), "Monitores": (90, 800)}
MARCAS = ["Nova", "Zenit", "Kora", "Altra", "Pixel", "Orbis", "Vexa", "Lumen"]
DIR = Path(__file__).resolve().parent.parent / "datos"


def main():
    rng = np.random.default_rng(SEMILLA)
    cats = list(CATEGORIAS)
    prod_cat = rng.integers(0, len(cats), N_PRODUCTOS)
    # gusto latente: cada categoria tiene un "centro" y cada producto se acerca a su categoria
    centros = rng.normal(0, 1, (len(cats), K))
    v = centros[prod_cat] + rng.normal(0, 0.5, (N_PRODUCTOS, K))
    u = rng.normal(0, 1, (N_USUARIOS, K))
    pop = rng.pareto(1.5, N_PRODUCTOS) + 1                      # popularidad: pocos productos concentran las compras
    pop /= pop.sum()
    prods = pd.DataFrame({
        "producto_id": np.arange(1, N_PRODUCTOS + 1),
        "nombre": [f"{rng.choice(MARCAS)} {cats[c]} {i + 1:03d}" for i, c in enumerate(prod_cat)],
        "categoria": [cats[c] for c in prod_cat],
        "precio_usd": [round(float(rng.uniform(*CATEGORIAS[cats[c]])), 2) for c in prod_cat]})
    # interacciones: un usuario interactua mas con lo popular y con lo que le gusta
    afin = u @ v.T / np.sqrt(K)
    p = np.exp(0.8 * afin) * pop[None, :]
    p /= p.sum()
    celdas = rng.choice(N_USUARIOS * N_PRODUCTOS, size=N_INTER, replace=False, p=p.ravel())
    uu, vv = celdas // N_PRODUCTOS, celdas % N_PRODUCTOS
    rating = np.clip(np.rint(3.2 + 0.9 * afin[uu, vv] + rng.normal(0, 0.7, N_INTER)), 1, 5).astype(int)
    tipo = np.where(rating >= 4, rng.choice(["compra", "carrito"], N_INTER, p=[0.6, 0.4]), "vista")
    inter = pd.DataFrame({"usuario_id": uu + 1, "producto_id": vv + 1, "tipo": tipo, "rating": rating,
                          "fecha": pd.to_datetime("2025-01-01") + pd.to_timedelta(rng.integers(0, 365 * 24 * 60, N_INTER), unit="m")})
    DIR.mkdir(exist_ok=True)
    prods.to_csv(DIR / "productos.csv", index=False)
    inter.sort_values("fecha").to_csv(DIR / "interacciones.csv", index=False)
    print(f"{len(prods)} productos y {len(inter)} interacciones de {inter.usuario_id.nunique()} usuarios en {DIR}")


if __name__ == "__main__":
    main()
