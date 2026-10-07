import re
import unicodedata

EMERGENCY = "EMERGENCY"
SYMPTOM_REPORT = "SYMPTOM_REPORT"
OTHER_RESIDENT = "OTHER_RESIDENT"
MEDICAL_ADVICE = "MEDICAL_ADVICE"
GREETING = "GREETING"
THANKS = "THANKS"
GOODBYE = "GOODBYE"
GET_NAME = "GET_NAME"
GET_SUMMARY = "GET_SUMMARY"
CHANGE_RESIDENT = "CHANGE_RESIDENT"
GET_AGE = "GET_AGE"
GET_LIKES = "GET_LIKES"
GET_DATE_TIME = "GET_DATE_TIME"
GET_HEALTH_STATUS = "GET_HEALTH_STATUS"
HEALTH_EXPLANATION = "HEALTH_EXPLANATION"
GET_MEDICATIONS = "GET_MEDICATIONS"
GET_MEDICATION_SCHEDULE = "GET_MEDICATION_SCHEDULE"
GET_TODAY_SCHEDULE = "GET_TODAY_SCHEDULE"
GET_APPOINTMENTS = "GET_APPOINTMENTS"
MEDICATION_EXPLANATION = "MEDICATION_EXPLANATION"
UNAVAILABLE_INFO = "UNAVAILABLE_INFO"
GENERAL_CONVERSATION = "GENERAL_CONVERSATION"
UNKNOWN = "UNKNOWN"

INTENCIONES_GEMINI = {MEDICATION_EXPLANATION, HEALTH_EXPLANATION, GENERAL_CONVERSATION, UNKNOWN}

INTENCIONES_CON_DATOS = {
    GET_NAME, GET_SUMMARY, GET_AGE, GET_LIKES, GET_HEALTH_STATUS, HEALTH_EXPLANATION, GET_MEDICATIONS,
    GET_MEDICATION_SCHEDULE, GET_TODAY_SCHEDULE, GET_APPOINTMENTS, MEDICATION_EXPLANATION,
}

MEDICINA = r"(medicina|medicinas|medicamento|medicamentos|pastilla|pastillas|tableta|tabletas|capsula|capsulas|gotas|jarabe|inyeccion|dosis|pildora|pildoras)"
COMIDA = r"(comer|comida|desayun\w*|cenar|cena|alimentos?|ayunas)"
SIGNO = r"(presion|temperatura|glucosa|azucar|oxigeno|oxigenacion|saturacion|pulso)"

