from fastapi import APIRouter, HTTPException

from app.services.dictado import construir_frases
from app.services.portada import (
    buscar_residentes_por_nombre,
    obtener_residente_publico,
    calcular_proxima_medicacion,
    resumen_portada,
)
from app.services.consultas import en_paralelo
from app.services.estado_dia import obtener_estado_del_dia
from app.services.voz import preparar_dictado

router = APIRouter()


@router.get("/portada/buscar")
def buscar_residente(nombre: str):
    try:
        encontrados = buscar_residentes_por_nombre(nombre)

        if not encontrados:
            raise HTTPException(
                status_code=404,
                detail="No encontré a nadie con ese nombre."
            )

        if len(encontrados) > 1:
            raise HTTPException(
                status_code=409,
                detail="Hay más de una persona con ese nombre. Di tu nombre y tu apellido."
            )

        resumen = resumen_portada(encontrados[0])

        resumen["dictado"] = preparar_dictado(construir_frases(
            resumen["residente"], resumen["proxima_medicacion"], resumen["estado"]
        ))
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
