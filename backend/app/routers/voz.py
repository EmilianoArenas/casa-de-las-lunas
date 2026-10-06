from typing import Literal

from fastapi import APIRouter, HTTPException, Depends, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import firebase_admin.auth as firebase_auth

from app.firebase.connection import db
from app.routers.residentes import (
    obtener_residente_principal,
    obtener_proxima_medicacion,
    obtener_estado_del_dia_principal,
)
from app.services.dictado import construir_texto
from app.services.dictado import FRASES_FIJAS
from app.services.respuestas import FRASES_FIJAS_ASISTENTE
from app.services.voz import obtener_genero, guardar_genero, sintetizar, audio_de_dictado, precalentar

router = APIRouter()
security = HTTPBearer()


class VozConfig(BaseModel):
    genero: Literal["femenina", "masculina"]


@router.get("/voz/config")
def obtener_configuracion_voz():
    return {"genero": obtener_genero()}


@router.put("/voz/config")
def cambiar_configuracion_voz(config: VozConfig, credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        uid = firebase_auth.verify_id_token(credentials.credentials)["uid"]
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido")

    if not db.collection("dueno").document(uid).get().exists:
        raise HTTPException(status_code=403, detail="Solo el dueno puede cambiar la voz")

    guardar_genero(config.genero)
    precalentar(FRASES_FIJAS + FRASES_FIJAS_ASISTENTE)
    return {"genero": config.genero}


@router.get("/voz/dictado/{dictado_id}/{indice}")
def audio_frase_dictado(dictado_id: str, indice: int):
    try:
        audio = audio_de_dictado(dictado_id, indice)
    except KeyError:
        raise HTTPException(status_code=404, detail="Dictado no encontrado")
    except Exception:
        raise HTTPException(status_code=503, detail="No se pudo sintetizar la frase")

    return Response(content=audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


@router.get("/residente-principal/dictado")
def dictado_residente_principal():
    try:
        residente = obtener_residente_principal()
        medicacion = obtener_proxima_medicacion()
        estado = obtener_estado_del_dia_principal()["estado"]
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR AL PREPARAR EL DICTADO:", repr(e))
        raise HTTPException(status_code=500, detail="Error al preparar el dictado")

    texto = construir_texto(residente, medicacion, estado)
    genero = obtener_genero()

    try:
        audio = sintetizar(texto, genero)
    except Exception as e:
        print("ERROR AL SINTETIZAR LA VOZ:", repr(e))
        audio = None

    return {"texto": texto, "genero": genero, "audio": audio}
