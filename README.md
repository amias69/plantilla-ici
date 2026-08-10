# SISMED → FORMATO ICI

Aplicación web pequeña para convertir un archivo `.xlsx` descargado de SISMED
al formato ICI institucional.

## Desarrollo local

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Coloca la plantilla limpia en:

```text
app/assets/formato_ici.xlsx
```

Ejecuta:

```bash
uvicorn app.main:app --reload
```

Abre:

```text
http://127.0.0.1:8000
```

Healthcheck:

```text
http://127.0.0.1:8000/health
```
