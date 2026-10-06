from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.services import identidad
from app.services.bitacora import log
from app.services.dictado import construir_frases
from app.services.identidad import resolver_residente
from app.services.respuestas import PIDE_FECHA_NACIMIENTO, SIGUE_AMBIGUO
from app.services.sesiones import crear_sesion
from app.services.portada import (
    obtener_residente_publico,
    calcular_proxima_medicacion,
    resumen_portada,
)
from app.services.consultas import en_paralelo
from app.services.estado_dia import obtener_estado_del_dia
from app.services.voz import preparar_dictado

router = APIRouter()


@router.get("/portada/buscar")
def buscar_residente(nombre: str, fecha_nacimiento: str | None = None):
    try:
        # la identidad se resuelve a un solo resident_id antes de leer cualquier dato personal
        estado, residente = resolver_residente(nombre, fecha_nacimiento)

        if estado == identidad.NO_ENCONTRADO:
            raise HTTPException(
                status_code=404,
                detail="No encontré a nadie con ese nombre."
            )

        if estado == identidad.REQUIERE_FECHA:
            log("SESSION", "nombre duplicado: se pide fecha de nacimiento")
            return JSONResponse(status_code=409, content={
                "detail": PIDE_FECHA_NACIMIENTO,
                "requiere": "fecha_nacimiento",
            })

        if estado == identidad.SIGUE_AMBIGUO:
            raise HTTPException(status_code=409, detail=SIGUE_AMBIGUO)

        resumen = resumen_portada(residente)

        resumen["dictado"] = preparar_dictado(construir_frases(
            resumen["residente"], resumen["proxima_medicacion"], resumen["estado"]
        ))

        # la sesion del asistente queda atada a este resident_id
        try:
            resumen["sesion_id"] = crear_sesion(residente["id"])
            log("SESSION", f"resident identified: {residente['id']}")
        except Exception as e:
            print("NO SE PUDO CREAR LA SESION DEL ASISTENTE:", repr(e))
            resumen["sesion_id"] = None
        return resumen
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR AL BUSCAR RESIDENTE EN LA PORTADA:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="No pude buscar tu información."
        )


@router.get("/portada/{residente_id}/dictado")
def dictado_residente(residente_id: str):
    try:
        residente, medicacion, estado = en_paralelo(
            lambda: obtener_residente_publico(residente_id),
            lambda: calcular_proxima_medicacion(residente_id),
            lambda: obtener_estado_del_dia(residente_id),
        )
        if residente is None:
            raise HTTPException(status_code=404, detail="El residente no existe")

        return preparar_dictado(construir_frases(residente, medicacion, estado))
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR AL PREPARAR EL DICTADO:", repr(e))
        raise HTTPException(status_code=500, detail="Error al preparar el dictado")
