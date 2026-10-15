import re
from datetime import datetime

from app.services.dictado import (
    MENSAJES_ESTADO, calcular_edad, dosis_hablada, fecha_hablada, gustos_hablado, hora_hablada,
)

EMERGENCIA = (
    "Esto puede ser una emergencia. Avisa ahora mismo al personal del asilo: "
    "llama a tu enfermero o pide ayuda en voz alta. Si puedes, quédate sentado y tranquilo."
)
SINTOMA = (
    "Lamento que te sientas así. Por favor avísale a tu enfermero para que te revise. "
    "Si el malestar es muy fuerte, pide ayuda de inmediato."
)
CONSEJO_MEDICO = (
    "No puedo modificar ni recomendar cambios en tu tratamiento. "
    "Para eso debes consultar al personal médico del asilo."
)
GEMINI_NO_DISPONIBLE = (
    "En este momento no puedo responder preguntas generales, pero todavía puedo ayudarte "
    "con tus medicamentos, horarios y datos personales."
)
NO_ENTENDI = "No te entendí bien. ¿Me lo puedes repetir?"
SESION_EXPIRADA = "Por tu seguridad, necesito que me digas tu nombre otra vez."
PREGUNTA_INICIAL = "¿En qué puedo ayudarte?"
PIDE_FECHA_NACIMIENTO = (
    "Encontré a más de una persona con ese nombre. ¿Me podrías decir también tu fecha de nacimiento?"
)
SIGUE_AMBIGUO = "Todavía no sé quién eres. Por favor pide ayuda a tu enfermero."
CAMBIO_DE_RESIDENTE = "Parece que ahora me habla otra persona. Voy a cerrar la información anterior para cuidarla."
DOSIS_OLVIDADA = (
    "Avísale a tu enfermero para que revise tu medicina. "
    "No tomes ninguna dosis extra por tu cuenta."
)
PETICION_AL_PERSONAL = (
    "Yo no puedo llamar a nadie ni traerte cosas. Pídeselo a tu enfermero o a alguien del personal. "
    "Si es urgente, pide ayuda en voz alta."
)
NADA_MAS = "Está bien. Cuando me necesites, solo di: Oye, Luna."
DIME = "Claro, dime qué necesitas."
NADA_QUE_REPETIR = "Todavía no te he dicho nada. ¿En qué puedo ayudarte?"
AYUDA = (
    "Puedo decirte qué medicamento te toca y a qué hora, para qué sirve cada uno, "
    "cómo estuviste hoy de salud, tu edad, la fecha y la hora, y platicar contigo un rato. "
    "Si dices «repíteme», vuelvo a decir lo último, y para terminar di «Oye, Luna, adiós»."
)

FRASES_LUNA = {
    "pregunta_inicial": PREGUNTA_INICIAL,
    "saludo": "Hola, soy Luna. ¿Cómo te llamas?",
    "no_escuche": "No te escuché bien. ¿Me lo repites?",
    "no_encontrado": "No encontré a nadie con ese nombre. ¿Me dices tu nombre y tu apellido?",
    "pide_fecha": PIDE_FECHA_NACIMIENTO,
    "sigue_ambiguo": SIGUE_AMBIGUO,
    "pide_ayuda": "No pude encontrar tu información. Por favor pide ayuda a tu enfermero.",
    "recordatorio": "Cuando me necesites, solo di: Oye, Luna.",
    "error": "Tuve un problema para buscar tu información. Avisa a tu enfermero.",
}

FRASES_FIJAS_ASISTENTE = [
    EMERGENCIA, SINTOMA, CONSEJO_MEDICO, GEMINI_NO_DISPONIBLE, NO_ENTENDI,
    SESION_EXPIRADA, CAMBIO_DE_RESIDENTE, DOSIS_OLVIDADA, PETICION_AL_PERSONAL, NADA_MAS, DIME, AYUDA,
    *FRASES_LUNA.values(),
]


def _lista_hablada(elementos):
    if len(elementos) == 1:
        return elementos[0]
    return ", ".join(elementos[:-1]) + " y " + elementos[-1]


def cuando_hablado(momento, ahora):
    if momento.date() == ahora.date():
        return f"a {hora_hablada(momento)}"
    if (momento.date() - ahora.date()).days == 1:
        return f"mañana a {hora_hablada(momento)}"
    return f"el {fecha_hablada(momento)} a {hora_hablada(momento)}"


def _medicina_con_dosis(medicamento):
    if medicamento.get("dosis"):
        return f"{medicamento['nombre']}, {dosis_hablada(medicamento['dosis'])}"
    return medicamento["nombre"]


def nombre(residente):
    completo = " ".join(p for p in (residente.get("nombre"), residente.get("apellidos")) if p)
    return f"Te llamas {completo}."


def edad(residente, ahora=None):
    ahora = ahora or datetime.now()
    if not residente.get("fecha_nacimiento"):
        return "No tengo registrada tu fecha de nacimiento. Pregúntale a tu enfermero."
    texto = f"Tienes {calcular_edad(residente['fecha_nacimiento'], ahora)} años."
    nacimiento = datetime.fromisoformat(str(residente["fecha_nacimiento"])[:10])
    if (nacimiento.month, nacimiento.day) == (ahora.month, ahora.day):
        texto += " ¡Y hoy es tu cumpleaños! Muchas felicidades."
    return texto


