from datetime import date, datetime
from google.cloud import firestore
from app import config
from app.firebase.connection import db

COLECCION = "uso_gemini"
CUOTA_DIARIA = "cuota_diaria"
CUOTA_RESIDENTE = "cuota_residente"


def _documento(fecha=None):
    return db.collection(COLECCION).document((fecha or date.today()).isoformat())


@firestore.transactional
def _reservar(transaccion, referencia, resident_id):
    instantanea = referencia.get(transaction=transaccion)
    datos = instantanea.to_dict() if instantanea.exists else {}
    total = datos.get("total", 0)
    del_residente = datos.get("residentes", {}).get(resident_id, 0)

    if total >= config.MAX_GEMINI_REQUESTS_PER_DAY:
        return False, CUOTA_DIARIA, 0
    if del_residente >= config.MAX_GEMINI_REQUESTS_PER_RESIDENT_PER_DAY:
        return False, CUOTA_RESIDENTE, config.MAX_GEMINI_REQUESTS_PER_DAY - total

    transaccion.set(referencia, {
        "fecha": referencia.id,
        "total": total + 1,
        "residentes": {resident_id: del_residente + 1},
        "actualizado": datetime.now().isoformat(),
    }, merge=True)
    return True, None, config.MAX_GEMINI_REQUESTS_PER_DAY - total - 1


def reservar(resident_id):
    return _reservar(db.transaction(), _documento(), resident_id)


def uso_del_dia(fecha=None):
    instantanea = _documento(fecha).get()
    datos = instantanea.to_dict() if instantanea.exists else {}
    total = datos.get("total", 0)
    return {
        "fecha": (fecha or date.today()).isoformat(),
        "total": total,
        "limite_diario": config.MAX_GEMINI_REQUESTS_PER_DAY,
        "restantes": max(0, config.MAX_GEMINI_REQUESTS_PER_DAY - total),
        "limite_por_residente": config.MAX_GEMINI_REQUESTS_PER_RESIDENT_PER_DAY,
        "por_residente": datos.get("residentes", {}),
    }
