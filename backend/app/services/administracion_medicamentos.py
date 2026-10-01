from datetime import datetime,timedelta
from google.cloud.firestore_v1.base_query import FieldFilter
from app.firebase.connection import db
import re

def obtener_horas_frecuencia(frecuencia):
    coincidencia = re.search(
        r"cada\s+(\d+)\s*horas?",
        frecuencia.lower()
    )

    if not coincidencia:
        return None

    return int(coincidencia.group(1))


def registrar_administracion(residente_id,medicamento_id,estado,observaciones,id_enfermero):
    medicamento_ref =(db.collection("residentes").document(residente_id).collection("medicamentos").document(medicamento_id))

    medicamento = medicamento_ref.get()

    if not medicamento.exists:
        raise Exception("El medicamento no existe")

    datos_medicamento = medicamento.to_dict()
    frecuencia = datos_medicamento.get("frecuencia", "")
    fecha_hora = datetime.now()
    horas = obtener_horas_frecuencia(frecuencia)

    if horas is not None:
        proxima_toma = fecha_hora + timedelta(hours=horas)
        proxima_toma = proxima_toma.isoformat()
    else:
        proxima_toma = None
    
    
    administracion_ref=(db.collection("residentes").document(residente_id).collection("administracion_medicamentos").document())

    lote = db.batch()
    lote.set(administracion_ref, {
        "medicamento_id": medicamento_id,
        "fecha_hora": fecha_hora.isoformat(),
        "id_enfermero": id_enfermero,
        "estado": estado,
        "observaciones": observaciones
    })
    lote.update(medicamento_ref, {"ultima_administracion": fecha_hora.isoformat()})
    lote.commit()

    return {"id": administracion_ref.id,"proxima_toma": proxima_toma}

def obtener_ultima_administracion(residente_id, medicamento_id):
    administraciones = (
        db.collection("residentes")
        .document(residente_id)
        .collection("administracion_medicamentos")
        .where(filter=FieldFilter("medicamento_id", "==", medicamento_id))
        .stream()
    )

    ultima = None

    for administracion in administraciones:
        datos = administracion.to_dict()
        if ultima is None:
            ultima = datos
        elif datos.get("fecha_hora", "") > ultima.get("fecha_hora", ""):
            ultima = datos

    return ultima


def fecha_ultima_administracion(medicamento):
    """Recibe el documento del medicamento. Usa el campo guardado al registrar;
    los medicamentos anteriores a ese campo lo calculan una sola vez y lo guardan."""
    datos = medicamento.to_dict()
    if "ultima_administracion" in datos:
        return datos["ultima_administracion"]

    residente_id = medicamento.reference.parent.parent.id
    ultima = obtener_ultima_administracion(residente_id, medicamento.id)
    fecha = ultima.get("fecha_hora") if ultima else None
    medicamento.reference.update({"ultima_administracion": fecha})
    return fecha


def calcular_proxima_toma(datos_medicamento, fecha_ultima):
    """Devuelve un datetime con la proxima toma, o None si no se puede calcular."""
    if not fecha_ultima:
        return None

    horas = obtener_horas_frecuencia(datos_medicamento.get("frecuencia", ""))
    if horas is None:
        return None

    return datetime.fromisoformat(fecha_ultima) + timedelta(hours=horas)
