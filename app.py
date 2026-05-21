#!/usr/bin/env python3
"""Normalizador de direcciones - API Georef Argentina (consultas por lotes)."""

from __future__ import annotations

import csv
import io
import time
from typing import Any

import requests
from flask import Flask, jsonify, render_template, request, send_file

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


def parsear_lineas(contenido: str) -> list[dict[str, str]]:
    """Una direccion por linea. Formato opcional: direccion|provincia|departamento"""
    filas: list[dict[str, str]] = []
    for num, linea in enumerate(contenido.splitlines(), start=1):
        texto = linea.strip()
        if not texto or texto.startswith("#"):
            continue
        partes = [p.strip() for p in texto.split("|")]
        filas.append(
            {
                "linea": str(num),
                "direccion": partes[0],
                "provincia": partes[1] if len(partes) > 1 else "",
                "departamento": partes[2] if len(partes) > 2 else "",
            }
        )
    return filas


def _valor(obj: Any, *claves: str, default: str = "") -> str:
    actual = obj
    for clave in claves:
        if not isinstance(actual, dict):
            return default
        actual = actual.get(clave)
    if actual is None:
        return default
    return str(actual)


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
        "latitud": _valor(d, "ubicacion", "lat"),
        "longitud": _valor(d, "ubicacion", "lon"),
    }


def consultar_lote(
    filas: list[dict[str, str]],
    provincia_default: str,
    departamento_default: str,
) -> list[dict[str, str]]:
    payload_items = []
    for fila in filas:
        item: dict[str, Any] = {
            "direccion": fila["direccion"],
            "max": 1,
        }
        prov = fila["provincia"] or provincia_default
        depto = fila["departamento"] or departamento_default
        if prov:
            item["provincia"] = prov
        if depto:
            item["departamento"] = depto
        payload_items.append(item)

    resp = requests.post(
        GEOREF_URL,
        json={"direcciones": payload_items},
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()

    salida: list[dict[str, str]] = []
    resultados = data.get("resultados") or []
    for i, fila in enumerate(filas):
        if i < len(resultados):
            salida.append(extraer_fila(fila["direccion"], resultados[i]))
        else:
            salida.append(extraer_fila(fila["direccion"], {}))
    return salida


def procesar_todas(
    filas: list[dict[str, str]],
    provincia_default: str,
    departamento_default: str,
) -> list[dict[str, str]]:
    resultados: list[dict[str, str]] = []
    for inicio in range(0, len(filas), LOTE_MAX):
        lote = filas[inicio : inicio + LOTE_MAX]
        try:
            resultados.extend(consultar_lote(lote, provincia_default, departamento_default))
        except requests.RequestException as exc:
            for fila in lote:
                resultados.append(
                    {
                        "direccion_original": fila["direccion"],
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


def a_csv(filas: list[dict[str, str]]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CAMPOS_CSV, lineterminator="\n")
    writer.writeheader()
    writer.writerows(filas)
    return buf.getvalue()


@app.route("/")
def index():
    return render_template("index.html")


@app.post("/api/procesar")
def api_procesar():
    provincia_default = (request.form.get("provincia") or "").strip()
    departamento_default = (request.form.get("departamento") or "").strip()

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

    resultados = procesar_todas(filas, provincia_default, departamento_default)
    ok = sum(1 for r in resultados if r["estado"] == "ok")

    return jsonify(
        {
            "total": len(resultados),
            "ok": ok,
            "error": len(resultados) - ok,
            "filas": resultados,
        }
    )


@app.post("/api/una")
def api_una():
    """Normaliza una sola direccion (uso web publica)."""
    data = request.get_json(silent=True) or request.form
    direccion = (data.get("direccion") or "").strip()
    provincia = (data.get("provincia") or "").strip()
    departamento = (data.get("departamento") or "").strip()

    if not direccion:
        return jsonify({"error": "Ingrese una direccion."}), 400

    filas = [{"direccion": direccion, "provincia": provincia, "departamento": departamento}]
    try:
        resultado = procesar_todas(filas, provincia, departamento)[0]
    except requests.RequestException as exc:
        return jsonify({"error": f"Error al consultar Georef: {exc}"}), 502

    return jsonify(resultado)


@app.post("/api/descargar-csv")
def api_descargar_csv():
    data = request.get_json(silent=True) or {}
    filas = data.get("filas") or []
    if not filas:
        return jsonify({"error": "No hay datos para exportar."}), 400

    buf = io.BytesIO()
    buf.write(a_csv(filas).encode("utf-8-sig"))
    buf.seek(0)
    return send_file(
        buf,
        mimetype="text/csv",
        as_attachment=True,
        download_name="direcciones_normalizadas.csv",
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