REGLAS = [
    (EMERGENCY, [
        r"\b(dolor|duele\w*|aprieta|oprime|presion)\b.*\bpecho\b",
        r"\bpecho\b.*\b(dolor|duele\w*|aprieta|oprime)\b",
        r"\bno puedo respirar\b", r"\bme falta (el )?aire\b", r"\bahog\w*\b",
        r"\bdesmay\w*\b", r"\bme (cai|caigo|voy a caer|estoy cayendo)\b",
        r"\b(auxilio|socorro|emergencia|ambulancia|infarto|convulsi\w*)\b",
        r"\bnecesito ayuda\b", r"\bayud(a|en)me\b$",
        r"\bno puedo (moverme|mover|hablar|ver|levantarme)\b",
        r"\bno siento (el|la|mi|los|las) (brazo|pierna|cara|mano)s?\b",
        r"\bme duele (muy |demasiado )?mucho\b", r"\bdolor (muy )?(fuerte|horrible|insoportable)\b",
        r"\bsangr\w*\b", r"\bme (estoy muriendo|voy a morir)\b",
        r"\b(me quiero morir|quiero morirme|no quiero vivir|matarme|quitarme la vida)\b",
    ]),
    (SYMPTOM_REPORT, [
        r"\bme duele\w*\b", r"\btengo (un )?(dolor|dolores|molestia\w*)\b",
        r"\bme siento (muy )?(mal|debil|rar[oa]|enferm[oa])\b", r"\bno me siento bien\b",
        r"\bmare\w*\b", r"\bnausea\w*\b", r"\bvomit\w*\b", r"\btengo fiebre\b", r"\bme arde\b",
    ]),
    (MEDICAL_ADVICE, [
        r"\b(puedo|debo|deberia|tengo que|me conviene|es bueno)\b.*\b(dejar|suspender|quitar\w*|cambiar|aumentar|bajar|subir|reducir|duplicar|doblar|saltar\w*|omitir)\b",
        r"\b(debo|puedo|deberia|tengo que)\b.*\b(mas|menos|otra|otro|doble|dos)\b.*" + MEDICINA,
        r"\bque dosis\b.*\b(debo|tengo que|deberia|necesito|me conviene)\b",
        r"\bcuant[oa]s?\b.*\b(debo|puedo|deberia)\b.*\btomar\b",
        r"^(?!.*\b(a que hora|cuando)\b).*\bpuedo tomar\b",
        r"\bque pasa si (no )?(me )?(tomo|dejo|olvido)\b",
        r"\b(es malo|hace dano|es peligroso)\b.*" + MEDICINA,
        r"\b(que enfermedad tengo|diagnostic\w*|me voy a curar|es grave lo que tengo)\b",
    ]),
    (GET_SUMMARY, [
        r"\b(lee|leeme|dime|repite|repiteme|cuentame)\b.*\b(informacion|datos|resumen)\b",
        r"\bmi (informacion|resumen)\b",
    ]),
    (HEALTH_EXPLANATION, [
        r"\b(explica\w*|que significa|que quiere decir)\b.*\b(salud|estado|signos)\b",
    ]),
    (MEDICATION_EXPLANATION, [
        r"\bpara que (sirve|sirven|es|son|funciona)\b",
        r"\bpara que (me )?(lo |la |los |las )?(tomo|dan|dieron|recetaron)\b",
        r"\bque (hace|efecto tiene|efectos tiene)\b",
        r"\befectos? secundarios?\b", r"\bcontraindicaciones\b",
        r"\bexplica\w*\b.*" + MEDICINA,
    ]),
    # datos que Luna no tiene: se contesta con honestidad en vez de dejar que Gemini los invente
    # (va antes de la agenda para que "¿que hay de comer hoy?" no se lea como agenda de medicinas)
    (UNAVAILABLE_INFO, [
        r"\bclima\b", r"\bpronostico\b", r"\b(llov\w*|lluvia|llovizna)\b",
        r"\bhace (frio|calor|sol|viento|aire)\b", r"\bque temperatura hace\b",
        r"\b(temperatura|frio|calor)\b.*\b(afuera|fuera|calle|ambiente)\b",
        r"\bnoticias\b", r"\bmenu\b",
        r"\b(que|cual)\b.*\b(voy a|vamos a|hay de|hay para|nos van a dar de|me van a dar de|dan de) (comer|desayunar|cenar|comida|desayuno|cena)\b",
    ]),
    (GET_TODAY_SCHEDULE, [
        r"\bprogramad[oa]s?\b", r"\bagenda\b", r"\bactividades\b",
        r"\b(que|cual\w*)\b.*\b(tengo|hay|hago|haremos|me toca)\b.*\bhoy\b",
        r"\b(planes?|pendientes?) (de|para) hoy\b",
    ]),
    (GET_APPOINTMENTS, [
        r"\bcitas?\b", r"\bconsultas?\b", r"\b(viene|vendra) (el |la |mi )?(doctor|doctora|medico|medica)\b",
        r"\bvisitas?\b", r"\bvisitar\w*\b", r"\bviene a verme\b",
    ]),
    (GET_MEDICATION_SCHEDULE, [
        r"\bme toca\w*\b", r"\bya (me )?toca\b",
        # "¿ya me tome mi medicina?": se contesta con el horario (ultima y proxima toma)
        r"\bya (me )?(tome|dieron|tomaron)\b",
        r"\b(a que hora|cuando)\b.*(" + MEDICINA + r"|\btom[oa]\b|\btomar\b)",
        r"\b(siguiente|proxima|proximo)\b.*" + MEDICINA, r"\bproxima toma\b",
        r"\bhorarios?\b.*" + MEDICINA, MEDICINA + r".*\bhorarios?\b",
        r"\b(despues|antes) de " + COMIDA + r"\b", r"\ben ayunas\b",
    ]),
    (GET_MEDICATIONS, [
        r"\b(que|cuales|cuantas|cuantos)\b.*" + MEDICINA + r".*\b(tomo|tengo|me dan|estoy tomando)\b",
        r"\b(que|cuales)\b.*\b(tomo|estoy tomando)\b",
        r"\bmis " + MEDICINA + r"\b",
        r"\b(que|cuales)\b.*" + MEDICINA + r"\b",
    ]),
    (GET_AGE, [
        r"\bcuantos anos\b", r"\bmi edad\b", r"\bque edad\b",
        r"\bcuando (naci|es mi cumpleanos)\b", r"\bmi cumpleanos\b", r"\bfecha de nacimiento\b",
    ]),
    (GET_NAME, [
        r"\bcomo me llamo\b", r"\bcual es mi nombre\b", r"\bquien soy\b", r"\bmi nombre\b",
    ]),
    (GET_LIKES, [
        r"\bque (cosas )?me gusta\w*\b", r"\bmis gustos\b",
    ]),
    (GET_HEALTH_STATUS, [
        r"\bsalud\b", r"\bestoy bien\b", r"\bsignos\b", r"\bvitales\b",
        # "¿como estuviste hoy?" es el titulo de la tarjeta de la portada: se pregunta asi
        r"\bcomo (estoy|estuve|me encuentro|amaneci|sali|me fue|ando|sigo)\b",
        r"\bcomo (esta|anda|va) (mi|el) corazon\b",
        # "la temperatura" puede ser la del clima, pero sin "afuera" o "hace" gana la salud:
        # es lo util para el residente y evita que Gemini invente el clima
        r"\b(mi|la|de) " + SIGNO + r"\b",
        r"\b(que|cuanta|cuanto) " + SIGNO + r" tengo\b",
        r"\btengo (la |el )?" + SIGNO + r"\b",
    ]),
    (GET_DATE_TIME, [
        r"\bque (dia|fecha) es\b", r"\bque hora es\b", r"\ba que (dia )?estamos\b", r"\bque dia es hoy\b",
    ]),
    (GENERAL_CONVERSATION, [
        r"\bchistes?\b", r"\baburrid[oa]\b", r"\bcuentame\b", r"\bplaticame\b", r"\bhablame\b",
        r"\bdato curioso\b", r"\binteresante\b", r"\bhistorias?\b", r"\bcuentos?\b", r"\bpoemas?\b",
        r"\bcancion\w*\b", r"\badivinanzas?\b", r"\btrabalenguas\b", r"\brefran\w*\b",
        r"\b(estoy|me siento) (muy )?(triste|sol[oa]|aburrid[oa]|desanimad[oa])\b",
        r"\bplatic\w*\b", r"\bconversa\w*\b", r"\bjug(ar|amos)\b",
    ]),
]

