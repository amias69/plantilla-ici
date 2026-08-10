from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZIP_DEFLATED, ZipFile

import xlrd

from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from app.services.ici_service import procesar_archivos


router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

PLANTILLA = Path("app/assets/formato_ici.xlsx")
EXTENSIONES_PERMITIDAS = {".xlsx", ".xls"}


@router.get("/", response_class=HTMLResponse)
def inicio(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"error": None},
    )


@router.post("/procesar")
async def procesar(
    request: Request,
    archivos: list[UploadFile] = File(...),
):
    if not archivos:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"error": "Selecciona al menos un archivo SISMED."},
            status_code=400,
        )

    archivos_invalidos = []

    for archivo in archivos:
        nombre = archivo.filename or ""
        extension = Path(nombre).suffix.lower()

        if extension not in EXTENSIONES_PERMITIDAS:
            archivos_invalidos.append(nombre)

    if archivos_invalidos:
        nombres = ", ".join(archivos_invalidos)

        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "error": (
                    "Todos los archivos deben estar en formato "
                    f".xlsx o .xls. Archivos no válidos: {nombres}"
                )
            },
            status_code=400,
        )

    if not PLANTILLA.exists():
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "error": (
                    "No se encontró la plantilla interna "
                    "app/assets/formato_ici.xlsx."
                )
            },
            status_code=500,
        )

    try:
        with TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            carpeta_entradas = carpeta / "entradas"
            carpeta_salidas = carpeta / "salidas"

            carpeta_entradas.mkdir()
            carpeta_salidas.mkdir()

            rutas_entrada: list[Path] = []

            for indice, archivo in enumerate(archivos, start=1):
                extension = Path(
                    archivo.filename or ""
                ).suffix.lower()

                ruta_entrada = (
                    carpeta_entradas /
                    f"entrada_{indice}{extension}"
                )

                contenido = await archivo.read()
                ruta_entrada.write_bytes(contenido)
                rutas_entrada.append(ruta_entrada)

            resultados = procesar_archivos(
                rutas_entrada=rutas_entrada,
                ruta_plantilla=PLANTILLA,
                carpeta_salida=carpeta_salidas,
            )

            if len(resultados) == 1:
                salida = resultados[0]
                datos = salida.read_bytes()

                return StreamingResponse(
                    BytesIO(datos),
                    media_type=(
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    ),
                    headers={
                        "Content-Disposition": (
                            "attachment; "
                            f"filename*=UTF-8''{quote(salida.name)}"
                        )
                    },
                )

            buffer_zip = BytesIO()

            with ZipFile(
                buffer_zip,
                mode="w",
                compression=ZIP_DEFLATED,
            ) as zip_file:
                for salida in resultados:
                    zip_file.write(
                        salida,
                        arcname=salida.name,
                    )

            buffer_zip.seek(0)

            return StreamingResponse(
                buffer_zip,
                media_type="application/zip",
                headers={
                    "Content-Disposition": (
                        "attachment; filename=formatos_ici.zip"
                    )
                },
            )

    except (ValueError, OSError, xlrd.biffh.XLRDError) as exc:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"error": str(exc)},
            status_code=400,
        )
