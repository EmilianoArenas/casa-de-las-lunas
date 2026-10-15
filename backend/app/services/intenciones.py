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
STAFF_REQUEST = "STAFF_REQUEST"
MISSED_DOSE = "MISSED_DOSE"
REPEAT = "REPEAT"
NOTHING_ELSE = "NOTHING_ELSE"
ACKNOWLEDGE = "ACKNOWLEDGE"
HELP = "HELP"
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
        r"\bdesmay\w*\b", r"\bme (cai|caigo|voy a caer|estoy cayendo)\b(?! de sueno)",
        r"\b(auxilio|socorro|emergencia|ambulancia|infarto|convulsi\w*)\b",
        # "necesito ayuda con mi medicina" es una peticion al personal, no una emergencia
        r"\bnecesito ayuda\b(?! con\b)", r"\bayud(a|en)me\b$",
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
        r"\bme (corte|queme|golpee|pegue|lastime|torci)\b", r"\bescalofrios?\b",
        r"\b(me siento|estoy) (muy )?(cansad[oa]|agotad[oa]|sin fuerzas?)\b",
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
    # una toma olvidada nunca debe llegar a Gemini: podria sugerir tomarla tarde o doble
    (MISSED_DOSE, [
        r"\b(olvid\w*|no me (tome|he tomado)|no (he )?tomado|no me (han dado|dieron|han traido|trajeron))\b.*" + MEDICINA,
        r"\b(olvid\w*|no me (tome|he tomado)|no he tomado) (mi |la |el |mis |las |los )?(tomarl[ao]s?|toma)\b",
        r"\bno me (la|las|lo|los) (han dado|dieron|tome|he tomado)\b",
    ]),
    (GET_SUMMARY, [
        r"\b(lee|leeme|dime|repite|repiteme|cuentame)\b.*\b(informacion|datos|resumen)\b",
        r"\bmi (informacion|resumen)\b",
    ]),
    # "¿que puedes hacer?": Gemini no sabe que datos tiene Luna, se contesta con una lista fija
    (HELP, [
        r"\bque (mas )?(puedes|sabes|podemos) hacer\b", r"\ben que (me )?(puedes|podrias) ayudar\b",
        r"\bque (cosas )?(te )?(puedo|se puede) (preguntar|pedir)\b", r"\bpara que sirves\b",
        r"\bcomo (funcionas|te uso|se usa esto)\b", r"\bque (sabes|haces)\b$",
    ]),
    (HEALTH_EXPLANATION, [
        r"\b(explica\w*|que significa|que quiere decir)\b.*\b(salud|estado|signos)\b",
    ]),
    (MEDICATION_EXPLANATION, [
        r"\bpara que (sirve|sirven|es|son|funciona)\b",
        r"\bpara que (me )?(lo |la |los |las )?(tomo|dan|dieron|recetaron)\b",
        # "¿y que hace?" o "¿que hace esa pastilla?", pero no "¿que hace la doctora?"
        r"\bque (hace|efectos? tiene)( (eso|esa|ese|esta|este|esto))?$",
        r"\bque (hace|efectos? tiene)\b.*" + MEDICINA,
        r"\befectos? secundarios?\b", r"\bcontraindicaciones\b",
        r"\bexplica\w*\b.*" + MEDICINA,
    ]),
    # Luna no puede llamar a nadie ni traer cosas: Gemini podria fingir que si
    (STAFF_REQUEST, [
        r"\b(llama|llamale|llamame|llamen|habla|hablale|avisa|avisale|avisen)\b (a )?(la |el |mi |mis |una |un |al |alguna |algun )?(enfermer\w*|doctor\w*|medic[oa]s?|personal|alguien|cuidador\w*|hij[oa]s?|familia\w*)",
        r"\bquiero (hablar|ver|llamar)\b.*\b(con|a)\b", r"\bbano\b",
        r"\btengo (mucha |mucho )?(hambre|sed|frio)\b", r"\bnecesito ayuda con\b",
        r"\b(necesito|quiero) (agua|una cobija|cobija|mis lentes|mi baston|mi silla)\b",
        r"\b(me (traes|traen|puedes traer|pueden traer)|traeme)\b",
    ]),
    # datos que Luna no tiene: se contesta con honestidad en vez de dejar que Gemini los invente
    # (va antes de la agenda para que "¿que hay de comer hoy?" no se lea como agenda de medicinas)
    (UNAVAILABLE_INFO, [
        r"\bclima\b", r"\bpronostico\b", r"\b(llov\w*|lluvia|llovizna)\b",
        r"\bhace (frio|calor|sol|viento|aire)\b", r"\bque temperatura hace\b",
        r"\b(temperatura|frio|calor)\b.*\b(afuera|fuera|calle|ambiente)\b",
        r"\bnoticias\b", r"\bmenu\b", r"\bquien gano\b",
        r"\b(me|nos) toca\w* (el |la )?(desayun\w*|comer|comida|cenar|cena|almorzar|almuerzo)\b",
        r"^(?!.*" + MEDICINA + r")(?!.*\btom).*\ba que hora\b.*\b(desayun\w*|comida|comemos|cena|cenamos|almuerzo|almorzamos)\b",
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
        r"\b(cuando|hoy|manana)\b.*\b(viene|vienen)\b", r"\b(viene|vienen)\b.*\b(hoy|manana|a verme)\b",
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
        r"\b(que|cual|cuales)\b.*" + MEDICINA + r"\b",
        r"\b(tomo|estoy tomando)\b.*" + MEDICINA, r"\bcomo se llama\w*\b.*" + MEDICINA,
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
        r"\bque horas son\b", r"\b(que|en que) (mes|ano|dia) (es|estamos)\b", r"\ba cuantos estamos\b",
        r"\b(dime|sabes|cual es) la (hora|fecha)\b", r"\bla fecha de hoy\b",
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

# respuestas cortas a "¿necesitas algo mas?": sin estas reglas se contestaba "no te entendi"
REGLAS_CORTAS = [
    (NOTHING_ELSE, r"^(no|nada|ninguna|ninguno|ya no|asi esta bien|ya esta|nop|nel)( (no|nada|gracias|muchas|luna|por ahora|mas|necesito|ya|todo|bien|estoy))*$"),
    (ACKNOWLEDGE, r"^(si|claro|ok|okey|bueno|va|sale|de acuerdo|perfecto|aja|esta bien)( (si|luna|claro|por favor))*$"),
    (REPEAT, r"\b(repite\w*|repitelo|repitemelo|otra vez|de nuevo|mande|que dijiste|como dijiste|no te (entendi|escuche|oi|oigo)|no (entendi|escuche|oi)|mas (fuerte|despacio)|habla mas)\b"),
]
MAX_PALABRAS_CORTAS = 6

PRESENTACION = r"^(?:(?:hola|buenos dias|buenas tardes|buenas noches)\s+)?(?:yo\s+)?(?:soy|me llamo|mi nombre es)\s+(.+)$"

FAMILIA = r"\bmis? (espos[oa]|herman[oa]|hij[oa]|niet[oa]|sobrin[oa]|marido|mujer|familia)s?\b"
REFERENCIA_A_OTROS = [
    r"\bmi (companer[oa]|vecin[oa]|amig[oa])\b", FAMILIA,
    r"\b(otro|otra) (residente|persona|senor|senora)\b",
    r"\b(el senor|la senora|don|dona)\b",
]
# "¿donde esta Carlos?" o "¿que tal esta Luz?" no deben contestarse como saludo ni con Gemini
PREGUNTA_POR_ALGUIEN = r"\b(como|donde) (esta|anda)\b|\bque tal (esta|anda)\b"
TRATAMIENTOS = {"senor", "senora", "senorita", "don", "dona", "yo", "soy", "luna", "pues", "este"}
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


def _presentacion(normalizado, nombre_propio, nombres_completos_otros):
    presentacion = re.match(PRESENTACION, normalizado)
    if not presentacion:
        return None
    nombre_dicho = set(presentacion.group(1).split()) - PALABRAS_COMUNES - TRATAMIENTOS
    ajenas = nombre_dicho - set(nombre_propio)
    otros = set().union(*nombres_completos_otros) if nombres_completos_otros else set()
    # "soy Maria Lopez" es la misma persona; "soy Carlos" o "soy Maria Perez" (otra Maria) es otra
    if ajenas & otros:
        return CHANGE_RESIDENT
    if nombre_dicho and not ajenas:
        return GREETING
    return None


def clasificar(texto, nombre_propio=(), nombres_otros=(), nombres_completos_otros=None):
    """nombre_propio: palabras del nombre completo del residente; nombres_otros: nombres de pila
    de los demas (para detectar menciones); nombres_completos_otros: sus nombres completos
    (para detectar que otra persona se presento). Si no se pasan, se usan los de pila."""
    if nombres_completos_otros is None:
        nombres_completos_otros = nombres_otros
    normalizado = normalizar(texto)
    palabras = normalizado.split()
    resultado = {"intencion": UNKNOWN, "texto_normalizado": normalizado, "filtro_comida": None}

    if not palabras:
        return resultado

    intencion = _intencion_base(normalizado)

    if intencion in (EMERGENCY, SYMPTOM_REPORT):
        resultado["intencion"] = intencion
        return resultado

    presentacion = _presentacion(normalizado, nombre_propio, nombres_completos_otros)
    if presentacion:
        resultado["intencion"] = presentacion
        return resultado

    otro_residente = _menciona_a_otro_residente(palabras, nombres_otros, nombre_propio)
    if otro_residente and intencion in (UNKNOWN, GENERAL_CONVERSATION) and re.search(PREGUNTA_POR_ALGUIEN, normalizado):
        resultado["intencion"] = OTHER_RESIDENT
        return resultado

    if intencion == UNKNOWN and len(palabras) <= MAX_PALABRAS_CORTAS:
        for corta, patron in REGLAS_CORTAS:
            if re.search(patron, normalizado):
                resultado["intencion"] = corta
                return resultado

    if len(palabras) <= MAX_PALABRAS_CORTESIA and intencion in (UNKNOWN, GENERAL_CONVERSATION, GET_HEALTH_STATUS):
        for cortesia, patron in REGLAS_CORTESIA:
            if re.search(patron, normalizado):
                resultado["intencion"] = cortesia
                return resultado

    sobre_otros = _coincide(normalizado, REFERENCIA_A_OTROS)
    if intencion == GET_APPOINTMENTS:
        # "¿viene mi hija hoy?" pregunta por las visitas del propio residente
        sobre_otros = _coincide(re.sub(FAMILIA, "", normalizado), REFERENCIA_A_OTROS)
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
