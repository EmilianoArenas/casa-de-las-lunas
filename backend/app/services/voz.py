import base64
import os
import re
import threading
import time
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

import firebase_admin
import requests
from google.auth.transport.requests import AuthorizedSession

from app.firebase.connection import db

URL_SINTESIS = "https://texttospeech.googleapis.com/v1/text:synthesize"
URL_VOCES = "https://texttospeech.googleapis.com/v1/voices"
IDIOMA = "es-US"

VOCES = {
    "femenina": "es-US-Chirp3-HD-Aoede",
    "masculina": "es-US-Chirp3-HD-Charon",
}
GENERO_POR_DEFECTO = "femenina"

VELOCIDAD = 0.9
ARCHIVO_API_KEY = Path("credentials/google-tts-api-key.txt")
INTERVALO_MANTENER_CONEXION = 120
_CACHE_MAXIMO = 300
GENERO_VIGENCIA = 300
DICTADO_VIGENCIA = 300

_sesion = None
_cache = {}
_bloqueo = threading.Lock()
_genero = None
_genero_leido = 0
_dictados = {}
# varios hilos: las frases de un dictado se sintetizan a la vez y el precalentado no las bloquea
_ejecutor = ThreadPoolExecutor(max_workers=6)


def _api_key():
    clave = os.environ.get("GOOGLE_TTS_API_KEY", "").strip()
    if not clave and ARCHIVO_API_KEY.exists():
        clave = ARCHIVO_API_KEY.read_text(encoding="utf-8").strip()
    return clave or None


def _cliente():
    global _sesion
    with _bloqueo:
        if _sesion is None:
            clave = _api_key()
            if clave:
                _sesion = requests.Session()
                _sesion.headers["X-Goog-Api-Key"] = clave
            else:
                credencial = firebase_admin.get_app().credential.get_credential()
                _sesion = AuthorizedSession(credencial)
        return _sesion


def _configuracion():
    return db.collection("configuracion").document("voz")


def obtener_genero():
    global _genero, _genero_leido
    if _genero is None or time.monotonic() - _genero_leido > GENERO_VIGENCIA:
        doc = _configuracion().get()
        genero = doc.to_dict().get("genero") if doc.exists else None
        _genero = genero if genero in VOCES else GENERO_POR_DEFECTO
        _genero_leido = time.monotonic()
    return _genero


def guardar_genero(genero):
    global _genero, _genero_leido
    _configuracion().set({"genero": genero}, merge=True)
    _genero = genero
    _genero_leido = time.monotonic()


def sintetizar(texto, genero):
    llave = (texto, genero)
    if llave in _cache:
        return _cache[llave]

    respuesta = _cliente().post(
        URL_SINTESIS,
        json={
            "input": {"text": texto},
            "voice": {"languageCode": IDIOMA, "name": VOCES[genero]},
            "audioConfig": {"audioEncoding": "MP3", "speakingRate": VELOCIDAD},
        },
        timeout=15,
    )
    respuesta.raise_for_status()
    audio = respuesta.json()["audioContent"]

    with _bloqueo:
        if len(_cache) >= _CACHE_MAXIMO:
            _cache.pop(next(iter(_cache)))
        _cache[llave] = audio
    return audio


def _sintetizar_frase(frase, genero, futuro):
    try:
        futuro.set_result(sintetizar(frase, genero))
    except Exception as e:
        print("ERROR AL SINTETIZAR LA VOZ:", repr(e))
        futuro.set_exception(e)


def separar_frases(texto):
    # se sintetiza frase por frase para que la primera suene sin esperar al resto
    frases = [f.strip() for f in re.split(r"(?<=[.!?…])\s+", texto or "") if f.strip()]
    return frases or ([texto.strip()] if texto and texto.strip() else [])


def preparar_dictado(frases):
    genero = obtener_genero()
    futuros = []
    pendientes = []

    for frase in frases:
        futuro = Future()
        audio = _cache.get((frase, genero))
        if audio:
            futuro.set_result(audio)
        else:
            pendientes.append((frase, futuro))
        futuros.append(futuro)

    # la cola es FIFO: la primera frase empieza a sintetizarse antes que las demas
    for frase, futuro in pendientes:
        _ejecutor.submit(_sintetizar_frase, frase, genero, futuro)

    dictado_id = uuid.uuid4().hex
    ahora = time.monotonic()
    with _bloqueo:
        for vencido in [k for k, d in _dictados.items() if ahora - d["creado"] > DICTADO_VIGENCIA]:
            del _dictados[vencido]
        _dictados[dictado_id] = {"creado": ahora, "futuros": futuros}

    return {"id": dictado_id, "frases": frases}


def audio_de_dictado(dictado_id, indice):
    dictado = _dictados.get(dictado_id)
    if dictado is None or not 0 <= indice < len(dictado["futuros"]):
        raise KeyError("Dictado no encontrado")
    return base64.b64decode(dictado["futuros"][indice].result(timeout=20))


def precalentar(frases):
    def tarea():
        try:
            genero = obtener_genero()
            for frase in frases:
                sintetizar(frase, genero)
        except Exception as e:
            print("NO SE PUDIERON PRECALENTAR LAS FRASES:", repr(e))

    _ejecutor.submit(tarea)


def _mantener_conexion():
    while True:
        try:
            _cliente().get(URL_VOCES, params={"languageCode": IDIOMA}, timeout=10)
        except Exception as e:
            print("NO SE PUDO CONECTAR CON GOOGLE TTS:", repr(e))
        time.sleep(INTERVALO_MANTENER_CONEXION)


def iniciar_voz(frases_frecuentes):
    threading.Thread(target=_mantener_conexion, daemon=True).start()
    precalentar(frases_frecuentes)
