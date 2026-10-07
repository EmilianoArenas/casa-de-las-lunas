"""Entiende pedidos de reporte dichos por voz por el dueño.

"Oye Luna, genera un reporte de María López del 1 al 7 de octubre"
  -> residente María López, del 2026-10-01 al 2026-10-07

Si falta el residente o la fecha, devuelve la pregunta que Luna debe hacer.
El frontend junta la respuesta con el pedido anterior y vuelve a llamar.
"""
import re
import unicodedata
from datetime import date, timedelta

MAX_DIAS = 62

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
    "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}
NOMBRES_MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
               "septiembre", "octubre", "noviembre", "diciembre"]

UNIDADES = ["uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve"]
NUMEROS = {
    "primero": 1, "primer": 1, **{u: i for i, u in enumerate(UNIDADES, 1)},
    "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
    "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20,
    "veintiuno": 21, "veintidos": 22, "veintitres": 23, "veinticuatro": 24, "veinticinco": 25,
    "veintiseis": 26, "veintisiete": 27, "veintiocho": 28, "veintinueve": 29, "treinta": 30,
    "treinta y uno": 31,
}

MES = r"(" + "|".join(MESES) + r")"
DIA = r"(?:dia )?(\d{1,2})"
ANIO = r"(?: de(?:l)? (\d{4}))?"

# palabras del pedido que no pueden ser nombre de un residente
PALABRAS_DEL_PEDIDO = {
    "de", "del", "la", "las", "el", "los", "al", "y", "a", "un", "una", "por", "favor", "para",
    "genera", "generar", "generame", "haz", "hazme", "dame", "quiero", "necesito", "puedes",
    "reporte", "reportes", "informe", "pdf", "residente", "senor", "senora", "don", "dona",
    "hoy", "ayer", "semana", "mes", "dia", "dias", "desde", "hasta", "entre",
    *MESES, *NUMEROS,
}

PALABRA_CLAVE = r"^(?:(?:oye|oiga|hey|ey|hola|ok|okey)\s+)?luna\b\s*"


class FechaInvalida(ValueError):
    pass


def normalizar(texto):
    nfkd = unicodedata.normalize("NFKD", (texto or "").lower())
    sin_acentos = "".join(c for c in nfkd if not unicodedata.combining(c))
    texto = " ".join(re.findall(r"[a-z0-9]+", sin_acentos))
    return re.sub(PALABRA_CLAVE, "", texto)


def _numeros_a_cifras(texto):
    # "del uno al siete de octubre" -> "del 1 al 7 de octubre"; "dos mil veintiseis" -> "2026"
    for palabra in sorted(NUMEROS, key=len, reverse=True):
        texto = re.sub(rf"\b{palabra}\b", str(NUMEROS[palabra]), texto)
    return re.sub(r"\b2 mil(?: (\d{1,2}))?\b", lambda m: str(2000 + int(m.group(1) or 0)), texto)


def _fecha(dia, mes, anio):
    try:
        return date(anio, mes, dia)
    except ValueError:
        raise FechaInvalida(f"El {dia} de {NOMBRES_MES[mes - 1]} no existe.")


DIAS_FUTURO_ERROR = 31


def _anio_pasado(dia, mes, hoy):
    # sin año se entiende la fecha mas reciente que ya paso (o es hoy);
    # una fecha de las proximas semanas es un error del pedido, no el año pasado
    fecha = _fecha(dia, mes, hoy.year)
    if fecha <= hoy:
        return fecha
    if (fecha - hoy).days <= DIAS_FUTURO_ERROR:
        raise FechaInvalida("Esa fecha todavía no llega.")
    return _fecha(dia, mes, hoy.year - 1)


def _mes_anterior(anio, mes):
    return (anio - 1, 12) if mes == 1 else (anio, mes - 1)


