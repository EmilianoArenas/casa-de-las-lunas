from app.firebase.connection import db
from datetime import datetime

def crear_datos_salud(residente_id,uid_enfermero,datos):
    salud_ref = (
        db.collection("residentes").document(residente_id)
        .collection("datos_salud").document()
    )
    
    fecha_hora=datetime.now()
    
    salud_ref.set({
        "frecuencia_cardiaca": datos.frecuencia_cardiaca,
        "frecuencia_respiratoria": datos.frecuencia_respiratoria,
        "tension_arterial": datos.tension_arterial,
        "saturacion_oxigeno": datos.saturacion_oxigeno,
        "glucosa": datos.glucosa,
        "temperatura": datos.temperatura,
        "comentarios": datos.comentarios,
        "turno": datos.turno,
        "fecha_hora":fecha_hora.isoformat(),
        "id_enfermero": uid_enfermero
    })
    
    return salud_ref.id