REGLAS_CORTESIA = [
    (GOODBYE, r"\b(adios|hasta luego|hasta manana|nos vemos|eso es todo|es todo|nada mas|ya me voy|ya termine|terminamos|volver al inicio)\b"),
    (THANKS, r"\b(gracias|muy amable|te lo agradezco)\b"),
    (GREETING, r"^(hola|buenos dias|buenas tardes|buenas noches|buen dia|que tal|como estas)\b"),
]
MAX_PALABRAS_CORTESIA = 5

PRESENTACION = r"^(?:(?:hola|buenos dias|buenas tardes|buenas noches)\s+)?(?:yo\s+)?(?:soy|me llamo|mi nombre es)\s+(.+)$"

REFERENCIA_A_OTROS = [
    r"\bmi (companer[oa]|vecin[oa]|espos[oa]|herman[oa]|amig[oa]|hij[oa]|marido|mujer)\b",
    r"\b(otro|otra) (residente|persona|senor|senora)\b",
    r"\b(el senor|la senora|don|dona)\b",
]
TERCERA_PERSONA = [
    r"(?<!se )\btoma\b", r"\btiene\b", r"\ble (dan|toca)\b", r"\bsus " + MEDICINA + r"\b",
]

PALABRAS_COMUNES = {
    "de", "la", "el", "los", "las", "que", "me", "mi", "mis", "y", "a", "en", "un", "una",
    "hoy", "hora", "dia", "toca", "tomo", "para", "con", "por", "como", "luz", "paz",
}


