from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin.auth as firebase_auth

from app.firebase.connection import db
from app.models.RegistroEnfermero import Enfermero

router=APIRouter()
security=HTTPBearer()

@router.post("/RegistroEnfermero")
def crear_enfermero(enfermero:Enfermero,credentials:HTTPAuthorizationCredentials=Depends(security)):
    token=credentials.credentials
    try:
        usuario=firebase_auth.verify_id_token(token)#verificar que es valido
        uid=usuario["uid"]
        email=usuario.get("email")
        
        db.collection("enfermeros").document(uid).set({
            "nombre":enfermero.nombre,
            "apellidos":enfermero.apellidos,
            "fecha_nacimiento": enfermero.fecha_nacimiento,
            "telefono":enfermero.telefono,
            "email":email,
            "rol":"enfemero"
        })
        return{
            "mensaje":"Enfemero regisrtradoc correctamemte",
            "uid":uid
        }
    except Exception as e:
        print("Error de registro de enfermero",e)
        
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
        