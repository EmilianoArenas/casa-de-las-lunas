from datetime import date, timedelta

from app.firebase.connection import db
from app.services.consultas import en_paralelo, registros_en_rango, dia_siguiente, documentos_por_id


def obtener_datos_reporte(residente_id, fecha):
    reportes = obtener_datos_reporte_rango(residente_id, fecha, fecha)
    return reportes[fecha] if reportes else None


def obtener_datos_reporte_rango(residente_id, fecha_inicio, fecha_fin):
    
    fin = dia_siguiente(fecha_fin)

    residente, administraciones, salud, egresos = en_paralelo(
        lambda: db.collection("residentes").document(residente_id).get(),
        lambda: registros_en_rango(residente_id, "administracion_medicamentos", fecha_inicio, fin),
        lambda: registros_en_rango(residente_id, "datos_salud", fecha_inicio, fin),
        lambda: registros_en_rango(residente_id, "egresos", fecha_inicio, fin),
    )

    if not residente.exists:
        return None

    datos_residente = residente.to_dict()

    medicamentos_ref = db.collection("residentes").document(residente_id).collection("medicamentos")
    medicamentos, enfermeros = en_paralelo(
        lambda: documentos_por_id(medicamentos_ref, [a.get("medicamento_id") for a in administraciones]),
        lambda: documentos_por_id(
            db.collection("enfermeros"),
            [r.get("id_enfermero") for r in administraciones + salud + egresos],
        ),
    )

    nombres_enfermeros = {
        uid: f"{datos.get('nombre', '')} {datos.get('apellidos', '')}".strip()
        for uid, datos in enfermeros.items()
    }

    
    medicamentos_administrados = []
    for administracion in administraciones:
        datos_medicamento = medicamentos.get(administracion.get("medicamento_id"))
        if datos_medicamento is None:
            continue

        administracion["nombre"] = datos_medicamento.get("nombre")
        administracion["dosis"] = datos_medicamento.get("dosis")
        administracion["via"] = datos_medicamento.get("via")
        medicamentos_administrados.append(administracion)

    reportes = {}
    dia = date.fromisoformat(fecha_inicio)
    while dia <= date.fromisoformat(fecha_fin):
        fecha = dia.isoformat()
        reportes[fecha] = {
            "fecha": fecha,

            "residente": {
                "nombre": datos_residente.get("nombre"),
                "apellidos": datos_residente.get("apellidos"),
                "fecha_nacimiento": datos_residente.get("fecha_nacimiento"),
                "enfermedad": datos_residente.get("enfermedad"),
            },

            "salud": del_dia(salud, fecha),
            "egresos": del_dia(egresos, fecha),
            "medicamentos": del_dia(medicamentos_administrados, fecha),

            "enfermeros": nombres_enfermeros,
        }
        dia += timedelta(days=1)

    return reportes


def del_dia(registros, fecha):
    return [r for r in registros if r.get("fecha_hora", "").startswith(fecha)]
