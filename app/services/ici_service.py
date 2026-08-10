from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path
from typing import Iterable

import xlrd
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string


HOJA_SALIDA_ORIGINAL = "FORMATO ICI 2024"
HOJA_SALIDA = "FORMATO ICI"

FILA_INICIO_ENTRADA = 13
FILA_INICIO_SALIDA = 19

MAPEO_PRODUCTOS = {
    "A": "A",  # Código
    "B": "B",  # Descripción
    "C": "C",  # Unidad de consumo
    "D": "D",  # Precio de operación
    "W": "E",  # Saldo fin. disponible -> saldo del mes anterior
    "X": "U",  # Fecha expiración -> campo "T" del formato ICI
}

MESES_ES = (
    "",
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
)


def limpiar_nombre_archivo(nombre: str) -> str:
    nombre = str(nombre).strip()
    nombre = re.sub(r'[<>:"/\\|?*]', "-", nombre)
    nombre = nombre.rstrip(". ")
    return nombre or "FORMATO ICI"


def formatear_periodo(valor) -> str:
    if isinstance(valor, (datetime, date)):
        return f"{MESES_ES[valor.month]} {valor.year}"

    return "" if valor is None else str(valor).strip()


def obtener_hoja_salida(libro):
    if HOJA_SALIDA in libro.sheetnames:
        return libro[HOJA_SALIDA]

    if HOJA_SALIDA_ORIGINAL in libro.sheetnames:
        hoja = libro[HOJA_SALIDA_ORIGINAL]
        hoja.title = HOJA_SALIDA
        return hoja

    raise ValueError(
        f'No se encontró "{HOJA_SALIDA_ORIGINAL}" ni "{HOJA_SALIDA}" '
        "en la plantilla."
    )


def limpiar_datos_anteriores(hoja):
    columnas = set(MAPEO_PRODUCTOS.values())

    for fila in range(FILA_INICIO_SALIDA, hoja.max_row + 1):
        for columna in columnas:
            hoja[f"{columna}{fila}"].value = None


class LectorSismed:
    """
    Abstrae la lectura del archivo SISMED para que la lógica de negocio
    no tenga que distinguir entre .xlsx y .xls.
    """

    def __init__(self, ruta: str | Path):
        self.ruta = Path(ruta)
        self.extension = self.ruta.suffix.lower()

        if self.extension == ".xlsx":
            self._libro = load_workbook(self.ruta, data_only=True)

            if not self._libro.worksheets:
                raise ValueError(
                    "El archivo SISMED no contiene ninguna hoja."
                )

            self._hoja = self._libro.worksheets[0]
            self.max_row = self._hoja.max_row

        elif self.extension == ".xls":
            self._libro = xlrd.open_workbook(self.ruta)

            if self._libro.nsheets == 0:
                raise ValueError(
                    "El archivo SISMED no contiene ninguna hoja."
                )

            self._hoja = self._libro.sheet_by_index(0)
            self.max_row = self._hoja.nrows

        else:
            raise ValueError(
                "El archivo SISMED debe estar en formato .xlsx o .xls."
            )

    def valor(self, columna: str, fila: int):
        if self.extension == ".xlsx":
            return self._hoja[f"{columna}{fila}"].value

        columna_indice = column_index_from_string(columna) - 1
        fila_indice = fila - 1

        if fila_indice >= self._hoja.nrows:
            return None

        celda = self._hoja.cell(fila_indice, columna_indice)

        if celda.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
            return None

        if celda.ctype == xlrd.XL_CELL_DATE:
            return xlrd.xldate_as_datetime(
                celda.value,
                self._libro.datemode,
            )

        return celda.value


def procesar_sismed(
    ruta_entrada: str | Path,
    ruta_plantilla: str | Path,
    carpeta_salida: str | Path,
) -> Path:
    """
    Convierte un único archivo SISMED (.xlsx o .xls)
    en un archivo FORMATO ICI .xlsx.
    """
    ruta_entrada = Path(ruta_entrada)
    ruta_plantilla = Path(ruta_plantilla)
    carpeta_salida = Path(carpeta_salida)

    if not ruta_entrada.exists():
        raise FileNotFoundError(
            f"No existe el archivo de entrada: {ruta_entrada}"
        )

    if not ruta_plantilla.exists():
        raise FileNotFoundError(
            f"No existe la plantilla: {ruta_plantilla}"
        )

    entrada = LectorSismed(ruta_entrada)
    libro_salida = load_workbook(ruta_plantilla)
    salida = obtener_hoja_salida(libro_salida)

    establecimiento = entrada.valor("E", 4)
    periodo = entrada.valor("T", 5)

    if establecimiento is None or not str(establecimiento).strip():
        raise ValueError(
            "La celda E4 del SISMED no contiene un establecimiento."
        )

    salida["F7"] = establecimiento
    salida["R5"] = formatear_periodo(periodo)

    limpiar_datos_anteriores(salida)

    fila_salida = FILA_INICIO_SALIDA

    for fila_entrada in range(
        FILA_INICIO_ENTRADA,
        entrada.max_row + 1,
    ):
        codigo = entrada.valor("A", fila_entrada)

        if codigo is None or str(codigo).strip() == "":
            continue

        for origen, destino in MAPEO_PRODUCTOS.items():
            salida[f"{destino}{fila_salida}"] = entrada.valor(
                origen,
                fila_entrada,
            )

        fila_salida += 1

    carpeta_salida.mkdir(parents=True, exist_ok=True)

    nombre_salida = (
        f"{limpiar_nombre_archivo(establecimiento)}.xlsx"
    )
    ruta_salida = carpeta_salida / nombre_salida

    libro_salida.save(ruta_salida)

    return ruta_salida


def procesar_archivos(
    rutas_entrada: Iterable[str | Path],
    ruta_plantilla: str | Path,
    carpeta_salida: str | Path,
) -> list[Path]:
    resultados: list[Path] = []

    for ruta_entrada in rutas_entrada:
        resultado = procesar_sismed(
            ruta_entrada=ruta_entrada,
            ruta_plantilla=ruta_plantilla,
            carpeta_salida=carpeta_salida,
        )
        resultados.append(resultado)

    return resultados
