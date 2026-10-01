from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin.auth as firebase_auth

from app.firebase.connection import db
from app.schemas.comidas import comidacreate
from app.services.comidas import crear_comidas

router=APIRouter()
security=HTTPBearer()

@router.post("/residentes/{residente_id}/comidas")
def registrar_comidas(residente_id:str,datos:comidacreate,credentials:HTTPAuthorizationCredentials=Depends(security)):
    token=credentials.credentials
    
    try:
        usuario=firebase_auth.verify_id_token(token)
        uid_enfermero=usuario["uid"]
        residente=(db.collection("residentes").document(residente_id).get())
        
        if not residente.exists:
            raise HTTPException(
                status_code=400,
                detail="El residente no existe"
            )
            
        #crear registro
        comida_id=crear_comidas(residente_id,uid_enfermero,datos)
        
        return{
            "mensaje":"Datos de comida registrados correctamente",
            "comida_id":comida_id,
            "residente_id":residente_id,
        }
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR EN EL REGISTRO DE COMIDAS",repr(e))
        raise HTTPException(
            status_code=500,
            detail="Error al registrar datos de comida"
        )