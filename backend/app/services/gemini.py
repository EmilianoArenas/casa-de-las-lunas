import re
import threading
import time
from dataclasses import dataclass

import requests

from app import config
from app.services import cuota_gemini
from app.services.bitacora import log, error

URL = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"

SIN_CONFIGURAR = "sin_configurar"
RATE_LIMIT = "rate_limit"
TIMEOUT = "timeout"
CONEXION = "conexion"
ERROR_API = "error_api"
RESPUESTA_VACIA = "respuesta_vacia"
ESPERA_TRAS_RATE_LIMIT = 60
CACHE_VIGENCIA = 7 * 24 * 3600
CACHE_MAXIMO = 200

INSTRUCCIONES_BASE = (
    "Eres Luna, una acompañante amable para personas mayores que viven en una residencia en México. "
    "Respondes en español sencillo y cálido, tuteando, en máximo tres frases cortas. "
    "Tu respuesta se leerá en voz alta: no uses listas, emojis, asteriscos ni ningún formato. "
    "Nunca diagnostiques enfermedades ni indiques dosis, y nunca recomiendes empezar, cambiar, "
    "aumentar, reducir o suspender medicamentos o tratamientos; si te lo piden, di con amabilidad "
    "que eso lo decide el personal médico del asilo. No inventes datos personales de la persona: "
    "si pregunta por su información y no la tienes, sugiérele preguntar a su enfermero. "
    "Si menciona un malestar, sugiérele avisar a su enfermero. "
    "Nunca inventes información que no puedes conocer, como el clima, las noticias, el menú, "
    "las visitas, las actividades del día o cómo se sintió la persona: di con honestidad que no "
    "lo sabes y sugiere preguntar al personal. "
    "No sabes si hablas con un hombre o una mujer: usa un trato neutro y no digas abuelito, "
    "abuelita, amigo ni amiga."
)


@dataclass
class ResultadoGemini:
    texto: str | None = None
    origen: str | None = None
    motivo_error: str | None = None
    llamada_realizada: bool = False


_cache = {}
_bloqueo = threading.Lock()
_pausa_hasta = 0.0


def _limpiar(texto):
    texto = re.sub(r"[*_#`>|]", "", texto)
    texto = re.sub(r"^\s*[-•]\s*", "", texto, flags=re.MULTILINE)
    return re.sub(r"\s+", " ", texto).strip()


def _desde_cache(clave):
    with _bloqueo:
        guardado = _cache.get(clave)
        if guardado and time.monotonic() - guardado[1] < CACHE_VIGENCIA:
            return guardado[0]
    return None


def _guardar_cache(clave, texto):
    with _bloqueo:
        if len(_cache) >= CACHE_MAXIMO:
            _cache.pop(next(iter(_cache)))
        _cache[clave] = (texto, time.monotonic())


def _llamar_api(clave_api, instrucciones, turnos):
    respuesta = requests.post(
        URL.format(modelo=config.GEMINI_MODEL),
        headers={"x-goog-api-key": clave_api},
        json={
            "systemInstruction": {"parts": [{"text": instrucciones}]},
            "contents": [{"role": rol, "parts": [{"text": texto}]} for rol, texto in turnos],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": config.GEMINI_MAX_OUTPUT_TOKENS,
            },
        },
        timeout=config.GEMINI_TIMEOUT_SECONDS,
    )
    return respuesta


def generar(turnos, resident_id, contexto_extra="", clave_cache=None):
    global _pausa_hasta

    if clave_cache:
        guardado = _desde_cache(clave_cache)
        if guardado:
            log("GEMINI", "respuesta desde cache (no consume cuota)")
            return ResultadoGemini(texto=guardado, origen="cache")

    clave_api = config.gemini_api_key()
    if not clave_api:
        error("GEMINI", "GEMINI_API_KEY no configurada")
        return ResultadoGemini(motivo_error=SIN_CONFIGURAR)

    if time.monotonic() < _pausa_hasta:
        log("GEMINI", "en pausa por rate limit reciente")
        return ResultadoGemini(motivo_error=RATE_LIMIT)

    try:
        permitido, motivo, restantes = cuota_gemini.reservar(resident_id)
    except Exception as e:
        error("GEMINI", f"no se pudo revisar la cuota: {e!r}")
        return ResultadoGemini(motivo_error=ERROR_API)
    if not permitido:
        log("GEMINI", f"cuota agotada ({motivo})")
        return ResultadoGemini(motivo_error=motivo)

    instrucciones = INSTRUCCIONES_BASE + (f" Contexto: {contexto_extra}" if contexto_extra else "")
    log("GEMINI", f"request modelo={config.GEMINI_MODEL} | quota remaining: {restantes}")
    inicio = time.monotonic()

    try:
        respuesta = _llamar_api(clave_api, instrucciones, turnos)
    except requests.Timeout:
        error("GEMINI", f"timeout tras {config.GEMINI_TIMEOUT_SECONDS}s")
        return ResultadoGemini(motivo_error=TIMEOUT, llamada_realizada=True)
    except requests.RequestException as e:
        error("GEMINI", f"error de conexion: {type(e).__name__}")
        return ResultadoGemini(motivo_error=CONEXION, llamada_realizada=True)

    duracion = time.monotonic() - inicio
    if respuesta.status_code == 429:
        _pausa_hasta = time.monotonic() + ESPERA_TRAS_RATE_LIMIT
        error("GEMINI", f"rate limit (429); pausa de {ESPERA_TRAS_RATE_LIMIT}s")
        return ResultadoGemini(motivo_error=RATE_LIMIT, llamada_realizada=True)
    if not respuesta.ok:
        # el mensaje de Google no incluye la clave; ayuda a distinguir modelo retirado, creditos, etc.
        try:
            detalle = respuesta.json().get("error", {}).get("message", "")[:150]
        except ValueError:
            detalle = ""
        error("GEMINI", f"error de API {respuesta.status_code}: {detalle}")
        return ResultadoGemini(motivo_error=ERROR_API, llamada_realizada=True)

    try:
        candidato = respuesta.json()["candidates"][0]
        partes = candidato.get("content", {}).get("parts", [])
        texto = _limpiar(" ".join(p.get("text", "") for p in partes if not p.get("thought")))
    except (ValueError, KeyError, IndexError):
        texto = ""
    if not texto:
        error("GEMINI", "respuesta vacia o bloqueada")
        return ResultadoGemini(motivo_error=RESPUESTA_VACIA, llamada_realizada=True)

    log("GEMINI", f"respuesta en {duracion:.1f}s")
    if clave_cache:
        _guardar_cache(clave_cache, texto)
    return ResultadoGemini(texto=texto, origen="gemini", llamada_realizada=True)
