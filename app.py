#!/usr/bin/env python3
"""Normalizador de direcciones - API Georef Argentina (consultas por lotes)."""

from __future__ import annotations

import csv
import io
import re
import time
from typing import Any

import requests
from flask import Flask, jsonify, render_template, request, send_file

from amba import etiqueta_partido, opciones_ui
from codigos_postales import resolver_filtros

app = Flask(__name__)

GEOREF_URL = "https://apis.datos.gob.ar/georef/api/direcciones"
LOTE_MAX = 100  # maximo por peticion segun documentacion API
PAUSA_ENTRE_LOTES = 0.3  # segundos, para no saturar la API publica

CAMPOS_CSV = [
    "direccion_original",
    "estado",
    "nomenclatura",
    "calle",
    "altura",
    "localidad",
    "departamento",
    "provincia",
    "latitud",
    "longitud",
]

CAMPOS_SALIDA = [
    "direccion",
    "localidad",
    "partido",
    "provincia",
    "codigo_postal",
    "latitud",
    "longitud",
]


_CP_RE = re.compile(r"^\d{4}$")


def parsear_lineas(contenido: str) -> list[dict[str, str]]:
    """
    Una direccion por linea, campos separados por coma:
    direccion, localidad, partido, provincia, codigo_postal
    (localidad, partido, provincia y CP son opcionales; el CP va al final si esta).
    """
    filas: list[dict[str, str]] = []
    for num, linea in enumerate(contenido.splitlines(), start=1):
        texto = linea.strip()
        if not texto or texto.startswith("#"):
            continue

        partes = [p.strip() for p in texto.split(",")]
        if not partes or not partes[0]:
            continue

        direccion = partes[0]
        localidad = ""
        partido = ""
        provincia = ""
        codigo_postal = ""

        resto = partes[1:]
        if resto and _CP_RE.fullmatch(resto[-1]):
            codigo_postal = resto.pop()

        if len(resto) >= 1:
            localidad = resto[0]
        if len(resto) >= 2:
            partido = resto[1]
        if len(resto) >= 3:
            provincia = resto[2]

        filas.append(
            {
                "linea": str(num),
                "linea_texto": texto,
                "direccion": direccion,
                "localidad": localidad,
                "partido": partido,
                "provincia": provincia,
                "codigo_postal": codigo_postal,
            }
        )
    return filas


def _fila_error_partido(direccion: str, error: str) -> dict[str, str]:
    return {
        "direccion_original": direccion,
        "estado": error,
        "nomenclatura": "",
        "calle": "",
        "altura": "",
        "localidad": "",
        "departamento": "",
        "provincia": "",
        "latitud": "",
        "longitud": "",
    }


def _valor(obj: Any, *claves: str, default: str = "") -> str:
    actual = obj
    for clave in claves:
        if not isinstance(actual, dict):
            return default
        actual = actual.get(clave)
    if actual is None:
        return default
    return str(actual)


def _formatear_coordenada(valor: Any) -> str:
    if valor is None or valor == "":
        return ""
    try:
        return f"{float(valor):.6f}"
    except (TypeError, ValueError):
        return str(valor)


def extraer_fila(direccion_original: str, resultado: dict[str, Any]) -> dict[str, str]:
    direcciones = resultado.get("direcciones") or []
    if not direcciones:
        return {
            "direccion_original": direccion_original,
            "estado": "sin_resultado",
            "nomenclatura": "",
            "calle": "",
            "altura": "",
            "localidad": "",
            "departamento": "",
            "provincia": "",
            "latitud": "",
            "longitud": "",
        }

    d = direcciones[0]
    return {
        "direccion_original": direccion_original,
        "estado": "ok",
        "nomenclatura": _valor(d, "nomenclatura"),
        "calle": _valor(d, "calle", "nombre"),
        "altura": _valor(d, "altura", "valor"),
        "localidad": _valor(d, "localidad_censal", "nombre"),
        "departamento": _valor(d, "departamento", "nombre"),
        "provincia": _valor(d, "provincia", "nombre"),
        "latitud": _formatear_coordenada(_valor(d, "ubicacion", "lat")),
        "longitud": _formatear_coordenada(_valor(d, "ubicacion", "lon")),
    }


