# Publicar el normalizador en internet (nube)

Así cualquiera entra a un **link** (ej. `https://georef-normalizador.onrender.com`), escribe una dirección y listo. **No instalan nada** en su PC.

---

## Qué necesitás vos (el que publica)

| Requisito | Para qué | ¿Costo? |
|-----------|----------|---------|
| Cuenta **GitHub** | Subir el código | Gratis |
| Cuenta **Render** | Alojar la web en la nube | Plan gratis disponible |
| Carpeta **georef-normalizador** | Ya la tenés en el Escritorio | — |
| **No** necesitás dominio propio | Render te da una URL gratis | Opcional pagar dominio después |

**No hace falta que me des contraseñas.** Vos creás las cuentas y seguís estos pasos.

---

## Opción recomendada: Render.com (gratis para empezar)

### Paso 1 — Subir el código a GitHub

1. Entrá a https://github.com y creá cuenta (si no tenés).
2. Clic en **New repository** (repositorio nuevo).
3. Nombre: `georef-normalizador` → **Create repository**.
4. En tu Mac, abrí **Terminal** y pegá (cambiá `TU_USUARIO` por tu usuario de GitHub):

```bash
cd ~/Desktop/georef-normalizador
git init
git add .
git commit -m "Normalizador Georef web"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/georef-normalizador.git
git push -u origin main
```

> Si `git` pide usuario/contraseña, GitHub hoy usa un **token** (Settings → Developer settings → Personal access tokens). O usá la app **GitHub Desktop** que es más visual.

**Antes de subir:** borrá la carpeta `venv` si existe (no debe ir a GitHub):

```bash
rm -rf ~/Desktop/georef-normalizador/venv
```

---

### Paso 2 — Crear el sitio en Render

1. Entrá a https://render.com → registrate (podés entrar con cuenta GitHub).
2. **Dashboard** → **New +** → **Web Service**.
3. Conectá tu cuenta de **GitHub** si te lo pide.
4. Elegí el repositorio **georef-normalizador**.
5. Completá:
   - **Name:** `georef-normalizador` (o el que quieras)
   - **Region:** el más cercano (ej. Ohio o São Paulo)
   - **Branch:** `main`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT`
   - **Plan:** Free
6. Clic en **Create Web Service**.
7. Esperá 5–10 minutos (primera vez instala dependencias).

Cuando diga **Live**, tu URL será algo como:

`https://georef-normalizador.onrender.com`

Esa es la que compartís por mail.

---

### Paso 3 — Probar

1. Abrí la URL en el navegador.
2. Pestaña **Una dirección** → escribí una dirección → **Normalizar**.
3. Pestaña **Varias** → subí un `.txt` si hace falta.

---

## Qué obtienen los usuarios

- Entran al **link**.
- **Una dirección:** la escriben y ven calle, altura, ciudad, provincia, lat/lon.
- **Muchas direcciones:** suben `.txt` y descargan CSV.
- Funciona en **celular, Windows, Mac** (solo navegador).

---

## Plan gratis de Render — limitaciones

- El sitio **se duerme** si nadie lo usa ~15 min; el primer acceso puede tardar **30–60 segundos** en despertar.
- Horas mensuales limitadas (suele alcanzar para uso interno de un equipo).
- Si necesitás siempre rápido y sin dormir: plan pago (~7 USD/mes) o otro proveedor.

---

## Otras opciones en la nube

| Servicio | Dificultad | Notas |
|----------|------------|-------|
| **Railway** | Similar a Render | También conecta GitHub |
| **PythonAnywhere** | Media | Bueno para Python/Flask |
| **Fly.io** | Más técnica | Más control |
| **Servidor de tu trabajo** | Depende del IT | Si tienen Linux + IT que despliegue |

Todos usan el mismo código de la carpeta; solo cambia dónde lo subís.

---

## Actualizar la web después de cambios

1. Editás archivos en tu Mac.
2. En Terminal:

```bash
cd ~/Desktop/georef-normalizador
git add .
git commit -m "Descripcion del cambio"
git push
```

3. Render **redespliega solo** en unos minutos.

---

## Checklist antes de publicar

- [ ] Borrar carpeta `venv` del proyecto
- [ ] Código en GitHub
- [ ] Web Service creado en Render con comando `gunicorn`
- [ ] Probar URL con una dirección de prueba
- [ ] Enviar el link al equipo (ya no hace falta ZIP ni Python)

---

## Resumen

| Antes (PC local) | Después (nube) |
|------------------|----------------|
| Cada uno instala Python | Solo abren un link |
| INICIAR.bat / .command | Navegador |
| ZIP por mail | URL por mail |

**De mí no necesitás datos sensibles** — solo seguir esta guía. Si querés, en un siguiente mensaje decime tu usuario de GitHub y te escribo los comandos `git` ya personalizados.
