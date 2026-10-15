import re
from dataclasses import dataclass, field
from datetime import datetime

from app.services import gemini, intenciones as I, medicacion, metricas, respuestas, sesiones
from app.services.bitacora import log, error
from app.services.consultas import en_paralelo, en_segundo_plano
from app.services.dictado import construir_texto, fecha_hablada
from app.services.estado_dia import obtener_estado_del_dia
from app.services.identidad import nombre_completo, nombres_de_residentes
from app.services.intenciones import clasificar
from app.services.portada import calcular_proxima_medicacion, obtener_residente_publico

MAX_CARACTERES_PREGUNTA = 300
MIN_PALABRAS_PARA_GEMINI = 2
MAX_CARACTERES_ULTIMA_RESPUESTA = 1500
LOCAL, SEGURIDAD, RESPALDO = "local", "seguridad", "respaldo"


@dataclass
class Consulta:
    resident_id: str
    residente: dict
    pregunta: str
    clasificacion: dict
    contexto: dict
    _medicamentos: list | None = field(default=None, repr=False)

    @property
    def texto(self):
        return self.clasificacion["texto_normalizado"]

    def medicamentos(self):
        # se consulta Firestore solo si la intencion lo necesita, y una sola vez
        if self._medicamentos is None:
            self._medicamentos = medicacion.medicamentos_activos(self.resident_id)
        return self._medicamentos


@dataclass
class Respuesta:
    texto: str
    origen: str = LOCAL
    alerta: bool = False
    terminar: bool = False
    llamo_gemini: bool = False
    error_gemini: str | None = None
    medicamento: dict | None = None
    seguir_escuchando: bool = True


def _nombre(c):
    return Respuesta(respuestas.nombre(c.residente))


def _resumen(c):
    # el mismo dictado de la portada ("léeme mi información")
    medicacion_proxima, estado = en_paralelo(
        lambda: calcular_proxima_medicacion(c.resident_id),
        lambda: obtener_estado_del_dia(c.resident_id),
    )
    return Respuesta(construir_texto(c.residente, medicacion_proxima, estado))


def _edad(c):
    return Respuesta(respuestas.edad(c.residente))


def _gustos(c):
    return Respuesta(respuestas.gustos(c.residente))


def _fecha_hora(c):
    return Respuesta(respuestas.fecha_y_hora())


def _estado_salud(c):
    return Respuesta(respuestas.estado_salud(obtener_estado_del_dia(c.resident_id)))


def _lista_medicamentos(c):
    return Respuesta(respuestas.lista_medicamentos(c.medicamentos()))


def _medicamento_del_contexto(c):
    guardado = c.contexto.get("ultimo_medicamento") or {}
    return next((m for m in c.medicamentos() if m["id"] == guardado.get("id")), None)


def _horario_medicamentos(c):
    todos = c.medicamentos()
    if not todos:
        return Respuesta(respuestas.lista_medicamentos(todos))

    candidatos = medicacion.mencionados(todos, c.texto)
    if not candidatos and not re.search(I.MEDICINA, c.texto):
        # "¿y a que hora?" se refiere al ultimo medicamento del que se hablo
        del_contexto = _medicamento_del_contexto(c)
        candidatos = [del_contexto] if del_contexto else []
    candidatos = candidatos or todos

    momento = c.clasificacion.get("filtro_comida")
    if momento:
        con_comida = medicacion.filtrar_por_comida(candidatos, momento)
        uno = con_comida[0] if len(con_comida) == 1 else None
        return Respuesta(respuestas.medicamentos_con_comida(con_comida, momento), medicamento=uno)

    siguiente = medicacion.proxima(candidatos)
    if siguiente is None:
        uno = candidatos[0] if len(candidatos) == 1 else None
        return Respuesta(respuestas.sin_hora_registrada(candidatos), medicamento=uno)
    return Respuesta(respuestas.proxima_toma(siguiente), medicamento=siguiente)


