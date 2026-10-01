from app.firebase.connection import db
from datetime import datetime

def crear_comidas(residente_id,uid_enfermero,datos):
    comidas_ref=(
        db.collection("residentes").document(residente_id)
        .collection("comidas").document()
    )
    
    fecha_hora=datetime.now()
    
    comidas_ref.set({
        "desayuno":datos.desayuno,
        "colacion1":datos.colacion1,
        "comida":datos.comida,
        "colacion2":datos.colacion2,
        "cena":datos.cena,
        "Ingreso_liquido_turno":datos.ingreso_liquido_turno,
        "Ingreso_ensure_turno":datos.ingreso_ensure_turno,
        "fecha_hora":fecha_hora.isoformat(),
        "id_enfermero":uid_enfermero
    })
    
    return comidas_ref.id