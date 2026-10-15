"""Deshacer un registro guardado por error (salud, egresos, comidas o una toma de medicamento).

Solo lo puede deshacer quien lo guardo y solo durante unos minutos: despues el registro ya
forma parte del expediente y se corrige con el dueño.
"""
from datetime import datetime, timedelta

from app.firebase.connection import db
from app.services.administracion_medicamentos import (
    calcular_proxima_toma, obtener_ultima_administracion,
)

MINUTOS_PARA_DESHACER = 10

COLECCIONES = {
    "salud": "datos_salud",
    "egresos": "egresos",
    "comidas": "comidas",
    "administracion": "administracion_medicamentos",
}


class NoSePuedeDeshacer(Exception):
    pass


def deshacer_registro(residente_id, tipo, registro_id, uid, ahora=None):
    """Borra el registro y devuelve {"proxima_toma": ...} si era una toma de medicamento."""
    ahora = ahora or datetime.now()
    registro_ref = (db.collection("residentes").document(residente_id)
                    .collection(COLECCIONES[tipo]).document(registro_id))
    registro = registro_ref.get()
    if not registro.exists:
        raise NoSePuedeDeshacer("Ese registro ya no existe.")

    datos = registro.to_dict()
    if datos.get("id_enfermero") != uid:
        raise NoSePuedeDeshacer("Solo quien guardó el registro puede deshacerlo.")
    guardado = datetime.fromisoformat(datos["fecha_hora"])
    if ahora - guardado > timedelta(minutes=MINUTOS_PARA_DESHACER):
        raise NoSePuedeDeshacer(
            f"Ya pasaron más de {MINUTOS_PARA_DESHACER} minutos; pide al dueño que lo corrija."
        )

    registro_ref.delete()
    if tipo != "administracion":
        return {}

    # la proxima toma se calculaba con esta administracion: se vuelve a la anterior
    medicamento_ref = (db.collection("residentes").document(residente_id)
                       .collection("medicamentos").document(datos["medicamento_id"]))
    anterior = obtener_ultima_administracion(residente_id, datos["medicamento_id"])
    fecha_anterior = anterior.get("fecha_hora") if anterior else None
    medicamento_ref.update({"ultima_administracion": fecha_anterior})

    medicamento = medicamento_ref.get()
    proxima = calcular_proxima_toma(medicamento.to_dict(), fecha_anterior) if medicamento.exists else None
    return {"proxima_toma": proxima.isoformat() if proxima else None}
