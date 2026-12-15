"""Dashboard de ShopFast (Streamlit). Llama a la API, nunca al modelo.  Variables: API_URL, API_KEY"""
import os

import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
CAB = {"X-API-Key": os.getenv("API_KEY", "clave-de-prueba")}

st.set_page_config(page_title="ShopFast - Recomendaciones", layout="wide")
st.title("ShopFast · Recomendaciones de productos")
st.caption("Este panel usa la API; si algo falla aqui, revisa primero la API.")

col1, col2 = st.columns(2)
usuario = col1.number_input("Numero de usuario", min_value=1, value=1, step=1)
n = col2.slider("Cuantos productos", 1, 20, 10)
if st.button("Ver recomendaciones"):
    try:
        r = requests.get(f"{API_URL}/v1/recomendaciones/{int(usuario)}", params={"n": n}, headers=CAB, timeout=5)
    except requests.RequestException as e:
        st.error(f"No se pudo llamar a la API: {e}")
        st.stop()
    if r.status_code != 200:
        st.error(f"La API respondio {r.status_code}: {r.json().get('detail', r.text)}")
        st.stop()
    j = r.json()
    if j["origen"] != "modelo":
        st.warning("Usuario nuevo o modelo no disponible: se muestran los productos mas vendidos.")
    st.metric("Latencia de la respuesta (ms)", j["latencia_ms"])
    st.dataframe(pd.DataFrame(j["recomendaciones"]), use_container_width=True, hide_index=True)

st.markdown("### Salud del sistema")
try:
    m = requests.get(f"{API_URL}/v1/metricas", headers=CAB, timeout=5).json()
    c = st.columns(4)
    c[0].metric("Solicitudes OK", m["solicitudes_ok"])
    c[1].metric("Tasa de error", f"{m['tasa_error']:.1%}")
    c[2].metric("p95 (ms)", m["latencia_ms"]["p95"])
    c[3].metric("Respaldos usados", m.get("respaldos_usados", 0))
    st.caption("Meta del caso: respuesta bajo 500 ms.")
except (requests.RequestException, KeyError, ValueError):
    st.info("Metricas no disponibles.")
