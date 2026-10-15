from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

from google.cloud.firestore_v1.base_query import FieldFilter

from app.firebase.connection import db

_ejecutor = ThreadPoolExecutor(max_workers=8)


def en_paralelo(*funciones):
    futuros = [_ejecutor.submit(funcion) for funcion in funciones]
    return [futuro.result() for futuro in futuros]


def en_segundo_plano(funcion):
    """Empieza la consulta ya y devuelve un futuro: su .result() se pide cuando hace falta."""
    return _ejecutor.submit(funcion)


def dia_siguiente(fecha):
    return (date.fromisoformat(fecha) + timedelta(days=1)).isoformat()


def registros_en_rango(residente_id, coleccion, inicio, fin):
    registros = (
        db.collection("residentes").document(residente_id).collection(coleccion)
        .where(filter=FieldFilter("fecha_hora", ">=", inicio))
        .where(filter=FieldFilter("fecha_hora", "<", fin))
        .stream()
    )

    resultado = []
    for registro in registros:
        datos = registro.to_dict()
        datos["id"] = registro.id
        resultado.append(datos)
    return resultado


def registros_del_dia(residente_id, coleccion, fecha):
    return registros_en_rango(residente_id, coleccion, fecha, dia_siguiente(fecha))


def documentos_por_id(coleccion_ref, ids):
    ids = {i for i in ids if i}
    if not ids:
        return {}
    documentos = db.get_all([coleccion_ref.document(i) for i in ids])
    return {doc.id: doc.to_dict() for doc in documentos if doc.exists}
