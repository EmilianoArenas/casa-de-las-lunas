from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin.auth as firebase_auth

from app.firebase.connection import db
from app.schemas.residente import ResidenteCreate
from app.services.residente_services import crear_residente
from app.services.estado_dia import obtener_estado_del_dia
from app.services.portada import calcular_proxima_medicacion
router=APIRouter()
security=HTTPBearer()

@router.post("/residentes")
def registrar_residentes(residente:ResidenteCreate,credentials:HTTPAuthorizationCredentials=Depends(security)):
    token = credentials.credentials
    
    try:
        #verificar token
        usuario = firebase_auth.verify_id_token(token)
        uid=usuario["uid"]
        
        #verificar perfil
        dueno=db.collection("dueno").document(uid).get()
        
        if not dueno.exists:
            raise HTTPException(
                status_code=403,
                detail="Solo el dueno puede registrar residentes"
            )
            
        #crer residente
        residente_id=crear_residente(residente)
        return{
            "mensaje":"Residente registrado exitosamente",
            "residente_id":residente_id
        }
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR:", repr(e))
        
        raise HTTPException(
            status_code=500,
            detail="Error al registrar residente"
        )
        
@router.get("/residentes")
def obtener_residentes(credentials:HTTPAuthorizationCredentials=Depends(security)):
    token=credentials.credentials
    try:
        #verificar token
        usuario=firebase_auth.verify_id_token(token)
        
        #obtener
        residetes_ref=db.collection("residentes").stream()
        
        residentes=[]
        
        for residente in residetes_ref:
            datos=residente.to_dict()
            
            #ignorar platillas
            if datos.get("es_platilla") is True:
                continue
            
            residentes.append({
                "id":residente.id,
                "nombre":datos.get("nombre"),
                "apellidos":datos.get("apellidos")
            })
        return residentes
    except Exception as e:
        print("ERROR AL MOSTRAR LOS RESIDENTES",repr(e))
        
        raise HTTPException(
            status_code=500,
            detail="Error al obtener residentes"
        )


@router.get("/residentes/{residente_id}")
def obtener_residente(residente_id:str,credentials:HTTPAuthorizationCredentials=Depends(security)):
    token = credentials.credentials
    try:
        firebase_auth.verify_id_token(token)
        
        residente=(db.collection("residentes").document(residente_id).get())
        if not residente.exists:
            raise HTTPException(
                status_code=404,
                detail="El residente no existe"
            )
            
        datos=residente.to_dict()
        
        return{
            "id": residente.id,
            "nombre": datos.get("nombre"),
            "apellidos": datos.get("apellidos"),
            "fecha_nacimiento": datos.get("fecha_nacimiento"),
            "gustos": datos.get("gustos"),
            "tipo_sangre": datos.get("tipo_sangre"),
            "enfermedad": datos.get("enfermedad"),
            "padecimientos": datos.get("padecimientos"),
            "fecha_ingreso": datos.get("fecha_ingreso")
        }
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR AL OBETNER RESIDENTE PARA LOS DATOS DIARIOS",repr(e))
        raise HTTPException(
            status_code=500,
            detail="Erro al obtener los datos del residente"
        )
        
        
@router.get("/residente-principal")
def obtener_residente_principal():
    try:
        residentes = (
            db.collection("residentes").stream())
        for residente in residentes:
            datos = residente.to_dict()
            return {
                "id": residente.id,
                "nombre": datos.get("nombre"),
                "apellidos": datos.get("apellidos"),
                "fecha_nacimiento": datos.get("fecha_nacimiento"),
                "gustos": datos.get("gustos"),
                "tipo_sangre": datos.get("tipo_sangre"),
                "enfermedad": datos.get("enfermedad"),
                "padecimientos": datos.get("padecimientos"),
                "fecha_ingreso": datos.get("fecha_ingreso")
            }

        raise HTTPException(
            status_code=404,
            detail="No hay residentes registrados"
        )
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR AL OBTENER RESIDENTE PRINCIPAL:",repr(e))

        raise HTTPException(
            status_code=500,
            detail="Error al obtener el residente"
        )
        
@router.get("/residente-principal/estado-del-dia")
def obtener_estado_del_dia_principal():
    try:
        for residente in db.collection("residentes").stream():
            # solo se devuelve una categoria, nunca los valores medidos
            return {"estado": obtener_estado_del_dia(residente.id)}

        raise HTTPException(
            status_code=404,
            detail="No hay residentes registrados"
        )
    except HTTPException:
        raise
    except Exception as e:
        print("ERROR AL OBTENER ESTADO DEL DIA:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Error al obtener el estado del día"
        )


@router.get("/residente-principal/proxima-medicacion")
def obtener_proxima_medicacion():
    try:
        for residente in db.collection("residentes").stream():
            return calcular_proxima_medicacion(residente.id)

        raise HTTPException(
            status_code=404,
            detail="No hay residentes registrados"
        )

    except HTTPException:
        raise

    except Exception as e:
        print("ERROR AL OBTENER PRÓXIMA MEDICACIÓN:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Error al obtener la próxima medicación"
        )