def _agenda_hoy(c):
    return Respuesta(respuestas.agenda_de_hoy(medicacion.tomas_de_hoy(c.medicamentos())))


def _citas(c):
    return Respuesta(respuestas.citas())


def _info_no_disponible(c):
    return Respuesta(respuestas.info_no_disponible(c.texto))


def _saludo(c):
    return Respuesta(respuestas.saludo(c.residente))


def _gracias(c):
    return Respuesta(respuestas.gracias(c.residente))


def _despedida(c):
    return Respuesta(respuestas.despedida(c.residente), terminar=True)


def _emergencia(c):
    error("SAFETY", f"posible emergencia del residente {c.resident_id}")
    return Respuesta(respuestas.EMERGENCIA, origen=SEGURIDAD, alerta=True)


def _sintoma(c):
    log("SAFETY", f"malestar reportado por el residente {c.resident_id}")
    return Respuesta(respuestas.SINTOMA, origen=SEGURIDAD, alerta=True)


def _cambio_de_residente(c):
    # se cierra la sesion antes de dar cualquier dato; el frontend identifica a la nueva persona
    log("SAFETY", "otra persona se presento: se cierra la sesion")
    return Respuesta(respuestas.CAMBIO_DE_RESIDENTE, origen=SEGURIDAD, terminar=True)


def _dosis_olvidada(c):
    log("SAFETY", f"posible toma olvidada del residente {c.resident_id}")
    return Respuesta(respuestas.DOSIS_OLVIDADA, origen=SEGURIDAD)


def _peticion_al_personal(c):
    return Respuesta(respuestas.PETICION_AL_PERSONAL, origen=SEGURIDAD)


def _repetir(c):
    return Respuesta(c.contexto.get("ultima_respuesta") or respuestas.NADA_QUE_REPETIR)


def _nada_mas(c):
    # la sesion sigue abierta, pero Luna deja de escuchar hasta el siguiente "Oye, Luna"
    return Respuesta(respuestas.NADA_MAS, seguir_escuchando=False)


def _dime(c):
    return Respuesta(respuestas.DIME)


def _ayuda(c):
    return Respuesta(respuestas.AYUDA)


def _consejo_medico(c):
    return Respuesta(respuestas.CONSEJO_MEDICO, origen=SEGURIDAD)


def _otra_persona(c):
    log("SAFETY", "pregunta sobre otra persona rechazada")
    return Respuesta(respuestas.otra_persona(c.residente), origen=SEGURIDAD)


def _con_gemini(resultado, medicamento=None):
    if resultado.texto:
        return Respuesta(resultado.texto, origen=resultado.origen,
                         llamo_gemini=resultado.llamada_realizada, medicamento=medicamento)
    return Respuesta(respuestas.GEMINI_NO_DISPONIBLE, origen=RESPALDO,
                     llamo_gemini=resultado.llamada_realizada, error_gemini=resultado.motivo_error,
                     medicamento=medicamento)


def _explicar_medicamento(c):
    todos = c.medicamentos()
    candidatos = medicacion.mencionados(todos, c.texto)
    medicamento = candidatos[0] if candidatos else _medicamento_del_contexto(c)
    if medicamento is None and len(todos) == 1:
        medicamento = todos[0]
    if medicamento is None:
        return Respuesta(respuestas.cual_medicamento(todos))

    descripcion = f"{medicamento['nombre']} {medicamento.get('dosis') or ''}".strip()
    tema = "efectos" if re.search(r"\befecto|secundari|contraindica", c.texto) else "uso"
    pregunta = (
        f"¿Para qué se usa comúnmente {descripcion}?" if tema == "uso"
        else f"¿Qué efectos secundarios comunes puede tener {descripcion}?"
    )
    resultado = gemini.generar(
        [("user", pregunta)],
        c.resident_id,
        contexto_extra=f"El medicamento es {descripcion}. Explícalo de forma general y sencilla, sin dar dosis.",
        clave_cache=("medicamento", tema, I.normalizar(descripcion)),
    )
    return _con_gemini(resultado, medicamento)


