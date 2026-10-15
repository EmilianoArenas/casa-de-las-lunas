from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin.auth as firebase_auth

from app.firebase.connection import db
from app.schemas.administracion_medicamentos import AdministracionMedicamentoCreate
from app.services.administracion_medicamentos import registrar_administracion, fecha_ultima_administracion, calcular_proxima_toma
from app.services.medicacion import esta_activo

router = APIRouter()
security = HTTPBearer()

@router.post("/residentes/{residente_id}/administracion-medicamentos")
def crear_administracion(residente_id: str,administracion: AdministracionMedicamentoCreate,credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials

    try:
        usuario = firebase_auth.verify_id_token(token)
        uid = usuario["uid"]

        residente = (db.collection("residentes").document(residente_id).get())

        if not residente.exists:
            raise HTTPException(
                status_code=404,
                detail="El residente no existe"
            )

        medicamento = (
            db.collection("residentes")
            .document(residente_id)
            .collection("medicamentos")
            .document(administracion.medicamento_id)
            .get()
        )

        if not medicamento.exists:
            raise HTTPException(
                status_code=404,
                detail="El medicamento no existe"
            )

        # un tratamiento terminado o suspendido ya no se administra (Luna tampoco lo recuerda)
        if not esta_activo(medicamento.to_dict()):
            raise HTTPException(
                status_code=409,
                detail="Este tratamiento ya terminó o está suspendido; no se puede registrar la toma."
            )

        resultado = registrar_administracion(
            residente_id=residente_id,
            medicamento_id=administracion.medicamento_id,
            estado=administracion.estado,
            observaciones=administracion.observaciones,
            id_enfermero=uid
        )

        return {
            "mensaje": "Administración registrada exitosamente",
            "administracion_id": resultado["id"],
            "proxima_toma": resultado["proxima_toma"]
        }

    except HTTPException:
        raise

    except Exception as e:
        print("ERROR AL REGISTRAR ADMINISTRACIÓN:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Error al registrar la administración"
        )
        
@router.get("/residentes/{residente_id}/medicamentos/{medicamento_id}/proxima-toma")
def obtener_proxima_toma(residente_id: str,medicamento_id: str, credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials

    try:
        firebase_auth.verify_id_token(token)

        medicamento = (db.collection("residentes").document(residente_id).collection("medicamentos").document(medicamento_id).get())

        if not medicamento.exists:
            raise HTTPException(
                status_code=404,
                detail="El medicamento no existe"
            )

        proxima_toma = calcular_proxima_toma(medicamento.to_dict(), fecha_ultima_administracion(medicamento))

        return {"proxima_toma": proxima_toma.isoformat() if proxima_toma else None}

    except HTTPException:
        raise

    except Exception as e:
        print("ERROR AL OBTENER PRÓXIMA TOMA:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Error al obtener la próxima toma"
        )