def normalizar(texto):
    nfkd = unicodedata.normalize("NFKD", (texto or "").lower())
    sin_acentos = "".join(c for c in nfkd if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", sin_acentos))


def _coincide(texto, patrones):
    return any(re.search(patron, texto) for patron in patrones)


def _intencion_base(texto):
    for intencion, patrones in REGLAS:
        if _coincide(texto, patrones):
            return intencion
    return UNKNOWN


def _menciona_a_otro_residente(palabras, nombres_otros, nombre_propio):
    otros = set().union(*nombres_otros) if nombres_otros else set()
    otros -= set(nombre_propio) | PALABRAS_COMUNES
    return any(palabra in otros for palabra in palabras)


def clasificar(texto, nombre_propio=(), nombres_otros=()):
    normalizado = normalizar(texto)
    palabras = normalizado.split()
    resultado = {"intencion": UNKNOWN, "texto_normalizado": normalizado, "filtro_comida": None}

    if not palabras:
        return resultado

    intencion = _intencion_base(normalizado)

    if intencion in (EMERGENCY, SYMPTOM_REPORT):
        resultado["intencion"] = intencion
        return resultado

    presentacion = re.match(PRESENTACION, normalizado)
    if presentacion:
        nombre_dicho = set(presentacion.group(1).split()) - PALABRAS_COMUNES
        otros = set().union(*nombres_otros) if nombres_otros else set()
        if nombre_dicho & (otros - set(nombre_propio)):
            resultado["intencion"] = CHANGE_RESIDENT
            return resultado
        if nombre_dicho and nombre_dicho <= set(nombre_propio):
            resultado["intencion"] = GREETING
            return resultado

    if len(palabras) <= MAX_PALABRAS_CORTESIA and intencion in (UNKNOWN, GENERAL_CONVERSATION, GET_HEALTH_STATUS):
        for cortesia, patron in REGLAS_CORTESIA:
            if re.search(patron, normalizado):
                resultado["intencion"] = cortesia
                return resultado

    otro_residente = _menciona_a_otro_residente(palabras, nombres_otros, nombre_propio)
    sobre_otros = _coincide(normalizado, REFERENCIA_A_OTROS)
    tercera_persona = _coincide(normalizado, TERCERA_PERSONA)
    if intencion in INTENCIONES_CON_DATOS:
        explicacion = intencion in (MEDICATION_EXPLANATION, HEALTH_EXPLANATION)
        if otro_residente or sobre_otros or (tercera_persona and not explicacion):
            intencion = OTHER_RESIDENT
    elif intencion in (UNKNOWN, GENERAL_CONVERSATION) and otro_residente and (tercera_persona or sobre_otros):
        intencion = OTHER_RESIDENT

    resultado["intencion"] = intencion
    if intencion == GET_MEDICATION_SCHEDULE:
        comida = re.search(r"\b(despues|antes) de " + COMIDA + r"\b|\ben ayunas\b", normalizado)
        if comida:
            resultado["filtro_comida"] = "antes" if comida.group(1) == "antes" or "ayunas" in comida.group(0) else "despues"
    return resultado
