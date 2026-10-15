from datetime import datetime
import re



DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
    "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]
HORAS = [
    "las doce", "la una", "las dos", "las tres", "las cuatro", "las cinco",
    "las seis", "las siete", "las ocho", "las nueve", "las diez", "las once",
]

MENSAJES_ESTADO = {
    "normal": "Hoy estás muy fuerte.",
    "atencion": "Tu enfermero está pendiente de ti.",
    "sin_datos": "Todavía no se han revisado tus signos de hoy.",
}


UNIDADES = {
    "mg": "miligramos",
    "mcg": "microgramos",
    "g": "gramos",
    "ml": "mililitros",
    "ui": "unidades internacionales",
}


def dosis_hablada(dosis):
    return re.sub(
        r"(\d+(?:[.,]\d+)?)\s*(mg|mcg|ml|ui|g)\b",
        lambda m: f"{m.group(1)} {UNIDADES[m.group(2).lower()]}",
        dosis,
        flags=re.IGNORECASE,
    )


def saludo(ahora):
    if ahora.hour < 12:
        return "Buenos días"
    if ahora.hour < 19:
        return "Buenas tardes"
    return "Buenas noches"


def fecha_hablada(ahora):
    return f"{DIAS[ahora.weekday()]} {ahora.day} de {MESES[ahora.month - 1]}"


def hora_hablada(momento):
    hora12 = momento.hour % 12
    minutos = momento.minute

    if momento.hour == 12 and minutos == 0:
        return "mediodía"

    if minutos == 45:
        hora_texto = f"{HORAS[(hora12 + 1) % 12]} menos cuarto"
    else:
        hora_texto = HORAS[hora12]
        if minutos == 15:
            hora_texto += " y cuarto"
        elif minutos == 30:
            hora_texto += " y media"
        elif minutos != 0:
            hora_texto += f" y {minutos}"

    if momento.hour < 6:
        momento_dia = "de la madrugada"
    elif momento.hour < 12:
        momento_dia = "de la mañana"
    elif momento.hour < 19:
        momento_dia = "de la tarde"
    else:
        momento_dia = "de la noche"

    if minutos == 0:
        hora_texto += " en punto"
    return f"{hora_texto} {momento_dia}"


def gustos_hablado(gustos):
    coincidencia = re.match(r"^\s*(?:me|le)\s+(gusta|gustan)\s+(.+)", gustos, flags=re.IGNORECASE)
    if coincidencia:
        verbo, resto = coincidencia.groups()
        return f"te {verbo.lower()} {resto.strip()}"
    return f"te gusta {gustos.strip()}"


# la misma forma de decir cuando le toca la medicina en la bienvenida y en las respuestas de Luna
def cuando_hablado(momento, ahora):
    if momento.date() == ahora.date():
        return f"a {hora_hablada(momento)}"
    if (momento.date() - ahora.date()).days == 1:
        return f"mañana a {hora_hablada(momento)}"
    return f"el {fecha_hablada(momento)} a {hora_hablada(momento)}"


def calcular_edad(fecha_nacimiento, ahora):
    nacimiento = datetime.fromisoformat(fecha_nacimiento)
    edad = ahora.year - nacimiento.year
    if (ahora.month, ahora.day) < (nacimiento.month, nacimiento.day):
        edad -= 1
    return edad


SIN_MEDICINA = "Por ahora no tienes ninguna medicina pendiente."
FRASES_FIJAS = [SIN_MEDICINA, *MENSAJES_ESTADO.values()]


def construir_texto(residente, medicacion, estado, ahora=None):
    return " ".join(construir_frases(residente, medicacion, estado, ahora))


def construir_frases(residente, medicacion, estado, ahora=None):
    ahora = ahora or datetime.now()

    frases = [
        f"{saludo(ahora)}, {residente['nombre']}.",
        f"Hoy es {fecha_hablada(ahora)}.",
    ]

    if medicacion and medicacion.get("proxima_toma"):
        toma = datetime.fromisoformat(medicacion["proxima_toma"])
        medicina = medicacion["medicamento"]
        if medicacion.get("dosis"):
            medicina += f", {dosis_hablada(medicacion['dosis'])}"
        if toma < ahora:
            # igual que Luna al preguntarle: una toma atrasada no se anuncia como pendiente
            frases.append(f"Tu toma de {medicina} estaba programada {cuando_hablado(toma, ahora)}. Avísale a tu enfermero.")
        else:
            frases.append(f"Tu próxima medicina es {medicina}, {cuando_hablado(toma, ahora)}.")
    else:
        frases.append(SIN_MEDICINA)

    frases.append(MENSAJES_ESTADO.get(estado, MENSAJES_ESTADO["sin_datos"]))

    if residente.get("fecha_nacimiento"):
        frase_sobre_ti = f"Tienes {calcular_edad(residente['fecha_nacimiento'], ahora)} años"
        if residente.get("gustos"):
            frase_sobre_ti += f" y {gustos_hablado(residente['gustos'])}"
        frases.append(frase_sobre_ti + ".")

    return frases
