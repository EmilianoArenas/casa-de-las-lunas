from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin.auth as firebase_auth

from app.firebase.connection import db

router = APIRouter()
security = HTTPBearer()


@router.get("/me")
def obtener_usuario(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials

    try:
        usuario = firebase_auth.verify_id_token(token)
        uid = usuario["uid"]

        # es dueño
        dueno = db.collection("dueno").document(uid).get()

        if dueno.exists:
            datos = dueno.to_dict()

            return {
                "uid": uid,
                "rol": "dueno",
                "nombre": datos.get("nombre"),
                "email": datos.get("email")
            }

        # buscar si es enfermero
        enfermero = db.collection("enfermeros").document(uid).get()

        if enfermero.exists:
            datos = enfermero.to_dict()

            return {
                "uid": uid,
                "rol": "enfermero",
                "nombre": datos.get("nombre"),
                "email": datos.get("email")
            }

        raise HTTPException(
            status_code=403,
            detail="Usuario no registrado en el sistema"
        )

    except HTTPException:
        raise

    except Exception as e:
        print("ERROR:", repr(e))

        raise HTTPException(
            status_code=401,
            detail="Token inválido"
        )