def gustos(residente):
    if not residente.get("gustos"):
        return "No tengo registrado qué te gusta. Puedes contárselo a tu enfermero."
    return f"Me contaron que {gustos_hablado(residente['gustos'])}."


def fecha_y_hora(ahora=None):
    ahora = ahora or datetime.now()
    return f"Hoy es {fecha_hablada(ahora)} y son {hora_hablada(ahora).replace(' en punto', '')}."


def estado_salud(estado):
    mensaje = MENSAJES_ESTADO.get(estado, MENSAJES_ESTADO["sin_datos"])
    return f"{mensaje} Si te sientes mal, avísale a tu enfermero."


def lista_medicamentos(medicamentos):
    if not medicamentos:
        return "No tengo medicamentos registrados para ti. Pregúntale a tu enfermero."
    descripciones = []
    for medicamento in medicamentos:
        texto = _medicina_con_dosis(medicamento)
        if medicamento.get("frecuencia"):
            texto += f", {medicamento['frecuencia'].strip().lower()}"
        descripciones.append(texto)
    if len(descripciones) == 1:
        return f"Tomas {descripciones[0]}."
    return f"Tomas {len(descripciones)} medicamentos: {_lista_hablada(descripciones)}."


def proxima_toma(medicamento, ahora=None):
    ahora = ahora or datetime.now()
    toma = medicamento["proxima_toma"]
    if toma < ahora:
        return (
            f"Tu toma de {_medicina_con_dosis(medicamento)} estaba programada {cuando_hablado(toma, ahora)}. "
            "Avísale a tu enfermero."
        )
    separador = ", " if medicamento.get("dosis") else " "
    return f"Te corresponde tomar {_medicina_con_dosis(medicamento)}{separador}{cuando_hablado(toma, ahora)}."


def sin_hora_registrada(medicamentos):
    nombres = _lista_hablada([m["nombre"] for m in medicamentos])
    return (
        f"Tomas {nombres}, pero todavía no tengo registrada la hora de tu próxima toma. "
        "Tu enfermero te la dará."
    )


def medicamentos_con_comida(medicamentos, momento, ahora=None):
    ahora = ahora or datetime.now()
    cuando = "antes de comer" if momento == "antes" else "después de comer"
    if not medicamentos:
        return f"No tengo registrado ningún medicamento para tomar {cuando}. Pregúntale a tu enfermero."
    partes = []
    for medicamento in medicamentos:
        texto = _medicina_con_dosis(medicamento)
        if medicamento["proxima_toma"] and medicamento["proxima_toma"] >= ahora:
            texto += f", la próxima vez {cuando_hablado(medicamento['proxima_toma'], ahora)}"
        partes.append(texto)
    return f"{cuando.capitalize()} te toca {_lista_hablada(partes)}."


def agenda_de_hoy(tomas, ahora=None):
    ahora = ahora or datetime.now()
    if tomas:
        partes = [f"{m['nombre']} {cuando_hablado(t, ahora)}" for t, m in tomas]
        texto = f"Hoy te tocan estas medicinas: {_lista_hablada(partes)}."
    else:
        texto = "Por hoy ya no tienes medicinas pendientes."
    return texto + " No tengo otras actividades registradas para hoy; el personal del asilo te puede contar más."


def info_no_disponible(texto_normalizado):
    # Luna no tiene estos datos: mejor decirlo que inventarlos
    comida = re.search(r"\b(comer|desayun\w*|cenar|comida|cena|menu|almuerzo|almorzar|comemos|cenamos)\b", texto_normalizado)
    if comida and re.search(r"\b(toca|hora)\b", texto_normalizado):
        return "No tengo los horarios de las comidas. Pregúntale a tu enfermero."
    if comida:
        return "No tengo el menú de hoy. Pregúntale a tu enfermero qué hay de comer."
    if re.search(r"\b(noticias|gano)\b", texto_normalizado):
        return "No tengo cómo saber las noticias. Pregúntale al personal o a tus compañeros."
    return "No tengo cómo saber el clima. Puedes asomarte a la ventana o preguntarle a tu enfermero."


def citas():
    return (
        "No tengo citas ni visitas registradas para ti. "
        "Si tienes dudas sobre tus citas, pregúntale al personal del asilo."
    )


def otra_persona(residente):
    return (
        f"Solo puedo darte información sobre ti, {residente.get('nombre')}. "
        "Para preguntar por otra persona, habla con el personal del asilo."
    )


def cual_medicamento(medicamentos):
    if not medicamentos:
        return "No tengo medicamentos registrados para ti. Pregúntale a tu enfermero."
    return f"¿De cuál medicamento quieres saber? Tomas {_lista_hablada([m['nombre'] for m in medicamentos])}."


def saludo(residente):
    return f"Hola, {residente.get('nombre')}. Soy Luna, ¿en qué te puedo ayudar?"


def gracias(residente):
    return f"Con mucho gusto, {residente.get('nombre')}. ¿Necesitas algo más?"


def despedida(residente):
    return f"Hasta luego, {residente.get('nombre')}. Que tengas un bonito día."
