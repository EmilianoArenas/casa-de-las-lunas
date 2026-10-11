import base64
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
import firebase_admin.auth as firebase_auth
from app.firebase.connection import db
from app.services import asistente, cuota_gemini, metricas, sesiones
from app.services.bitacora import log, error
from app.services.respuestas import FRASES_LUNA, NO_ENTENDI
from app.services.voz import obtener_genero, preparar_dictado, separar_frases, sintetizar

router = APIRouter()
security = HTTPBearer()


class Pregunta(BaseModel):
    sesion_id: str = Field(min_length=10, max_length=100)
    texto: str = Field(max_length=1000)


def _audio(texto):
    log("TTS", "generating audio")
    try:
        return sintetizar(texto, obtener_genero())
    except Exception as e:
        # sin audio el frontend usa la voz del navegador
        error("TTS", f"no se pudo sintetizar: {e!r}")
        return None


@router.post("/asistente/preguntar")
def preguntar(pregunta: Pregunta):
    try:
        resultado = asistente.responder(pregunta.sesion_id, pregunta.texto)
    except Exception as e:
        error("ASSISTANT", f"error al responder: {e!r}")
        resultado = {"texto": NO_ENTENDI, "intencion": None, "origen": "respaldo",
                     "alerta": False, "terminar": False, "sesion_activa": True, "seguir_escuchando": True}

    # se contesta sin esperar la voz: las frases se sintetizan en segundo plano
    # y el frontend reproduce la primera en cuanto esta lista
    try:
        resultado["dictado"] = preparar_dictado(separar_frases(resultado["texto"]))
    except Exception as e:
        error("TTS", f"no se pudo preparar el dictado: {e!r}")
        resultado["dictado"] = None
    return resultado


@router.delete("/asistente/sesion/{sesion_id}")
def terminar_sesion(sesion_id: str):
    try:
        sesiones.cerrar_sesion(sesion_id)
    except Exception as e:
        error("SESSION", f"no se pudo cerrar la sesion: {e!r}")
    return {"ok": True}


@router.get("/asistente/audio/{clave}")
def audio_frase_luna(clave: str):
    texto = FRASES_LUNA.get(clave.replace("-", "_"))
    if texto is None:
        raise HTTPException(status_code=404, detail="Frase no encontrada")
    audio = _audio(texto)
    if audio is None:
        raise HTTPException(status_code=503, detail="No se pudo sintetizar la frase")
    return Response(content=base64.b64decode(audio), media_type="audio/mpeg",
                    headers={"Cache-Control": "no-store"})


def _verificar_personal(credentials):
    try:
        uid = firebase_auth.verify_id_token(credentials.credentials)["uid"]
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido")
    if not (db.collection("dueno").document(uid).get().exists
            or db.collection("enfermeros").document(uid).get().exists):
        raise HTTPException(status_code=403, detail="Solo el personal puede ver las métricas")


@router.get("/asistente/metricas")
def ver_metricas(dias: int = 7, credentials: HTTPAuthorizationCredentials = Depends(security)):
    _verificar_personal(credentials)
    dias = max(1, min(dias, 90))
    try:
        return {**metricas.resumen(dias), "cuota_gemini_hoy": cuota_gemini.uso_del_dia()}
    except Exception as e:
        error("METRICS", f"no se pudieron leer las metricas: {e!r}")
        raise HTTPException(status_code=500, detail="No se pudieron leer las métricas")
