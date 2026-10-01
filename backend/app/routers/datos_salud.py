from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin.auth as firebase_auth

from app.firebase.connection import db
from app.schemas.datosSalud import DatosSaludCreate
from app.services.datosSalud import crear_datos_salud

router=APIRouter()
security=HTTPBearer()

@router.post("/residentes/{residente_id}/salud")
def registrar_datos_salud(residente_id:str,datos:DatosSaludCreate,credentials:HTTPAuthorizationCredentials=Depends(security)):
    token=credentials.credentials
    
    try:
        #verifiar quein esta autentificado
        usuario=firebase_auth.verify_id_token(token)
        uid_enfermero=usuario["uid"]
        
        residente=(db.collection("residentes").document(residente_id).get())
        if not residente.exists:
            raise HTTPException(
                status_code=404,
                detail="El residente no existe"
            )
        #crear registro
        salud_id=crear_datos_salud(residente_id,uid_enfermero,datos)
        
        return{
            "mensaje":"Datos de salud registrados correctamente",
            "salud_id":salud_id,
            "residente_id":residente_id,
            "enfermero_id":uid_enfermero
        }
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR EN EL REGISTRO DE DATOS SALUD",repr(e))
        
        raise HTTPException(
            status_code=500,
            detail="Error al registrar datos de salud"
        )