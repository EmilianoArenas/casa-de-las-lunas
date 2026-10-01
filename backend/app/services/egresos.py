from app.firebase.connection import db
from datetime import datetime

def crear_egresos(residente_id,uid_enfermero,datos):
    egresos_ref=(
        db.collection("residentes").document(residente_id)
        .collection("egresos").document()
    )
    
    fecha_hora=datetime.now()
    
    egresos_ref.set({
        "orina":datos.orina,
        "heces":datos.heces,
        "vomito":datos.vomito,
        "turno":datos.turno,
        "fecha_hora":fecha_hora.isoformat(),
        "id_enfermero":uid_enfermero
    })
    
    return egresos_ref.id