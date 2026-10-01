from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin.auth as firebase_auth

from app.firebase.connection import db
from app.services.medicamentos import obtener_medicamentos

router=APIRouter()
security=HTTPBearer()

@router.get("/residentes/{residente_id}/medicamentos")
def obtener_medicamentos_residente(residente_id:str,credentials:HTTPAuthorizationCredentials=Depends(security)):
    token=credentials.credentials
    
    try:
        #verificar token
        firebase_auth.verify_id_token(token)
        
        residente=(db.collection("residentes").document(residente_id).get())
        
        if not residente.exists:
            raise HTTPException(
                status_code=404,
                detail="El residente no existe"
            )
        
        medicamentos=obtener_medicamentos(residente_id)
        return medicamentos
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR AL MOSTRAR LOS MEDICAMENTOS DEL RESIDENTE",repr(e))
        
        raise HTTPException(
            status_code=500,
            detail="Error al obtener medicamentos"
        )