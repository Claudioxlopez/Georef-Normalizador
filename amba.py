"""Partidos del AMBA (CABA + Gran Buenos Aires) para filtrar consultas Georef."""

from __future__ import annotations

import unicodedata

PROVINCIA_CABA = "ciudad autonoma de buenos aires"
PROVINCIA_BA = "buenos aires"

# slug -> datos para la API Georef
AMBA_PARTIDOS: dict[str, dict[str, str]] = {
    "caba": {
        "label": "CABA (Ciudad Autónoma de Buenos Aires)",
        "provincia": PROVINCIA_CABA,
        "departamento": "",
    },
    "almirante_brown": {
        "label": "Almirante Brown",
        "provincia": PROVINCIA_BA,
        "departamento": "almirante brown",
    },
    "avellaneda": {
        "label": "Avellaneda",
        "provincia": PROVINCIA_BA,
        "departamento": "avellaneda",
    },
    "berazategui": {
        "label": "Berazategui",
        "provincia": PROVINCIA_BA,
        "departamento": "berazategui",
    },
    "esteban_echeverria": {
        "label": "Esteban Echeverría",
        "provincia": PROVINCIA_BA,
        "departamento": "esteban echeverria",
    },
    "ezeiza": {
        "label": "Ezeiza",
        "provincia": PROVINCIA_BA,
        "departamento": "ezeiza",
    },
    "florencio_varela": {
        "label": "Florencio Varela",
        "provincia": PROVINCIA_BA,
        "departamento": "florencio varela",
    },
    "general_san_martin": {
        "label": "General San Martín",
        "provincia": PROVINCIA_BA,
        "departamento": "general san martin",
    },
    "hurlingham": {
        "label": "Hurlingham",
        "provincia": PROVINCIA_BA,
        "departamento": "hurlingham",
    },
    "ituzaingo": {
        "label": "Ituzaingó",
        "provincia": PROVINCIA_BA,
        "departamento": "ituzaingo",
    },
    "jose_c_paz": {
        "label": "José C. Paz",
        "provincia": PROVINCIA_BA,
        "departamento": "jose c. paz",
    },
    "la_matanza": {
        "label": "La Matanza",
        "provincia": PROVINCIA_BA,
        "departamento": "la matanza",
    },
    "lanus": {
        "label": "Lanús",
        "provincia": PROVINCIA_BA,
        "departamento": "lanus",
    },
    "lomas_de_zamora": {
        "label": "Lomas de Zamora",
        "provincia": PROVINCIA_BA,
        "departamento": "lomas de zamora",
    },
    "malvinas_argentinas": {
        "label": "Malvinas Argentinas",
        "provincia": PROVINCIA_BA,
        "departamento": "malvinas argentinas",
    },
    "merlo": {
        "label": "Merlo",
        "provincia": PROVINCIA_BA,
        "departamento": "merlo",
    },
    "moreno": {
        "label": "Moreno",
        "provincia": PROVINCIA_BA,
        "departamento": "moreno",
    },
    "moron": {
        "label": "Morón",
        "provincia": PROVINCIA_BA,
        "departamento": "moron",
    },
    "presidente_peron": {
        "label": "Presidente Perón",
        "provincia": PROVINCIA_BA,
        "departamento": "presidente peron",
    },
    "quilmes": {
        "label": "Quilmes",
        "provincia": PROVINCIA_BA,
        "departamento": "quilmes",
    },
    "san_fernando": {
        "label": "San Fernando",
        "provincia": PROVINCIA_BA,
        "departamento": "san fernando",
    },
    "san_isidro": {
        "label": "San Isidro",
        "provincia": PROVINCIA_BA,
        "departamento": "san isidro",
    },
    "san_miguel": {
        "label": "San Miguel",
        "provincia": PROVINCIA_BA,
        "departamento": "san miguel",
    },
    "san_vicente": {
        "label": "San Vicente",
        "provincia": PROVINCIA_BA,
        "departamento": "san vicente",
    },
    "tigre": {
        "label": "Tigre",
        "provincia": PROVINCIA_BA,
        "departamento": "tigre",
    },
    "tres_de_febrero": {
        "label": "Tres de Febrero",
        "provincia": PROVINCIA_BA,
        "departamento": "tres de febrero",
    },
    "vicente_lopez": {
        "label": "Vicente López",
        "provincia": PROVINCIA_BA,
        "departamento": "vicente lopez",
    },
    "escobar": {
        "label": "Escobar",
        "provincia": PROVINCIA_BA,
        "departamento": "escobar",
    },
    "pilar": {
        "label": "Pilar",
        "provincia": PROVINCIA_BA,
        "departamento": "pilar",
    },
    "general_rodriguez": {
        "label": "General Rodríguez",
        "provincia": PROVINCIA_BA,
        "departamento": "general rodriguez",
    },
    "marcos_paz": {
        "label": "Marcos Paz",
        "provincia": PROVINCIA_BA,
        "departamento": "marcos paz",
    },
}


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.lower().strip().replace("_", " ")


def _aliases() -> dict[str, str]:
    alias: dict[str, str] = {}
    for slug, datos in AMBA_PARTIDOS.items():
        alias[_normalizar(slug)] = slug
        alias[_normalizar(datos["label"])] = slug
        depto = datos.get("departamento", "")
        if depto:
            alias[_normalizar(depto)] = slug
    alias[_normalizar("caba")] = "caba"
    alias[_normalizar("capital federal")] = "caba"
    alias[_normalizar("ciudad autonoma de buenos aires")] = "caba"
    alias[_normalizar("san martin")] = "general_san_martin"
    return alias


_ALIASES = _aliases()


def opciones_ui() -> list[dict[str, str]]:
    return [
        {"slug": slug, "label": datos["label"]}
        for slug, datos in sorted(AMBA_PARTIDOS.items(), key=lambda x: x[1]["label"])
    ]


def etiqueta_partido(valor: str) -> str:
    """Convierte slug o nombre interno a texto legible para salida."""
    if not valor:
        return ""
    n = _normalizar(valor.replace("_", " "))
    if n == "caba" or "ciudad autonoma" in n:
        return "CABA"
    clave = _ALIASES.get(n)
    if clave and clave in AMBA_PARTIDOS:
        return "CABA" if clave == "caba" else AMBA_PARTIDOS[clave]["label"]
    return valor


def resolver_partido(valor: str) -> tuple[str, str, str | None]:
    """Devuelve (provincia, departamento, error)."""
    if not valor or not valor.strip():
        return "", "", "partido_requerido"

    clave = _ALIASES.get(_normalizar(valor.strip()))
    if not clave:
        return "", "", f"partido_invalido: {valor.strip()}"

    datos = AMBA_PARTIDOS[clave]
    return datos["provincia"], datos.get("departamento", ""), None
