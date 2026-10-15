import hashlib
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed, wait
from dataclasses import dataclass

import requests

from app import config
from app.firebase.connection import db
from app.services import cuota_gemini
from app.services.bitacora import log, error

URL = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
URL_MODELO = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}"

SIN_CONFIGURAR = "sin_configurar"
RATE_LIMIT = "rate_limit"
TIMEOUT = "timeout"
CONEXION = "conexion"
SATURADO = "saturado"
ERROR_API = "error_api"
RESPUESTA_VACIA = "respuesta_vacia"
# fallas pasajeras de Google: vale la pena un segundo intento
REINTENTABLES = {TIMEOUT, CONEXION, SATURADO}
ESPERA_TRAS_RATE_LIMIT = 60
CACHE_VIGENCIA = 7 * 24 * 3600
CACHE_MAXIMO = 200
COLECCION_CACHE = "cache_gemini"
INTERVALO_MANTENER_CONEXION = 120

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
# una sola conexion abierta con Google: abrir una nueva (TLS) en cada pregunta costaba mas de un segundo
_sesion = requests.Session()
_ejecutor = ThreadPoolExecutor(max_workers=8)


def _limpiar(texto):
    texto = re.sub(r"[*_#`>|]", "", texto)
    texto = re.sub(r"^\s*[-•]\s*", "", texto, flags=re.MULTILINE)
    return re.sub(r"\s+", " ", texto).strip()


def _id_cache(clave):
    return hashlib.sha1(repr(clave).encode("utf-8")).hexdigest()


def _leer_cache_persistente(clave):
    documento = db.collection(COLECCION_CACHE).document(_id_cache(clave)).get()
    if not documento.exists:
        return None
    datos = documento.to_dict()
    if time.time() - datos.get("creado", 0) > CACHE_VIGENCIA:
        return None
    return datos.get("texto")


def _guardar_cache_persistente(clave, texto):
    db.collection(COLECCION_CACHE).document(_id_cache(clave)).set({
        "clave": [str(parte) for parte in clave],
        "texto": texto,
        "creado": time.time(),
    })


def _guardar_en_memoria(clave, texto, creado):
    with _bloqueo:
        if len(_cache) >= CACHE_MAXIMO:
            _cache.pop(next(iter(_cache)))
        _cache[clave] = (texto, creado)


def _desde_cache(clave):
    with _bloqueo:
        guardado = _cache.get(clave)
        if guardado and time.time() - guardado[1] < CACHE_VIGENCIA:
            return guardado[0]

    # en Firestore sobrevive a cada despliegue y lo comparten todas las instancias
    try:
        texto = _leer_cache_persistente(clave)
    except Exception as e:
        error("GEMINI", f"no se pudo leer el cache guardado: {e!r}")
        return None
    if texto:
        _guardar_en_memoria(clave, texto, time.time())
    return texto


def _guardar_cache(clave, texto):
    _guardar_en_memoria(clave, texto, time.time())

    def tarea():
        try:
            _guardar_cache_persistente(clave, texto)
        except Exception as e:
            error("GEMINI", f"no se pudo guardar el cache: {e!r}")

    _ejecutor.submit(tarea)


def _llamar_api(clave_api, instrucciones, turnos, modelo):
    respuesta = _sesion.post(
        URL.format(modelo=modelo),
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


def _una_llamada(clave_api, instrucciones, turnos, modelo):
    global _pausa_hasta
    inicio = time.monotonic()

    try:
        respuesta = _llamar_api(clave_api, instrucciones, turnos, modelo)
    except requests.Timeout:
        error("GEMINI", f"{modelo}: timeout tras {config.GEMINI_TIMEOUT_SECONDS}s")
        return ResultadoGemini(motivo_error=TIMEOUT, llamada_realizada=True)
    except requests.RequestException as e:
        error("GEMINI", f"{modelo}: error de conexion: {type(e).__name__}")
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
        error("GEMINI", f"{modelo}: error de API {respuesta.status_code}: {detalle}")
        motivo = SATURADO if respuesta.status_code >= 500 else ERROR_API
        return ResultadoGemini(motivo_error=motivo, llamada_realizada=True)

    try:
        candidato = respuesta.json()["candidates"][0]
        partes = candidato.get("content", {}).get("parts", [])
        texto = _limpiar(" ".join(p.get("text", "") for p in partes if not p.get("thought")))
    except (ValueError, KeyError, IndexError):
        texto = ""
    if not texto:
        error("GEMINI", f"{modelo}: respuesta vacia o bloqueada")
        return ResultadoGemini(motivo_error=RESPUESTA_VACIA, llamada_realizada=True)

    log("GEMINI", f"{modelo} respondio en {duracion:.1f}s")
    return ResultadoGemini(texto=texto, origen="gemini", llamada_realizada=True)


def _con_segundo_intento(clave_api, instrucciones, turnos):
    """Si el modelo principal falla por saturacion o tarda mas de lo normal, se lanza un
    segundo intento sin cancelar el primero y se usa la primera respuesta valida."""
    primero = _ejecutor.submit(_una_llamada, clave_api, instrucciones, turnos, config.GEMINI_MODEL)
    terminados, _ = wait([primero], timeout=config.GEMINI_SEGUNDO_INTENTO_SECONDS)
    if terminados and primero.result().motivo_error not in REINTENTABLES:
        return primero.result()

    # si el principal ya fallo se prueba otro modelo; si solo va lento, el mismo suele ganar
    modelo = config.GEMINI_MODEL_RESPALDO if terminados else config.GEMINI_MODEL
    log("GEMINI", f"segundo intento con {modelo}")
    segundo = _ejecutor.submit(_una_llamada, clave_api, instrucciones, turnos, modelo)

    resultado = None
    for futuro in as_completed([primero, segundo]):
        resultado = futuro.result()
        if resultado.texto:
            return resultado
    return resultado


def generar(turnos, resident_id, contexto_extra="", clave_cache=None):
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
    resultado = _con_segundo_intento(clave_api, instrucciones, turnos)

    if resultado.texto and clave_cache:
        _guardar_cache(clave_cache, resultado.texto)
    return resultado


def _mantener_conexion():
    # una consulta ligera (no genera texto ni gasta cuota) para que la conexion siga abierta
    while True:
        clave_api = config.gemini_api_key()
        if clave_api:
            try:
                _sesion.get(URL_MODELO.format(modelo=config.GEMINI_MODEL),
                            headers={"x-goog-api-key": clave_api}, timeout=10)
            except Exception as e:
                error("GEMINI", f"no se pudo mantener la conexion: {type(e).__name__}")
        time.sleep(INTERVALO_MANTENER_CONEXION)


def iniciar():
    threading.Thread(target=_mantener_conexion, daemon=True).start()
