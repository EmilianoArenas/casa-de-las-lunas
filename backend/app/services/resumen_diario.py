from app.firebase.connection import db
from app.services.consultas import en_paralelo, registros_del_dia, documentos_por_id


def obtener_registros_del_dia(residente_id,coleccion,fecha):
    return registros_del_dia(residente_id,coleccion,fecha)


def completar_administraciones(residente_id, administraciones):
    medicamentos_ref = db.collection("residentes").document(residente_id).collection("medicamentos")
    medicamentos = documentos_por_id(medicamentos_ref, [a.get("medicamento_id") for a in administraciones])

    resultado = []
    for administracion in administraciones:
        medicamento_id = administracion.get("medicamento_id")
        datos_medicamento = medicamentos.get(medicamento_id)

        if datos_medicamento is not None:
            resultado.append({
                "medicamento_id": medicamento_id,
                "nombre": datos_medicamento.get("nombre"),
                "dosis": datos_medicamento.get("dosis"),
                "via": datos_medicamento.get("via"),
                "fecha_hora": administracion.get("fecha_hora"),
                "estado": administracion.get("estado"),
                "observaciones": administracion.get("observaciones")
            })
    return resultado


def obtener_resumen_diario(residente_id, fecha):
    salud, comidas, egresos, administraciones = en_paralelo(
        lambda: obtener_registros_del_dia(residente_id,"datos_salud",fecha),
        lambda: obtener_registros_del_dia(residente_id,"comidas",fecha),
        lambda: obtener_registros_del_dia(residente_id,"egresos",fecha),
        lambda: obtener_registros_del_dia(residente_id,"administracion_medicamentos",fecha),
    )

    return {
        "fecha": fecha,
        "salud": salud,
        "comidas": comidas,
        "egresos": egresos,
        "medicamentos": completar_administraciones(residente_id, administraciones)
    }