def _explicar_salud(c):
    estado = obtener_estado_del_dia(c.resident_id)
    mensaje = respuestas.MENSAJES_ESTADO.get(estado, respuestas.MENSAJES_ESTADO["sin_datos"])
    resultado = gemini.generar(
        [("user", "Explícame de manera sencilla qué significa mi estado de salud de hoy.")],
        c.resident_id,
        contexto_extra=f"El resumen del personal para hoy es: «{mensaje}». No inventes más datos.",
        clave_cache=("salud", estado),
    )
    return _con_gemini(resultado)


def _conversacion(c):
    if len(c.texto.split()) < MIN_PALABRAS_PARA_GEMINI:
        return Respuesta(respuestas.NO_ENTENDI)

    turnos = []
    for turno in c.contexto.get("turnos", []):
        if turno["intencion"] in (I.GENERAL_CONVERSATION, I.UNKNOWN):
            turnos += [("user", turno["pregunta"]), ("model", turno["respuesta"])]
    turnos.append(("user", c.pregunta))

    # Gemini no sabe la fecha: sin esto inventa el dia o el año
    contexto = f"Hoy es {fecha_hablada(datetime.now())}."
    gustos = c.residente.get("gustos")
    if gustos:
        contexto += f" A la persona le gusta: {gustos}."
    resultado = gemini.generar(turnos, c.resident_id, contexto_extra=contexto)
    return _con_gemini(resultado)


MANEJADORES = {
    I.EMERGENCY: _emergencia,
    I.SYMPTOM_REPORT: _sintoma,
    I.MEDICAL_ADVICE: _consejo_medico,
    I.OTHER_RESIDENT: _otra_persona,
    I.CHANGE_RESIDENT: _cambio_de_residente,
    I.GET_SUMMARY: _resumen,
    I.GREETING: _saludo,
    I.THANKS: _gracias,
    I.GOODBYE: _despedida,
    I.GET_NAME: _nombre,
    I.GET_AGE: _edad,
    I.GET_LIKES: _gustos,
    I.GET_DATE_TIME: _fecha_hora,
    I.GET_HEALTH_STATUS: _estado_salud,
    I.GET_MEDICATIONS: _lista_medicamentos,
    I.GET_MEDICATION_SCHEDULE: _horario_medicamentos,
    I.GET_TODAY_SCHEDULE: _agenda_hoy,
    I.GET_APPOINTMENTS: _citas,
    I.UNAVAILABLE_INFO: _info_no_disponible,
    I.MISSED_DOSE: _dosis_olvidada,
    I.STAFF_REQUEST: _peticion_al_personal,
    I.REPEAT: _repetir,
    I.NOTHING_ELSE: _nada_mas,
    I.ACKNOWLEDGE: _dime,
    I.HELP: _ayuda,
    I.MEDICATION_EXPLANATION: _explicar_medicamento,
    I.HEALTH_EXPLANATION: _explicar_salud,
    I.GENERAL_CONVERSATION: _conversacion,
    I.UNKNOWN: _conversacion,
}


def _clasificar(pregunta, resident_id, residente):
    otros = [nombres for rid, nombres in nombres_de_residentes().items() if rid != resident_id]
    return clasificar(pregunta, nombre_completo(residente),
                      [pila for pila, _ in otros], [completo for _, completo in otros])


def _por_medicamento_mencionado(consulta):
    """'¿Que es el losartan?' no lleva la palabra medicina: se reconoce por el nombre
    del medicamento del residente, o por el ultimo del que se hablo."""
    texto = consulta.texto
    pregunta_hora = re.search(r"\b(a que hora|cuando|toca)\b", texto)
    if medicacion.mencionados(consulta.medicamentos(), texto):
        return I.GET_MEDICATION_SCHEDULE if pregunta_hora else I.MEDICATION_EXPLANATION
    if pregunta_hora and consulta.contexto.get("ultimo_medicamento"):
        return I.GET_MEDICATION_SCHEDULE
    return None