def _rango_explicito(t, hoy):
    # "del 1 al 7 de octubre", "del 28 de septiembre al 2 de octubre", "entre el 1 y el 7 de octubre"
    m = re.search(
        rf"\b(?:del?|desde el?|entre el?) {DIA}(?: de {MES}{ANIO})? (?:al?|hasta el?|y el?) {DIA} de {MES}{ANIO}",
        t,
    )
    if not m:
        return None
    d1, mes1, a1, d2, mes2, a2 = m.groups()
    d1, d2, mes2 = int(d1), int(d2), MESES[mes2]
    if mes1:
        mes1 = MESES[mes1]
    else:
        # "del 28 al 3 de octubre": el inicio es del mes anterior
        mes1 = _mes_anterior(2000, mes2)[1] if d1 > d2 else mes2

    if a1 or a2:
        anio2 = int(a2 or a1)
        anio1 = int(a1) if a1 else anio2 - (1 if mes1 > mes2 else 0)
    else:
        # el año se elige para que el inicio ya haya pasado; el fin va con el inicio
        anio1 = _anio_pasado(d1, mes1, hoy).year
        anio2 = anio1 + (1 if mes2 < mes1 else 0)
    return _fecha(d1, mes1, anio1), _fecha(d2, mes2, anio2)


def _desde_fecha_hasta_hoy(t, hoy):
    # "desde el 1 de octubre hasta hoy"
    m = re.search(rf"\b(?:del?|desde el?) {DIA} de {MES}{ANIO} (?:al?|hasta) hoy\b", t)
    if not m:
        return None
    d, mes, anio = int(m.group(1)), MESES[m.group(2)], m.group(3)
    inicio = _fecha(d, mes, int(anio)) if anio else _anio_pasado(d, mes, hoy)
    return inicio, hoy


def _rango_sin_mes(t, hoy):
    # "del 1 al 7": del mes actual, o del anterior si todavia no llega
    m = re.search(rf"\b(?:del?|desde el?|entre el?) {DIA} (?:al?|hasta el?|y el?) {DIA}\b(?! de)", t)
    if not m:
        return None
    d1, d2 = int(m.group(1)), int(m.group(2))
    anio, mes = hoy.year, hoy.month
    if _fecha(min(d1, 28), mes, anio) > hoy:
        anio, mes = _mes_anterior(anio, mes)
    return _fecha(d1, mes, anio), _fecha(d2, mes, anio)


def _un_dia(t, hoy):
    # "del 3 de octubre", "el 3 de octubre de 2026"
    m = re.search(rf"\b{DIA} de {MES}{ANIO}", t)
    if not m:
        return None
    d, mes, anio = int(m.group(1)), MESES[m.group(2)], m.group(3)
    fecha = _fecha(d, mes, int(anio)) if anio else _anio_pasado(d, mes, hoy)
    return fecha, fecha


def _relativo(t, hoy):
    lunes = hoy - timedelta(days=hoy.weekday())
    if re.search(r"\b(antier|anteayer|antes de ayer)\b", t):
        dia = hoy - timedelta(days=2)
        return dia, dia
    if re.search(r"\bayer\b", t):
        dia = hoy - timedelta(days=1)
        return dia, dia
    if re.search(r"\bsemana pasada\b", t):
        return lunes - timedelta(days=7), lunes - timedelta(days=1)
    if re.search(r"\besta semana\b", t):
        return lunes, hoy
    if re.search(r"\bultima semana\b", t):
        return hoy - timedelta(days=6), hoy
    if re.search(r"\bmes pasado\b", t):
        primero_este = hoy.replace(day=1)
        fin = primero_este - timedelta(days=1)
        return fin.replace(day=1), fin
    if re.search(r"\beste mes\b", t):
        return hoy.replace(day=1), hoy
    if re.search(r"\bultimo mes\b", t):
        return hoy - timedelta(days=29), hoy
    m = re.search(r"\bultimos? (\d{1,2}) dias\b", t)
    if m:
        return hoy - timedelta(days=int(m.group(1)) - 1), hoy
    m = re.search(rf"\b(?:mes de |de |del mes de ){MES}{ANIO}\b(?! \d)", t)
    if m:
        mes, anio = MESES[m.group(1)], m.group(2)
        anio = int(anio) if anio else (hoy.year if mes <= hoy.month else hoy.year - 1)
        inicio = date(anio, mes, 1)
        siguiente = date(anio + (mes == 12), mes % 12 + 1, 1)
        return inicio, min(siguiente - timedelta(days=1), hoy)
    if re.search(r"\bhoy\b", t):
        return hoy, hoy
    return None


