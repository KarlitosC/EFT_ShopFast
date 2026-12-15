"""Comprueba que tu API cumple el contrato, por etapas.
   python verificar_contrato.py --url http://localhost:8000 --clave clave-de-prueba            (todas las etapas)
   python verificar_contrato.py --url ... --clave ... --hasta 2                                 (solo hasta la etapa 2)
   Con HTTPS y certificado propio:  --url https://localhost:8443
Etapas: 1 salud y documentacion | 2 seguridad | 3 recomendaciones | 4 similares | 5 interacciones | 6 metricas | 7 limite 429"""
import argparse
import sys

import requests
import urllib3

urllib3.disable_warnings()
res, ETAPAS = [], {1: "Salud y documentacion", 2: "Seguridad", 3: "Recomendaciones", 4: "Productos similares",
                   5: "Interacciones", 6: "Metricas", 7: "Limite de solicitudes"}


def ok(nombre, cond, det=""):
    res.append(bool(cond))
    print(("  OK    " if cond else "  FALLA ") + nombre + ("" if cond else f"   -> {det}"))


def etapa(n):
    print(f"\nEtapa {n}: {ETAPAS[n]}")


ap = argparse.ArgumentParser()
ap.add_argument("--url", required=True)
ap.add_argument("--clave", required=True)
ap.add_argument("--hasta", type=int, default=7)
ap.add_argument("--limite", type=int, default=0, help="limite por minuto configurado (activa la etapa 7)")
a = ap.parse_args()
u, h = a.url.rstrip("/"), {"X-API-Key": a.clave}
S = lambda m, p, **k: requests.request(m, u + p, timeout=30, verify=False, **k)  # noqa: E731


def lista(j, clave):
    return isinstance(j.get(clave), list) and len(j[clave]) > 0


try:
    r = S("GET", "/salud")
except requests.RequestException:
    sys.exit(f"No pude conectarme a {u}.\nRevisa que la API este levantada (docker compose ps) y que la direccion sea correcta.")
etapa(1)
ok("GET /salud responde 200 sin clave", r.status_code == 200, r.status_code)
ok("/openapi.json publicado (documentacion Swagger)", S("GET", "/openapi.json").status_code == 200)
if a.hasta >= 2:
    etapa(2)
    ok("sin clave -> 401", S("GET", "/v1/recomendaciones/1").status_code == 401)
    ok("clave incorrecta -> 401", S("GET", "/v1/recomendaciones/1", headers={"X-API-Key": "mala"}).status_code == 401)
if a.hasta >= 3:
    etapa(3)
    r = S("GET", "/v1/recomendaciones/10", headers=h)
    ok("usuario conocido -> 200", r.status_code == 200, r.status_code)
    j = r.json() if r.status_code == 200 else {}
    ok("trae 10 recomendaciones", len(j.get("recomendaciones", [])) == 10, f"trae {len(j.get('recomendaciones', []))}")
    p = (j.get("recomendaciones") or [{}])[0]
    for c in ("producto_id", "nombre", "categoria", "precio_usd", "motivo"):
        ok(f"cada producto incluye '{c}'", c in p)
    ok("incluye 'origen' y 'latencia_ms'", "origen" in j and "latencia_ms" in j)
    ok("?n=3 devuelve 3", len(S("GET", "/v1/recomendaciones/10?n=3", headers=h).json().get("recomendaciones", [])) == 3)
    ok("?n=0 -> 422", S("GET", "/v1/recomendaciones/10?n=0", headers=h).status_code == 422)
    r = S("GET", "/v1/recomendaciones/888888", headers=h)
    ok("usuario nuevo -> 200 con los mas vendidos", r.status_code == 200 and r.json().get("origen") == "mas_vendidos",
       r.text[:80])
if a.hasta >= 4:
    etapa(4)
    r = S("GET", "/v1/productos/40/similares", headers=h)
    ok("similares de un producto -> 200 y 5 productos", r.status_code == 200 and len(r.json().get("similares", [])) == 5, r.status_code)
    ok("producto inexistente -> 404", S("GET", "/v1/productos/99999/similares", headers=h).status_code == 404)
if a.hasta >= 5:
    etapa(5)
    cuerpo = {"usuario_id": 1, "producto_id": 2, "tipo": "compra"}
    ok("registrar interaccion valida -> 201", S("POST", "/v1/interacciones", json=cuerpo, headers=h).status_code == 201)
    ok("tipo invalido -> 422", S("POST", "/v1/interacciones", json={**cuerpo, "tipo": "regalo"}, headers=h).status_code == 422)
    ok("faltan campos -> 422", S("POST", "/v1/interacciones", json={"usuario_id": 1}, headers=h).status_code == 422)
if a.hasta >= 6:
    etapa(6)
    r = S("GET", "/v1/metricas", headers=h)
    ok("metricas -> 200", r.status_code == 200, r.status_code)
    j = r.json() if r.status_code == 200 else {}
    ok("trae p50, p95 y p99", all(k in j.get("latencia_ms", {}) for k in ("p50", "p95", "p99")))
    ok("trae solicitudes_ok y tasa_error", "solicitudes_ok" in j and "tasa_error" in j)
if a.hasta >= 7 and a.limite:
    etapa(7)
    ok(f"tras {a.limite} solicitudes -> 429", 429 in [S("GET", "/v1/recomendaciones/1", headers=h).status_code for _ in range(a.limite + 5)])
elif a.hasta >= 7:
    print("\nEtapa 7 omitida: agrega --limite 100 (el valor de LIMITE_POR_MINUTO) para probar el 429.")
print(f"\n{sum(res)} de {len(res)} comprobaciones correctas.")
sys.exit(0 if all(res) else 1)