def responder(session_id, pregunta):
    sesion = sesiones.obtener_sesion(session_id)
    if sesion is None:
        return {"texto": respuestas.SESION_EXPIRADA, "intencion": None, "origen": LOCAL,
                "alerta": False, "terminar": True, "sesion_activa": False}

    resident_id = sesion["resident_id"]
    residente = obtener_residente_publico(resident_id)
    if residente is None:
        sesiones.cerrar_sesion(session_id)
        return {"texto": respuestas.SESION_EXPIRADA, "intencion": None, "origen": LOCAL,
                "alerta": False, "terminar": True, "sesion_activa": False}

    # la tarjeta de la pantalla se actualiza con cada respuesta: si una enfermera registra una toma
    # o los signos durante la sesion, la tarjeta y Luna dicen lo mismo (se lee mientras Luna responde)
    proxima_tarjeta = en_segundo_plano(lambda: calcular_proxima_medicacion(resident_id))
    estado_tarjeta = en_segundo_plano(lambda: obtener_estado_del_dia(resident_id))

    pregunta = (pregunta or "").strip()[:MAX_CARACTERES_PREGUNTA]
    contexto = sesion.get("contexto") or {}
    log("VOICE", "transcription received", sensible=pregunta)
    log("SESSION", f"resident: {resident_id}")

    clasificacion = _clasificar(pregunta, resident_id, residente)
    consulta = Consulta(resident_id, residente, pregunta, clasificacion, contexto)
    if clasificacion["intencion"] in (I.UNKNOWN, I.GENERAL_CONVERSATION):
        clasificacion["intencion"] = _por_medicamento_mencionado(consulta) or clasificacion["intencion"]
    intencion = clasificacion["intencion"]
    log("INTENT", intencion)

    respuesta = MANEJADORES[intencion](consulta)
    log("DATA" if not respuesta.llamo_gemini else "GEMINI",
        f"respuesta {respuesta.origen}", sensible=respuesta.texto)

    if respuesta.medicamento:
        contexto["ultimo_medicamento"] = {"id": respuesta.medicamento["id"], "nombre": respuesta.medicamento["nombre"]}
    contexto["ultima_intencion"] = intencion
    if intencion != I.REPEAT:
        contexto["ultima_respuesta"] = respuesta.texto[:MAX_CARACTERES_ULTIMA_RESPUESTA]
    if intencion in (I.GENERAL_CONVERSATION, I.UNKNOWN) and respuesta.origen in ("gemini", "cache"):
        sesiones.agregar_turno(contexto, pregunta, respuesta.texto, intencion)

    if respuesta.terminar:
        sesiones.cerrar_sesion(session_id)
    else:
        sesiones.guardar_contexto(session_id, contexto)

    metricas.registrar(resident_id, intencion, respuesta.origen,
                       llamo_gemini=respuesta.llamo_gemini, error_gemini=respuesta.error_gemini)

    return {
        "texto": respuesta.texto,
        "intencion": intencion,
        "origen": respuesta.origen,
        "alerta": respuesta.alerta,
        "terminar": respuesta.terminar,
        "sesion_activa": not respuesta.terminar,
        "seguir_escuchando": respuesta.seguir_escuchando and not respuesta.terminar,
        "tarjetas": _tarjetas(proxima_tarjeta, estado_tarjeta),
    }


def _tarjetas(proxima, estado):
    try:
        return {"proxima_medicacion": proxima.result(timeout=5), "estado": estado.result(timeout=5)}
    except Exception as e:
        # sin datos nuevos la pantalla conserva los que ya tenia
        error("DATA", f"no se pudieron actualizar las tarjetas: {e!r}")
        return None