def consultar_lote(
    filas: list[dict[str, str]],
    partido_default: str,
    cp_default: str = "",
) -> list[dict[str, str]]:
    payload_items = []
    indices_validas: list[int] = []
    salida: list[dict[str, str] | None] = [None] * len(filas)

    for i, fila in enumerate(filas):
        provincia, departamento, error = resolver_filtros(
            partido=fila["partido"],
            codigo_postal=fila["codigo_postal"],
            partido_default=partido_default,
            cp_default=cp_default,
        )
        if error:
            salida[i] = _fila_error_partido(fila.get("linea_texto", fila["direccion"]), error)
            continue

        item: dict[str, Any] = {
            "direccion": fila["direccion"],
            "max": 1,
            "provincia": provincia,
        }
        if departamento:
            item["departamento"] = departamento
        if fila.get("localidad"):
            item["localidad"] = fila["localidad"]
        payload_items.append(item)
        indices_validas.append(i)

    if not payload_items:
        return [s for s in salida if s is not None]

    resp = requests.post(
        GEOREF_URL,
        json={"direcciones": payload_items},
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()

    resultados = data.get("resultados") or []
    for j, idx in enumerate(indices_validas):
        fila = filas[idx]
        if j < len(resultados):
            salida[idx] = extraer_fila(
                fila.get("linea_texto", fila["direccion"]), resultados[j]
            )
        else:
            salida[idx] = extraer_fila(fila.get("linea_texto", fila["direccion"]), {})

    return [fila for fila in salida if fila is not None]


def procesar_todas(
    filas: list[dict[str, str]],
    partido_default: str,
    cp_default: str = "",
) -> list[dict[str, str]]:
    resultados: list[dict[str, str]] = []
    for inicio in range(0, len(filas), LOTE_MAX):
        lote = filas[inicio : inicio + LOTE_MAX]
        try:
            resultados.extend(consultar_lote(lote, partido_default, cp_default))
        except requests.RequestException as exc:
            for fila in lote:
                resultados.append(
                    {
                        "direccion_original": fila.get("linea_texto", fila["direccion"]),
                        "estado": f"error_api: {exc}",
                        "nomenclatura": "",
                        "calle": "",
                        "altura": "",
                        "localidad": "",
                        "departamento": "",
                        "provincia": "",
                        "latitud": "",
                        "longitud": "",
                    }
                )
        if inicio + LOTE_MAX < len(filas):
            time.sleep(PAUSA_ENTRE_LOTES)
    return resultados


def es_error(resultado: dict[str, str]) -> bool:
    return resultado.get("estado") != "ok"


def _es_caba(provincia: str) -> bool:
    p = provincia.lower()
    return "caba" in p or "ciudad autonoma" in p or "ciudad autónoma" in p


def adjuntar_entrada(resultados: list[dict[str, str]], entradas: list[dict[str, str]]) -> None:
    for resultado, entrada in zip(resultados, entradas):
        resultado["_entrada"] = entrada


def fila_a_linea_salida(resultado: dict[str, str]) -> list[str]:
    """Mismo formato que entrada: direccion, localidad, partido, provincia, cp, lat, lon."""
    entrada = resultado.get("_entrada") or {}

    if resultado.get("estado") == "ok":
        calle = resultado.get("calle", "")
        altura = resultado.get("altura", "")
        direccion = f"{calle} {altura}".strip() if calle else entrada.get("direccion", "")
        localidad = entrada.get("localidad") or resultado.get("localidad", "")
        cp = entrada.get("codigo_postal", "")
        lat = resultado.get("latitud", "")
        lon = resultado.get("longitud", "")
        prov_geo = resultado.get("provincia", "")

        if _es_caba(prov_geo):
            partido = "CABA"
            provincia = "CABA"
        else:
            partido = resultado.get("departamento") or etiqueta_partido(entrada.get("partido", ""))
            provincia = entrada.get("provincia") or prov_geo
    else:
        direccion = entrada.get("direccion") or resultado.get("direccion_original", "")
        localidad = entrada.get("localidad", "")
        partido = etiqueta_partido(entrada.get("partido", ""))
        provincia = entrada.get("provincia", "")
        cp = entrada.get("codigo_postal", "")
        lat = ""
        lon = ""

    return [direccion, localidad, partido, provincia, cp, lat, lon]


def a_txt_salida(filas: list[dict[str, str]]) -> str:
    """Una direccion por linea, mismo formato que entrada + lat/lon (sin encabezado)."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    for fila in filas:
        writer.writerow(fila_a_linea_salida(fila))
    return buf.getvalue()


def a_csv(filas: list[dict[str, str]]) -> str:
    return a_txt_salida(filas)


@app.route("/")
def index():
    return render_template("index.html", partidos=opciones_ui())


@app.post("/api/procesar")
def api_procesar():
    partido_default = (request.form.get("partido") or "").strip()
    cp_default = (request.form.get("codigo_postal") or "").strip()

    if "archivo" in request.files and request.files["archivo"].filename:
        raw = request.files["archivo"].read()
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                contenido = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                contenido = None
        if contenido is None:
            return jsonify({"error": "No se pudo leer el archivo. Usa UTF-8 o Latin-1."}), 400
    elif request.form.get("texto"):
        contenido = request.form.get("texto", "")
    else:
        return jsonify({"error": "Subi un archivo .txt o pega direcciones en el cuadro de texto."}), 400

    filas = parsear_lineas(contenido)
    if not filas:
        return jsonify({"error": "No hay direcciones validas en el archivo."}), 400
    if len(filas) > 5000:
        return jsonify({"error": f"Maximo 5000 direcciones por archivo (hay {len(filas)})."}), 400

    if (
        not partido_default
        and not cp_default
        and any(not f["partido"] and not f["codigo_postal"] for f in filas)
    ):
        return jsonify(
            {
                "error": "Seleccioná partido o código postal (en la web o en cada línea con formato: dirección, localidad, partido, provincia, cp)."
            }
        ), 400

    resultados = procesar_todas(filas, partido_default, cp_default)
    adjuntar_entrada(resultados, filas)
    ok = sum(1 for r in resultados if r["estado"] == "ok")
    cantidad_errores = len(resultados) - ok

    return jsonify(
        {
            "total": len(resultados),
            "ok": ok,
            "error": cantidad_errores,
            "cantidad_errores": cantidad_errores,
            "requiere_correccion": 0 < cantidad_errores < 5,
            "demasiados_errores": cantidad_errores >= 5,
            "filas": resultados,
            "filas_entrada": filas,
        }
    )


@app.post("/api/una")
def api_una():
    """Normaliza una sola direccion (uso web publica)."""
    data = request.get_json(silent=True) or request.form
    direccion = (data.get("direccion") or "").strip()
    partido = (data.get("partido") or "").strip()
    codigo_postal = (data.get("codigo_postal") or "").strip()

    if not direccion:
        return jsonify({"error": "Ingrese una direccion."}), 400
    if not partido and not codigo_postal:
        return jsonify({"error": "Seleccioná un partido de AMBA o ingresá un código postal."}), 400

    _, _, error = resolver_filtros(partido=partido, codigo_postal=codigo_postal)
    if error:
        return jsonify({"error": error.replace("_", " ")}), 400

    filas = [{"direccion": direccion, "partido": partido, "codigo_postal": codigo_postal}]
    try:
        resultado = procesar_todas(filas, partido, codigo_postal)[0]
    except requests.RequestException as exc:
        return jsonify({"error": f"Error al consultar Georef: {exc}"}), 502

    return jsonify(resultado)


@app.post("/api/reintentar")
def api_reintentar():
    """Reintenta normalizar una fila del lote con datos corregidos."""
    data = request.get_json(silent=True) or {}
    fila = data.get("fila") or {}
    partido_default = (data.get("partido_default") or "").strip()
    cp_default = (data.get("cp_default") or "").strip()

    if not fila.get("direccion"):
        return jsonify({"error": "Falta la direccion."}), 400

    fila_proceso = {
        "linea": fila.get("linea", "1"),
        "linea_texto": fila.get("linea_texto") or fila.get("direccion", ""),
        "direccion": (fila.get("direccion") or "").strip(),
        "localidad": (fila.get("localidad") or "").strip(),
        "partido": (fila.get("partido") or "").strip(),
        "provincia": (fila.get("provincia") or "").strip(),
        "codigo_postal": (fila.get("codigo_postal") or "").strip(),
    }

    if (
        not fila_proceso["partido"]
        and not fila_proceso["codigo_postal"]
        and not partido_default
        and not cp_default
    ):
        return jsonify({"error": "Indicá partido o código postal para reintentar."}), 400

    try:
        resultado = procesar_todas([fila_proceso], partido_default, cp_default)[0]
    except requests.RequestException as exc:
        return jsonify({"error": f"Error al consultar Georef: {exc}"}), 502

    resultado["_entrada"] = fila_proceso
    return jsonify(resultado)


@app.post("/api/descargar-txt")
def api_descargar_txt():
    data = request.get_json(silent=True) or {}
    filas = data.get("filas") or []
    if not filas:
        return jsonify({"error": "No hay datos para exportar."}), 400

    buf = io.BytesIO()
    buf.write(a_txt_salida(filas).encode("utf-8-sig"))
    buf.seek(0)
    return send_file(
        buf,
        mimetype="text/plain",
        as_attachment=True,
        download_name="direcciones_normalizadas.txt",
    )


@app.post("/api/descargar-csv")
def api_descargar_csv():
    data = request.get_json(silent=True) or {}
    filas = data.get("filas") or []
    if not filas:
        return jsonify({"error": "No hay datos para exportar."}), 400

    buf = io.BytesIO()
    buf.write(a_txt_salida(filas).encode("utf-8-sig"))
    buf.seek(0)
    return send_file(
        buf,
        mimetype="text/plain",
        as_attachment=True,
        download_name="direcciones_normalizadas.txt",
    )


if __name__ == "__main__":
    import os
    import threading
    import webbrowser

    port = int(os.environ.get("PORT", 5000))
    host = os.environ.get("HOST", "127.0.0.1")
    es_local = host in ("127.0.0.1", "localhost")

    if es_local:
        def abrir_navegador():
            import time
            time.sleep(1.5)
            webbrowser.open(f"http://127.0.0.1:{port}")

        print(f"Abri en el navegador: http://127.0.0.1:{port}")
        threading.Thread(target=abrir_navegador, daemon=True).start()

    app.run(host=host, port=port, debug=False)
