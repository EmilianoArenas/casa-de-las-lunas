import secrets
import threading
from datetime import datetime, timedelta
from google.cloud.firestore_v1.base_query import FieldFilter
from app import config
from app.firebase.connection import db
from app.services.bitacora import log, error

COLECCION = "sesiones_asistente"
MAX_TURNOS_MEMORIA = 3
MAX_CARACTERES_TURNO = 300


def _coleccion():
    return db.collection(COLECCION)


def _vencida(sesion, ahora):
    ultima = datetime.fromisoformat(sesion["last_activity"])
    return ahora - ultima > timedelta(minutes=config.SESSION_TIMEOUT_MINUTES)


def _limpiar_vencidas(ahora):
    limite = (ahora - timedelta(minutes=config.SESSION_TIMEOUT_MINUTES)).isoformat()
    try:
        vencidas = _coleccion().where(filter=FieldFilter("last_activity", "<", limite)).limit(50).stream()
        for sesion in vencidas:
            sesion.reference.delete()
    except Exception as e:
        error("SESSION", f"no se pudieron limpiar sesiones vencidas: {e!r}")


def crear_sesion(resident_id):
    ahora = datetime.now()
    # la limpieza no debe retrasar la bienvenida del residente
    threading.Thread(target=_limpiar_vencidas, args=(ahora,), daemon=True).start()

    session_id = secrets.token_urlsafe(24)
    _coleccion().document(session_id).set({
        "resident_id": resident_id,
        "created_at": ahora.isoformat(),
        "last_activity": ahora.isoformat(),
        "contexto": {},
    })
    log("SESSION", f"sesion creada para residente {resident_id}")
    return session_id


def obtener_sesion(session_id):
    if not session_id:
        return None
    documento = _coleccion().document(session_id).get()
    if not documento.exists:
        return None

    sesion = documento.to_dict()
    if _vencida(sesion, datetime.now()):
        documento.reference.delete()
        log("SESSION", "sesion expirada por inactividad")
        return None

    sesion["session_id"] = session_id
    return sesion


def guardar_contexto(session_id, contexto):
    _coleccion().document(session_id).update({
        "contexto": contexto,
        "last_activity": datetime.now().isoformat(),
    })


def agregar_turno(contexto, pregunta, respuesta, intencion):
    turnos = list(contexto.get("turnos", []))
    turnos.append({
        "intencion": intencion,
        "pregunta": pregunta[:MAX_CARACTERES_TURNO],
        "respuesta": respuesta[:MAX_CARACTERES_TURNO],
    })
    contexto["turnos"] = turnos[-MAX_TURNOS_MEMORIA:]
    return contexto


def cerrar_sesion(session_id):
    if session_id:
        _coleccion().document(session_id).delete()
        log("SESSION", "sesion cerrada")
