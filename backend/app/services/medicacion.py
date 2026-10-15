from datetime import date, datetime, timedelta
from app.services.administracion_medicamentos import obtener_horas_frecuencia
from app.services.intenciones import normalizar
from app.services.medicamentos import obtener_medicamentos

PALABRAS_COMIDA = ("comida", "comer", "alimento", "desayun", "cena", "ayunas")


def esta_activo(medicamento, hoy=None):
    # suspendido, terminado o con la fecha de termino vencida = ya no es un medicamento del residente
    hoy = hoy or date.today()
    estado = normalizar(medicamento.get("estado"))
    if estado and not estado.startswith("activ"):
        return False
    termino = medicamento.get("fecha_termino")
    return not termino or str(termino)[:10] >= hoy.isoformat()


def medicamentos_activos(resident_id):
    hoy = date.today()
    activos = []
    for medicamento in obtener_medicamentos(resident_id):
        if not medicamento.get("nombre") or not esta_activo(medicamento, hoy):
            continue
        proxima = medicamento.get("proxima_toma")
        activos.append({
            **medicamento,
            "proxima_toma": datetime.fromisoformat(proxima) if proxima else None,
            "horas": obtener_horas_frecuencia(medicamento.get("frecuencia") or ""),
        })
    return activos


def mencionados(medicamentos, texto_normalizado):
    palabras = set(texto_normalizado.split())
    return [m for m in medicamentos if set(normalizar(m["nombre"]).split()[:1]) & palabras]


def filtrar_por_comida(medicamentos, momento):
    resultado = []
    for medicamento in medicamentos:
        indicaciones = normalizar(medicamento.get("indicaciones"))
        if not any(p in indicaciones for p in PALABRAS_COMIDA):
            continue
        es_antes = "antes" in indicaciones or "ayunas" in indicaciones
        es_despues = "despues" in indicaciones or "con " in indicaciones or "al comer" in indicaciones
        if (momento == "antes" and es_antes) or (momento == "despues" and es_despues):
            resultado.append(medicamento)
    return resultado


def proxima(medicamentos):
    con_hora = [m for m in medicamentos if m["proxima_toma"]]
    return min(con_hora, key=lambda m: m["proxima_toma"]) if con_hora else None


def tomas_de_hoy(medicamentos, ahora=None):
    ahora = ahora or datetime.now()
    fin_del_dia = datetime.combine(ahora.date(), datetime.max.time())
    tomas = []
    for medicamento in medicamentos:
        toma, horas = medicamento["proxima_toma"], medicamento["horas"]
        if toma is None or not horas:
            continue
        while toma <= fin_del_dia:
            if toma.date() == ahora.date():
                tomas.append((toma, medicamento))
            toma += timedelta(hours=horas)
    return sorted(tomas, key=lambda t: t[0])
