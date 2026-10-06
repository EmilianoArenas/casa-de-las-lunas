from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from google.cloud import firestore
from app.firebase.connection import db
from app.services.bitacora import error

COLECCION = "metricas_asistente"

_ejecutor = ThreadPoolExecutor(max_workers=2)


def _escribir(resident_id, intencion, llamo_gemini, error_gemini, origen):
    uno = firestore.Increment(1)
    cambios = {
        "fecha": date.today().isoformat(),
        "total": uno,
        "gemini" if llamo_gemini else "locales": uno,
        "intenciones": {intencion: uno},
        "origenes": {origen: uno},
        "residentes": {resident_id: {"total": uno, **({"gemini": uno} if llamo_gemini else {})}},
    }
    if error_gemini:
        cambios["gemini_errores"] = uno
        cambios["errores"] = {error_gemini: uno}
    db.collection(COLECCION).document(date.today().isoformat()).set(cambios, merge=True)


def registrar(resident_id, intencion, origen, llamo_gemini=False, error_gemini=None):
    def tarea():
        try:
            _escribir(resident_id, intencion, llamo_gemini, error_gemini, origen)
        except Exception as e:
            error("METRICS", f"no se pudo guardar la metrica: {e!r}")

    _ejecutor.submit(tarea)


def _sumar(destino, origen):
    for llave, valor in origen.items():
        if isinstance(valor, dict):
            _sumar(destino.setdefault(llave, {}), valor)
        elif isinstance(valor, (int, float)):
            destino[llave] = destino.get(llave, 0) + valor


def resumen(dias=7):
    hoy = date.today()
    fechas = [(hoy - timedelta(days=i)).isoformat() for i in range(dias)]
    documentos = db.get_all([db.collection(COLECCION).document(f) for f in fechas])

    acumulado = {}
    for documento in documentos:
        if documento.exists:
            datos = documento.to_dict()
            datos.pop("fecha", None)
            _sumar(acumulado, datos)

    total = acumulado.get("total", 0)
    gemini = acumulado.get("gemini", 0)
    return {
        "desde": fechas[-1],
        "hasta": fechas[0],
        "total_consultas": total,
        "resueltas_localmente": acumulado.get("locales", 0),
        "gemini": gemini,
        "gemini_usage_pct": round(100 * gemini / total, 1) if total else 0.0,
        "gemini_errores": acumulado.get("gemini_errores", 0),
        "errores_gemini_por_tipo": acumulado.get("errores", {}),
        "por_origen": acumulado.get("origenes", {}),
        "por_intencion": acumulado.get("intenciones", {}),
        "por_residente": acumulado.get("residentes", {}),
    }
