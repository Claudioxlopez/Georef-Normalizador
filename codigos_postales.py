"""Lookup de codigos postales CABA / Buenos Aires desde CPostales.csv."""

from __future__ import annotations

import csv
import re
from pathlib import Path

from amba import PROVINCIA_BA, PROVINCIA_CABA, _normalizar, resolver_partido

CSV_PATH = Path(__file__).parent / "CPostales.csv"
_CP_RE = re.compile(r"^\d{4}$")
_PARTIDO_BASURA = re.compile(r"\bAL\b|\d{2,}", re.I)

_INDICE: dict[str, list[dict[str, str]]] | None = None


def _cargar() -> dict[str, list[dict[str, str]]]:
    global _INDICE
    if _INDICE is not None:
        return _INDICE

    indice: dict[str, list[dict[str, str]]] = {}
    if not CSV_PATH.is_file():
        _INDICE = indice
        return indice

    with CSV_PATH.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            cp = (row.get("CP") or "").strip()
            if not cp:
                continue
            indice.setdefault(cp, []).append(
                {
                    "cp": cp,
                    "localidad": (row.get("Localidad") or "").strip(),
                    "partido": (row.get("Partido") or "").strip(),
                    "provincia": (row.get("Provincia") or "").strip(),
                }
            )
    _INDICE = indice
    return indice


def _partido_csv_valido(nombre: str) -> bool:
    if not nombre:
        return False
    if _normalizar(nombre) == "caba":
        return True
    if _PARTIDO_BASURA.search(nombre):
        return False
    return True


def _partidos_unicos(filas: list[dict[str, str]]) -> list[str]:
    vistos: set[str] = set()
    orden: list[str] = []
    for fila in filas:
        partido = fila["partido"]
        if not _partido_csv_valido(partido):
            continue
        clave = _normalizar(partido)
        if clave not in vistos:
            vistos.add(clave)
            orden.append(partido)
    return orden


def _fila_por_partido(filas: list[dict[str, str]], partido: str) -> dict[str, str] | None:
    objetivo = _normalizar(partido)
    for fila in filas:
        if _normalizar(fila["partido"]) == objetivo:
            return fila
    prov, _, err = resolver_partido(partido)
    if err:
        return None
    for fila in filas:
        p, _, e = filtros_desde_csv(fila["provincia"], fila["partido"])
        if not e and p == prov:
            return fila
    return None


def filtros_desde_csv(provincia_csv: str, partido_csv: str) -> tuple[str, str, str | None]:
    """Convierte provincia/partido del CSV a filtros Georef."""
    if _normalizar(provincia_csv) == "caba" or _normalizar(partido_csv) == "caba":
        return PROVINCIA_CABA, "", None

    prov, depto, err = resolver_partido(partido_csv)
    if not err:
        return prov, depto, None

    # Alias frecuente en el CSV
    extras = {
        "san martin": "general san martin",
        "san isidro": "san isidro",
    }
    alias = extras.get(_normalizar(partido_csv))
    if alias:
        prov, depto, err = resolver_partido(alias)
        if not err:
            return prov, depto, None

    if _normalizar(provincia_csv) in ("buenos aires",):
        return PROVINCIA_BA, _normalizar(partido_csv), None

    return "", "", f"partido_invalido: {partido_csv}"


def buscar_cp(codigo: str, partido_hint: str = "") -> tuple[str, str, str | None]:
    """
    Devuelve (provincia, departamento, error) a partir del codigo postal.
    partido_hint desambigua CP compartidos entre partidos.
    """
    codigo = (codigo or "").strip()
    if not _CP_RE.fullmatch(codigo):
        return "", "", f"cp_invalido: {codigo}"

    filas = _cargar().get(codigo)
    if not filas:
        return "", "", f"cp_no_encontrado: {codigo}"

    partidos = _partidos_unicos(filas)
    if not partidos:
        return "", "", f"cp_sin_partido: {codigo}"

    if partido_hint:
        fila = _fila_por_partido(filas, partido_hint)
        if fila:
            return filtros_desde_csv(fila["provincia"], fila["partido"])

    if len(partidos) == 1:
        fila = _fila_por_partido(filas, partidos[0])
        if fila:
            return filtros_desde_csv(fila["provincia"], fila["partido"])

    if len(partidos) > 1:
        lista = ", ".join(partidos[:6])
        return "", "", f"cp_ambiguo: {codigo} ({lista})"

    return "", "", f"cp_sin_partido: {codigo}"


def resolver_filtros(
    partido: str = "",
    codigo_postal: str = "",
    partido_default: str = "",
    cp_default: str = "",
) -> tuple[str, str, str | None]:
    """
    Define provincia/departamento para Georef.
    Prioridad: partido explicito > CP (+ hint de partido) > defaults.
    """
    partido = (partido or partido_default or "").strip()
    cp = (codigo_postal or cp_default or "").strip()

    if partido:
        provincia, departamento, error = resolver_partido(partido)
        if not error:
            return provincia, departamento, None
        if not cp:
            return "", "", error

    if cp:
        return buscar_cp(cp, partido)

    return "", "", "partido_o_cp_requerido"
