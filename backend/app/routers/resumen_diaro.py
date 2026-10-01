from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin.auth as firebase_auth

from app.firebase.connection import db
from app.services.resumen_diario import obtener_resumen_diario

router=APIRouter()
security=HTTPBearer()

@router.get("/residentes/{residente_id}/resumen-diario/{fecha}")
def resumen_diario(residente_id:str,fecha:str,credentials:HTTPAuthorizationCredentials=Depends(security)):
    token=credentials.credentials
    
    try:
        firebase_auth.verify_id_token(token)
        residente=(db.collection("residentes").document(residente_id).get())
        
        if not residente.exists:
            raise HTTPException(
                status_code=404,
                detail="El residete no existe"
            )
            
        return obtener_resumen_diario(residente_id,fecha)
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR AL OBTENER EL RESUMEN DIARIO",repr(e))
        raise HTTPException(
            status_code=500,
            detail="error al obtener el resumen diario"
        )