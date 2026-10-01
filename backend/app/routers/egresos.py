from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin.auth as firebase_auth

from app.firebase.connection import db
from app.schemas.egresos import egresoscreate
from app.services.egresos import crear_egresos

router=APIRouter()
security=HTTPBearer()

@router.post("/residentes/{residente_id}/egresos")
def registrar_egresos(residente_id:str,datos:egresoscreate,credentials:HTTPAuthorizationCredentials=Depends(security)):
    token=credentials.credentials
    
    try:
        usuario=firebase_auth.verify_id_token(token)
        uid_enfermero=usuario["uid"]
        residente=(db.collection("residentes").document(residente_id).get())
        
        if not residente.exists:
            raise HTTPException(
                status_code=404,
                detail="El residente no existe"
            )
            
        #crear registro
        egreso_id=crear_egresos(residente_id,uid_enfermero,datos)
        
        return{
            "mensaje":"Datos de egresos registrados correctamente",
            "egresos_id":egreso_id,
            "residente_id":residente_id,
            "enfermero_id":uid_enfermero
        }
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR EN EL REGISTRO DE EGRESOS",repr(e))
        raise HTTPException(
            status_code=500,
            detail="Error al registrar datos de egresos"
        )