def interpretar_fechas(texto_normalizado, hoy):
    """Devuelve (inicio, fin) o None si no se dijo ninguna fecha. Lanza FechaInvalida."""
    t = _numeros_a_cifras(texto_normalizado)
    for regla in (_rango_explicito, _desde_fecha_hasta_hoy, _rango_sin_mes, _un_dia, _relativo):
        rango = regla(t, hoy)
        if rango:
            inicio, fin = rango
            if inicio > hoy:
                raise FechaInvalida("Esa fecha todavía no llega.")
            fin = min(fin, hoy)
            if inicio > fin:
                raise FechaInvalida("La fecha inicial queda después de la final.")
            if (fin - inicio).days + 1 > MAX_DIAS:
                raise FechaInvalida("Pídeme un periodo de máximo dos meses.")
            return inicio, fin
    return None


def _palabras_nombre(texto):
    return set(normalizar(texto).split()) - PALABRAS_DEL_PEDIDO


def encontrar_residente(texto_normalizado, residentes):
    """Devuelve (residente, candidatos): el residente si queda claro, o los empatados."""
    dichas = set(texto_normalizado.split())
    puntajes = []
    for residente in residentes:
        nombre = _palabras_nombre(residente.get("nombre"))
        apellidos = _palabras_nombre(residente.get("apellidos"))
        coinciden = (nombre | apellidos) & dichas
        if coinciden:
            puntajes.append((len(coinciden), residente))
    if not puntajes:
        return None, []
    mejor = max(p for p, _ in puntajes)
    empatados = [r for p, r in puntajes if p == mejor]
    return (empatados[0], empatados) if len(empatados) == 1 else (None, empatados)


def nombre_completo(residente):
    return f"{residente.get('nombre') or ''} {residente.get('apellidos') or ''}".strip()


def _fecha_hablada(fecha, hoy, con_mes=True):
    texto = str(fecha.day)
    if con_mes:
        texto += f" de {NOMBRES_MES[fecha.month - 1]}"
        if fecha.year != hoy.year:
            texto += f" de {fecha.year}"
    return texto


def periodo_hablado(inicio, fin, hoy):
    if inicio == fin:
        return "de hoy" if inicio == hoy else f"del {_fecha_hablada(inicio, hoy)}"
    mismo_mes = (inicio.year, inicio.month) == (fin.year, fin.month)
    return f"del {_fecha_hablada(inicio, hoy, con_mes=not mismo_mes)} al {_fecha_hablada(fin, hoy)}"


def interpretar(texto, residentes, hoy=None):
    hoy = hoy or date.today()
    t = normalizar(texto)
    resultado = {"listo": False, "residente": None, "fecha_inicio": None, "fecha_fin": None}

    residente, candidatos = encontrar_residente(t, residentes)
    try:
        rango = interpretar_fechas(t, hoy)
    except FechaInvalida as e:
        return {**resultado, "mensaje": f"{e} ¿De qué fechas quieres el reporte?"}

    if residente:
        resultado["residente"] = {"id": residente["id"], "nombre_completo": nombre_completo(residente)}
    if rango:
        resultado["fecha_inicio"], resultado["fecha_fin"] = rango[0].isoformat(), rango[1].isoformat()

    if not residente and len(candidatos) > 1:
        nombres = " o ".join(nombre_completo(c) for c in candidatos[:3])
        mensaje = f"Hay más de un residente con ese nombre: {nombres}. ¿De cuál quieres el reporte?"
    elif not residente and not rango:
        mensaje = "¿De qué residente y de qué fechas quieres el reporte?"
    elif not residente:
        mensaje = "¿De qué residente quieres el reporte? Dime su nombre y apellido."
    elif not rango:
        mensaje = f"¿De qué fechas quieres el reporte de {nombre_completo(residente)}?"
    else:
        resultado["listo"] = True
        mensaje = f"Generando el reporte de {nombre_completo(residente)} {periodo_hablado(*rango, hoy)}."
    return {**resultado, "mensaje": mensaje}
