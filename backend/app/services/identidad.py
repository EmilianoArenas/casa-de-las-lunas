import re
import time
from app.firebase.connection import db
from app.services.dictado import MESES
from app.services.portada import buscar_residentes_por_nombre, palabras_normalizadas

ENCONTRADO = "encontrado"
NO_ENCONTRADO = "no_encontrado"
REQUIERE_FECHA = "requiere_fecha_nacimiento"
SIGUE_AMBIGUO = "ambiguo"

MESES_NORMALIZADOS = {mes.replace("é", "e"): i + 1 for i, mes in enumerate(MESES)}
DIAS_EN_PALABRAS = {"primero": 1, "uno": 1}

NOMBRES_VIGENCIA = 300
_nombres_cache = {"leido": 0, "por_id": {}}


def interpretar_fecha_hablada(texto):
    texto = texto or ""
    numerica = re.search(r"\b(\d{1,2})\s*[/-]\s*(\d{1,2})\s*[/-]\s*(\d{4})\b", texto)
    if numerica:
        dia, mes, anio = (int(n) for n in numerica.groups())
        return {"dia": dia, "mes": mes, "anio": anio}

    palabras = palabras_normalizadas(texto)
    fecha = {}
    for i, palabra in enumerate(palabras):
        if palabra in MESES_NORMALIZADOS:
            fecha["mes"] = MESES_NORMALIZADOS[palabra]
            # el dia va antes del mes: "15 de marzo" o "primero de marzo"
            anteriores = palabras[max(0, i - 2):i]
            for anterior in anteriores:
                if anterior in DIAS_EN_PALABRAS:
                    fecha["dia"] = DIAS_EN_PALABRAS[anterior]

    dia_numero = re.search(r"\b(\d{1,2})\s+de\s+[a-záéíóú]+", texto, flags=re.IGNORECASE)
    if dia_numero and "mes" in fecha:
        fecha["dia"] = int(dia_numero.group(1))

    anio = re.search(r"\b(19\d{2}|20\d{2})\b", texto)
    if anio:
        fecha["anio"] = int(anio.group(1))
    return fecha


def _coincide_fecha(fecha_nacimiento, fecha_dicha):
    if not fecha_nacimiento or not fecha_dicha:
        return False
    try:
        anio, mes, dia = (int(p) for p in str(fecha_nacimiento)[:10].split("-"))
    except ValueError:
        return False
    real = {"anio": anio, "mes": mes, "dia": dia}
    return all(real[campo] == valor for campo, valor in fecha_dicha.items())


def resolver_residente(nombre, fecha_nacimiento=None):
    encontrados = buscar_residentes_por_nombre(nombre)

    if not encontrados:
        return NO_ENCONTRADO, None
    if len(encontrados) == 1:
        return ENCONTRADO, encontrados[0]

    if not fecha_nacimiento:
        return REQUIERE_FECHA, None

    fecha_dicha = interpretar_fecha_hablada(fecha_nacimiento)
    if not fecha_dicha:
        return REQUIERE_FECHA, None

    coinciden = [r for r in encontrados if _coincide_fecha(r.get("fecha_nacimiento"), fecha_dicha)]
    if len(coinciden) == 1:
        return ENCONTRADO, coinciden[0]
    if not coinciden:
        return NO_ENCONTRADO, None
    return SIGUE_AMBIGUO, None


def nombres_de_residentes():
    if time.monotonic() - _nombres_cache["leido"] > NOMBRES_VIGENCIA:
        por_id = {}
        for residente in db.collection("residentes").select(["nombre", "apellidos", "es_platilla"]).stream():
            datos = residente.to_dict()
            if datos.get("es_platilla") is True:
                continue
            por_id[residente.id] = set(palabras_normalizadas(datos.get("nombre")))
        _nombres_cache.update(leido=time.monotonic(), por_id=por_id)
    return _nombres_cache["por_id"]
