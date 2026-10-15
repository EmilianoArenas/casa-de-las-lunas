from typing import Literal

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin.auth as firebase_auth

from app.services.registros import NoSePuedeDeshacer, deshacer_registro

router = APIRouter()
security = HTTPBearer()


@router.delete("/residentes/{residente_id}/registros/{tipo}/{registro_id}")
def deshacer(residente_id: str, tipo: Literal["salud", "egresos", "comidas", "administracion"],
             registro_id: str, credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        uid = firebase_auth.verify_id_token(credentials.credentials)["uid"]
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido")

    try:
        resultado = deshacer_registro(residente_id, tipo, registro_id, uid)
    except NoSePuedeDeshacer as e:
        raise HTTPException(status_code=409, detail=str(e))
    except Exception as e:
        print("ERROR AL DESHACER EL REGISTRO:", repr(e))
        raise HTTPException(status_code=500, detail="No se pudo deshacer el registro")

    return {"mensaje": "Registro deshecho", **resultado}
