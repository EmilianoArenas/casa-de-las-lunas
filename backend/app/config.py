import os
from pathlib import Path

ARCHIVO_GEMINI_API_KEY = Path("credentials/gemini-api-key.txt")


def _entero(nombre, defecto):
    try:
        return int(os.environ.get(nombre, defecto))
    except ValueError:
        return defecto


def _booleano(nombre, defecto):
    valor = os.environ.get(nombre)
    if valor is None:
        return defecto
    return valor.strip().lower() in ("1", "true", "si", "yes")


def gemini_api_key():
    # en local tambien se puede guardar en credentials/ (igual que la clave de Google TTS)
    clave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not clave and ARCHIVO_GEMINI_API_KEY.exists():
        clave = ARCHIVO_GEMINI_API_KEY.read_text(encoding="utf-8").strip()
    return clave or None


GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
GEMINI_TIMEOUT_SECONDS = _entero("GEMINI_TIMEOUT_SECONDS", 12)
GEMINI_MAX_OUTPUT_TOKENS = _entero("GEMINI_MAX_OUTPUT_TOKENS", 1024)
MAX_GEMINI_REQUESTS_PER_DAY = _entero("MAX_GEMINI_REQUESTS_PER_DAY", 300)
MAX_GEMINI_REQUESTS_PER_RESIDENT_PER_DAY = _entero("MAX_GEMINI_REQUESTS_PER_RESIDENT_PER_DAY", 30)
SESSION_TIMEOUT_MINUTES = _entero("SESSION_TIMEOUT_MINUTES", 5)
ASISTENTE_LOG_SENSIBLE = _booleano("ASISTENTE_LOG_SENSIBLE", False)
ASISTENTE_LOG_LEVEL = os.environ.get("ASISTENTE_LOG_LEVEL", "INFO").upper()
