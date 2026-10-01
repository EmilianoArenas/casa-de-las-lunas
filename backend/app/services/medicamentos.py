from app.firebase.connection import db
from app.services.administracion_medicamentos import fecha_ultima_administracion, calcular_proxima_toma

def obtener_medicamentos(residente_id):

    medicamentos_ref=(
        db.collection("residentes").document(residente_id)
        .collection("medicamentos").stream()
    )

    medicamentos=[]

    for medicamento in medicamentos_ref:
        datos=medicamento.to_dict()

        proxima_toma = calcular_proxima_toma(datos, fecha_ultima_administracion(medicamento))

        medicamentos.append({
             "id": medicamento.id,
            "nombre": datos.get("nombre"),
            "dosis": datos.get("dosis"),
            "via": datos.get("via"),
            "frecuencia": datos.get("frecuencia"),
            "fecha_inicio": datos.get("fecha_inicio"),
            "fecha_termino": datos.get("fecha_termino"),
            "indicaciones": datos.get("indicaciones"),
            "estado": datos.get("estado"),
            "proxima_toma": proxima_toma.isoformat() if proxima_toma else None
        })
    return medicamentos
