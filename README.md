# ShopFast · Paquete inicial para estudiantes (EFT ITY1102)

Empieza por **`PASO_A_PASO.md`**: ahí está todo, hito por hito.

## Qué viene listo y qué haces tú

| Carpeta o archivo | Estado |
|---|---|
| `datos/`, `entrenamiento/`, `modelo/` | **Listo.** Datos sintéticos y modelo de recomendación (SVD) |
| `app/modelo.py`, `app/servidor_modelo.py` | **Listo.** No los modifiques: son el contrato con SageMaker |
| `app/api.py` | **Tuyo (Hito 3).** Casi armada: un ayudante y la etapa 3 resueltos; completas los `TODO` copiando el patrón. **Es lo que más pesa en la nota** |
| `docker-compose.yml` | **Tuyo (Hito 4).** Completas los `TODO` |
| `.github/workflows/ci.yml` | **Tuyo (Hito 6).** Completas los `TODO` |
| `pruebas/test_api.py` | **Tuyo (Hito 5).** Escribes al menos 5 pruebas |
| `gateway/`, `dashboard/`, `Dockerfile.*` | **Listo.** Los usas desde el compose |
| `verificar_contrato.py` | **Listo.** Te dice, etapa por etapa, si tu API cumple |
| `informe_plantilla.md` | **Tuyo (Hito 7).** Plantilla del informe |

## Prueba rápida de que tu PC está bien

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt
pytest pruebas/test_modelo.py -q
```

Debe decir `10 passed`.

Los datos son **inventados** y las métricas son **optimistas**: no representan a clientes reales.
