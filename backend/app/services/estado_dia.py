from datetime import date, timedelta
import re

from google.cloud.firestore_v1.base_query import FieldFilter

from app.firebase.connection import db


RANGOS = {
    "frecuencia_cardiaca": (60, 100),
    "frecuencia_respiratoria": (12, 24),
    "saturacion_oxigeno": (94, 100),
    "glucosa": (70, 140),
    "temperatura": (35.5, 37.7),
}
SISTOLICA = (90, 139)
DIASTOLICA = (60, 89)


def _numeros(texto):
    return [float(n) for n in re.findall(r"\d+(?:[.,]\d+)?", (texto or "").replace(",", "."))]


def _en_rango(valor, rango):
    return rango[0] <= valor <= rango[1]


def evaluar_signos(registro):
    resultados = []

    for campo, rango in RANGOS.items():
        numeros = _numeros(registro.get(campo))
        if numeros:
            resultados.append(_en_rango(numeros[0], rango))

    tension = _numeros(registro.get("tension_arterial"))
    if len(tension) >= 2:
        resultados.append(
            _en_rango(tension[0], SISTOLICA) and _en_rango(tension[1], DIASTOLICA)
        )

    if not resultados:
        return None
    return all(resultados)


def obtener_estado_del_dia(residente_id):
    hoy = date.today()

    registros = (
        db.collection("residentes").document(residente_id)
        .collection("datos_salud")
        .where(filter=FieldFilter("fecha_hora", ">=", hoy.isoformat()))
        .where(filter=FieldFilter("fecha_hora", "<", (hoy + timedelta(days=1)).isoformat()))
        .order_by("fecha_hora", direction="DESCENDING")
        .limit(1)
        .stream()
    )

    for registro in registros:
        normal = evaluar_signos(registro.to_dict())
        if normal is None:
            break
        return "normal" if normal else "atencion"

    return "sin_datos"
