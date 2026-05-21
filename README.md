# Normalizador de direcciones (Georef Argentina)

App web simple para subir un `.txt` con direcciones y obtener un CSV con datos normalizados usando la [API Georef](https://datosgobar.github.io/georef-ar-api/addresses/).

## Columnas del CSV

| Columna | Descripción |
|---------|-------------|
| direccion_original | Texto que subiste |
| estado | `ok` o motivo de error |
| nomenclatura | Dirección normalizada completa |
| calle | Nombre de calle |
| altura | Número de altura |
| localidad | Localidad censal |
| departamento | Departamento / partido |
| provincia | Provincia |
| latitud / longitud | Coordenadas aproximadas |

## Formato del archivo .txt

- Una dirección por línea.
- Líneas que empiezan con `#` se ignoran.
- Formato opcional con filtros por fila:

```text
Av. Santa Fe 260, entre Santa Rosa y Colón|cordoba|capital
san martin 500|buenos aires|la matanza
```

También podés definir **provincia** y **departamento** por defecto en la web (aplica a todas las filas que no los tengan).

## Uso local (para probar o compartir el código)

Requisitos: Python 3.9+

```bash
cd georef-normalizador
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Abrí en el navegador: **http://127.0.0.1:5000**

## Compartir con otros usuarios

### Opción A — Enviarles el proyecto
Zip de esta carpeta + instrucciones del README. Cada uno ejecuta `python app.py` en su PC.

### Opción B — Publicar en internet (gratis)

Servicios recomendados (cuenta gratuita):

- **[Render](https://render.com)** — Web Service, comando: `gunicorn app:app`
- **[Railway](https://railway.app)**
- **[PythonAnywhere](https://www.pythonanywhere.com)**

Agregar `gunicorn` al `requirements.txt` para producción:

```text
gunicorn>=21.0.0
```

Comando de inicio: `gunicorn -b 0.0.0.0:$PORT app:app`

### Opción C — Solo en la red de la oficina

Ejecutar en un servidor interno:

```bash
python app.py
```

Otros acceden a `http://IP-DEL-SERVIDOR:5000`

## Límites

- Máximo **5000** direcciones por archivo (configurable en `app.py`).
- La API pública procesa **100 direcciones por petición** (consultas por lotes).
- Uso responsable: no saturar la API del estado.

## Licencia / datos

Datos provistos por [Georef Argentina](https://www.argentina.gob.ar/datos-abiertos). Respetar las [condiciones de uso](https://datosgobar.github.io/georef-ar-api/) de la API.
