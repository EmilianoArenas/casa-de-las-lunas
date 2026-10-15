import re
import threading
import time
import unicodedata

from app.firebase.connection import db
from app.services.administracion_medicamentos import (fecha_ultima_administracion, calcular_proxima_toma)
from app.services.consultas import en_paralelo
from app.services.estado_dia import obtener_estado_del_dia

PALABRAS_IGNORADAS = {
    "hola", "soy", "yo", "me", "llamo", "mi", "nombre", "es", "el", "la",
    "buenos", "buenas", "dias", "tardes", "noches",
    "senor", "senora", "senorita", "don", "dona",
    # muletillas que el reconocimiento de voz deja en la frase ("pues soy Maria, mucho gusto")
    "pues", "este", "eh", "ah", "mmm", "bueno", "ok", "oye", "luna", "aqui", "habla",
    "mucho", "gusto", "gracias", "por", "favor", "que", "tal", "como", "estas",
}


def palabras_normalizadas(texto):
    #minusculas y sin acentos para que "María" y "maria" coincidan
    nfkd = unicodedata.normalize("NFKD", (texto or "").lower())
    sin_acentos = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.findall(r"[a-z]+", sin_acentos)


def datos_publicos(residente_id, datos):
    return {
        "id": residente_id,
        "nombre": datos.get("nombre"),
        "apellidos": datos.get("apellidos"),
        "fecha_nacimiento": datos.get("fecha_nacimiento"),
        "gustos": datos.get("gustos"),
    }


RESIDENTES_VIGENCIA = 60
_residentes_cache = {"leido": 0.0, "lista": [], "recargando": False}
_residentes_bloqueo = threading.Lock()


def _leer_residentes():
    lista = []
    for residente in db.collection("residentes").stream():
        datos = residente.to_dict()
        if datos.get("es_platilla") is True:
            continue
        nombre_completo = f"{datos.get('nombre') or ''} {datos.get('apellidos') or ''}"
        lista.append((set(palabras_normalizadas(nombre_completo)), datos_publicos(residente.id, datos)))
    return lista


def _recargar_en_segundo_plano():
    try:
        lista = _leer_residentes()
        with _residentes_bloqueo:
            _residentes_cache.update(lista=lista, leido=time.monotonic())
    except Exception as e:
        print("NO SE PUDO RECARGAR LA LISTA DE RESIDENTES:", repr(e))
    finally:
        _residentes_cache["recargando"] = False


def _residentes(forzar=False):
    # leer toda la coleccion en cada intento hacia lenta la identificacion por voz
    with _residentes_bloqueo:
        if forzar or not _residentes_cache["leido"]:
            _residentes_cache.update(lista=_leer_residentes(), leido=time.monotonic())
        elif (time.monotonic() - _residentes_cache["leido"] > RESIDENTES_VIGENCIA
              and not _residentes_cache["recargando"]):
            # vencida: se responde con la lista anterior y se actualiza sin hacer esperar a nadie
            _residentes_cache["recargando"] = True
            threading.Thread(target=_recargar_en_segundo_plano, daemon=True).start()
        return _residentes_cache["lista"]


def precargar_residentes():
    threading.Thread(target=_residentes, daemon=True).start()


def residentes_publicos(forzar=False):
    """Residentes (sin plantillas) con sus datos publicos, desde el mismo cache de la portada."""
    return [dict(publico) for _, publico in _residentes(forzar)]


def buscar_residentes_por_nombre(texto):
    palabras = [p for p in palabras_normalizadas(texto) if p not in PALABRAS_IGNORADAS]
    if not palabras:
        return []

    def buscar(lista):
        return [dict(publico) for nombres, publico in lista if all(p in nombres for p in palabras)]

    encontrados = buscar(_residentes())
    if not encontrados:
        # puede ser un residente recien registrado: se vuelve a leer antes de decir que no existe
        encontrados = buscar(_residentes(forzar=True))
    return encontrados


def obtener_residente_publico(residente_id):
    # el asistente lo pide en cada pregunta: primero el cache, luego Firestore
    for _, publico in _residentes():
        if publico["id"] == residente_id:
            return dict(publico)
    residente = db.collection("residentes").document(residente_id).get()
    if not residente.exists:
        return None
    return datos_publicos(residente.id, residente.to_dict())


def calcular_proxima_medicacion(residente_id):
    medicamentos = (db.collection("residentes").document(residente_id).collection("medicamentos").stream())

    mejor_medicamento = None
    mejor_fecha = None

    for medicamento in medicamentos:
        datos = medicamento.to_dict()

        proxima_toma = calcular_proxima_toma(datos, fecha_ultima_administracion(medicamento))
        if proxima_toma is None:
            continue

        if mejor_fecha is None or proxima_toma < mejor_fecha:
            mejor_fecha = proxima_toma
            mejor_medicamento = {
                "medicamento": datos.get("nombre"),
                "dosis": datos.get("dosis"),
                "proxima_toma": proxima_toma.isoformat()
            }

    return mejor_medicamento or {
        "medicamento": None,
        "dosis": None,
        "proxima_toma": None
    }


def resumen_portada(residente):
    proxima_medicacion, estado = en_paralelo(
        lambda: calcular_proxima_medicacion(residente["id"]),
        lambda: obtener_estado_del_dia(residente["id"]),
    )
    return {
        "residente": residente,
        "proxima_medicacion": proxima_medicacion,
        "estado": estado,
    }
