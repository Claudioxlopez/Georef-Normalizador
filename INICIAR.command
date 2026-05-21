#!/bin/bash
cd "$(dirname "$0")"

echo "=========================================="
echo "  Normalizador de direcciones - Georef"
echo "=========================================="
echo ""

if [ ! -d "venv" ]; then
    echo "Primera vez: instalando (puede tardar 1-2 minutos)..."
    python3 -m venv venv
    ./venv/bin/pip install -q -r requirements.txt
    echo "Listo."
    echo ""
fi

echo "Iniciando la aplicacion..."
echo ""
echo "  >>> NO CIERRES ESTA VENTANA mientras la uses <<<"
echo "  >>> Si el navegador no abre, entra a: http://127.0.0.1:5000 <<<"
echo ""
echo "  Para cerrar: cierra esta ventana"
echo ""

./venv/bin/python app.py
