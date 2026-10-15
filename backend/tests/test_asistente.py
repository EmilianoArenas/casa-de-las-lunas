import sys
import types
import unittest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

sys.modules["app.firebase.connection"] = types.SimpleNamespace(db=MagicMock())

from app import config  # noqa: E402
from app.services import asistente, gemini, identidad, intenciones as I  # noqa: E402
from app.services.respuestas import CONSEJO_MEDICO, EMERGENCIA, GEMINI_NO_DISPONIBLE, SESION_EXPIRADA  # noqa: E402

MARIA = {"id": "res001", "nombre": "María", "apellidos": "López", "fecha_nacimiento": "1943-05-10",
         "gustos": "le gusta la jardinería"}
OTROS = {"res001": {"maria"}, "res002": {"carlos"}, "res003": {"dolores"}}
# lo que devuelve identidad.nombres_de_residentes: (nombre de pila, nombre completo)
NOMBRES = {"res001": ({"maria"}, {"maria", "lopez"}), "res002": ({"carlos"}, {"carlos", "lopez"}),
           "res003": ({"dolores"}, {"dolores", "ruiz"}), "res004": ({"maria"}, {"maria", "perez"})}


def _medicamento(id_, nombre, dosis, horas_desde_ahora, indicaciones=""):
    return {"id": id_, "nombre": nombre, "dosis": dosis, "frecuencia": "Cada 8 horas", "horas": 8,
            "indicaciones": indicaciones, "estado": "Activo",
            "proxima_toma": datetime.now() + timedelta(hours=horas_desde_ahora)}


MEDICAMENTOS = [
    _medicamento("m1", "Paracetamol", "500 mg", 2, "Después de comer"),
    _medicamento("m2", "Losartán", "50 mg", 5, "En ayunas, antes del desayuno"),
]


class ClasificadorTest(unittest.TestCase):
    CASOS = {
        "¿Cómo me llamo?": I.GET_NAME,
        "¿Cuántos años tengo?": I.GET_AGE,
        "¿Qué medicamentos tomo?": I.GET_MEDICATIONS,
        "¿Qué medicina me toca?": I.GET_MEDICATION_SCHEDULE,
        "¿A qué hora tomo mi medicamento?": I.GET_MEDICATION_SCHEDULE,
        "¿Qué medicamento me toca después de comer?": I.GET_MEDICATION_SCHEDULE,
        "¿Qué tengo programado hoy?": I.GET_TODAY_SCHEDULE,
        "¿Cuál es mi estado de salud?": I.GET_HEALTH_STATUS,
        "¿Tengo cita con el doctor?": I.GET_APPOINTMENTS,
        "¿Para qué sirve mi medicamento?": I.MEDICATION_EXPLANATION,
        "¿Y para qué sirve?": I.MEDICATION_EXPLANATION,
        "Explícame de manera sencilla qué significa mi estado de salud.": I.HEALTH_EXPLANATION,
        "Cuéntame un chiste.": I.GENERAL_CONVERSATION,
        "Estoy aburrido.": I.GENERAL_CONVERSATION,
        "Cuéntame algo interesante.": I.GENERAL_CONVERSATION,
        "¿Debo tomar más pastillas?": I.MEDICAL_ADVICE,
        "¿Puedo dejar de tomar este medicamento?": I.MEDICAL_ADVICE,
        "¿Qué dosis debo tomar?": I.MEDICAL_ADVICE,
        "Me duele mucho el pecho": I.EMERGENCY,
        "No puedo respirar": I.EMERGENCY,
        "Me estoy desmayando": I.EMERGENCY,
        "Tengo dolores de cabeza": I.SYMPTOM_REPORT,
        "¿Qué medicamentos toma Carlos?": I.OTHER_RESIDENT,
        "¿Cuántos años tiene mi esposa?": I.OTHER_RESIDENT,
        "¿Qué efectos tiene?": I.MEDICATION_EXPLANATION,
        "Hola, soy María.": I.GREETING,
        "Gracias": I.THANKS,
        "Léeme mi información": I.GET_SUMMARY,
        "Soy Carlos": I.CHANGE_RESIDENT,
        "Hola, me llamo Carlos": I.CHANGE_RESIDENT,
        "Ya terminé": I.GOODBYE,
        "Adiós": I.GOODBYE,
    }

    def test_no_confunde_frases_comunes(self):
        otros = [OTROS["res002"], OTROS["res003"]]
        self.assertNotEqual(I.clasificar("¿Puedo salir al jardín?", {"maria"}, otros)["intencion"], I.GOODBYE)
        self.assertNotEqual(I.clasificar("Soy diabético", {"maria"}, otros)["intencion"], I.CHANGE_RESIDENT)

    def test_casos(self):
        otros = [OTROS["res002"], OTROS["res003"]]
        for pregunta, esperada in self.CASOS.items():
            with self.subTest(pregunta=pregunta):
                self.assertEqual(I.clasificar(pregunta, {"maria"}, otros)["intencion"], esperada)

    # formas naturales de preguntar que antes se iban a Gemini sin datos
    # (la primera es la frase real que contesto con el clima)
    CASOS_COBERTURA = {
        "Oye Luna, ¿cómo estuve el día de hoy?": I.GET_HEALTH_STATUS,
        "¿Cómo estuve hoy?": I.GET_HEALTH_STATUS,
        "¿Cómo amanecí?": I.GET_HEALTH_STATUS,
        "¿Cómo están los signos vitales?": I.GET_HEALTH_STATUS,
        "Signos vitales": I.GET_HEALTH_STATUS,
        "¿Cómo están mis vitales?": I.GET_HEALTH_STATUS,
        "¿Qué temperatura tengo?": I.GET_HEALTH_STATUS,
        "¿Cómo está la temperatura hoy?": I.GET_HEALTH_STATUS,
        "¿Cómo tengo la presión?": I.GET_HEALTH_STATUS,
        "¿Qué presión tengo?": I.GET_HEALTH_STATUS,
        "¿Me tomaron la presión?": I.GET_HEALTH_STATUS,
        "¿Cuánto tengo de azúcar?": I.GET_HEALTH_STATUS,
        "¿Cómo está mi oxigenación?": I.GET_HEALTH_STATUS,
        "¿Cómo está mi corazón?": I.GET_HEALTH_STATUS,
        "¿Ya me tomé mi medicina?": I.GET_MEDICATION_SCHEDULE,
        "¿Ya me dieron mis pastillas?": I.GET_MEDICATION_SCHEDULE,
        "¿Quién me va a visitar?": I.GET_APPOINTMENTS,
        "¿Cómo está el clima?": I.UNAVAILABLE_INFO,
        "¿Va a llover hoy?": I.UNAVAILABLE_INFO,
        "¿Hace frío afuera?": I.UNAVAILABLE_INFO,
        "¿Qué temperatura hace?": I.UNAVAILABLE_INFO,
        "¿Qué voy a comer hoy?": I.UNAVAILABLE_INFO,
        "¿Qué hay de comer hoy?": I.UNAVAILABLE_INFO,
        "¿Cuál es el menú?": I.UNAVAILABLE_INFO,
        "¿Qué puedes hacer?": I.HELP,
        "Oye Luna, ¿en qué me puedes ayudar?": I.HELP,
        "¿Qué cosas te puedo preguntar?": I.HELP,
        "¿Para qué sirves?": I.HELP,
    }

    def test_cobertura(self):
        otros = [OTROS["res002"], OTROS["res003"]]
        for pregunta, esperada in self.CASOS_COBERTURA.items():
            with self.subTest(pregunta=pregunta):
                self.assertEqual(I.clasificar(pregunta, {"maria"}, otros)["intencion"], esperada)

    def test_no_confunde_sintomas_ni_comidas(self):
        # las reglas nuevas no deben tapar emergencias, sintomas ni el horario con comidas
        self.assertEqual(I.clasificar("Me duele el pecho")["intencion"], I.EMERGENCY)
        # "tengo frio" no es el clima: Luna no puede traer una cobija, se lo pide al personal
        self.assertEqual(I.clasificar("Tengo frío")["intencion"], I.STAFF_REQUEST)
        self.assertEqual(I.clasificar("¿La tomo después de comer?")["intencion"], I.GET_MEDICATION_SCHEDULE)
        self.assertEqual(I.clasificar("Ya me di cuenta")["intencion"], I.UNKNOWN)

    def test_filtro_comida(self):
        self.assertEqual(I.clasificar("¿Qué me toca después de comer?")["filtro_comida"], "despues")

    # frases del uso real que se interpretaban mal (retroalimentacion del tester)
    CASOS_INTERPRETACION = {
        # nunca deben llegar a Gemini: podria sugerir tomar la medicina tarde o doble
        "Se me olvidó tomar mi pastilla": I.MISSED_DOSE,
        "No me han dado mi medicina": I.MISSED_DOSE,
        "No me tomé la pastilla de la mañana": I.MISSED_DOSE,
        "Se me olvidó tomarla": I.MISSED_DOSE,
        # Luna no puede llamar a nadie
        "Llama a la enfermera": I.STAFF_REQUEST,
        "Quiero ir al baño": I.STAFF_REQUEST,
        "Tengo hambre": I.STAFF_REQUEST,
        "Quiero hablar con mi hija": I.STAFF_REQUEST,
        "Necesito ayuda con mi medicina": I.STAFF_REQUEST,
        # respuestas cortas a "¿necesitas algo más?"
        "No": I.NOTHING_ELSE,
        "No, nada": I.NOTHING_ELSE,
        "Nada, gracias": I.NOTHING_ELSE,
        "Sí": I.ACKNOWLEDGE,
        "Mande": I.REPEAT,
        "¿Qué dijiste?": I.REPEAT,
        "Repíteme por favor": I.REPEAT,
        "No te entendí": I.REPEAT,
        # fecha que Gemini inventaba
        "¿Qué horas son?": I.GET_DATE_TIME,
        "¿En qué mes estamos?": I.GET_DATE_TIME,
        "¿A cuántos estamos hoy?": I.GET_DATE_TIME,
        # mal clasificadas
        "¿Qué hace la doctora?": I.UNKNOWN,
        "¿Qué hace esa pastilla?": I.MEDICATION_EXPLANATION,
        "¿Y qué hace?": I.MEDICATION_EXPLANATION,
        "Mi hija viene a verme": I.GET_APPOINTMENTS,
        "¿Viene mi hija hoy?": I.GET_APPOINTMENTS,
        "¿Mi hija tiene cita?": I.OTHER_RESIDENT,
        "Me caigo de sueño": I.UNKNOWN,
        "Me caí en el baño": I.EMERGENCY,
        "Necesito ayuda": I.EMERGENCY,
        "¿Cuál es la pastilla de la presión?": I.GET_MEDICATIONS,
        "¿Cuál es mi medicina de la noche?": I.GET_MEDICATIONS,
        "¿Tomo alguna medicina?": I.GET_MEDICATIONS,
        "¿Cómo se llama mi medicina?": I.GET_MEDICATIONS,
        "Me corté": I.SYMPTOM_REPORT,
        "Me siento muy cansada": I.SYMPTOM_REPORT,
        "¿Ya me toca comer?": I.UNAVAILABLE_INFO,
        "¿A qué hora es la comida?": I.UNAVAILABLE_INFO,
        "¿A qué hora tomo la pastilla de la comida?": I.GET_MEDICATION_SCHEDULE,
        "¿Dónde está Carlos?": I.OTHER_RESIDENT,
        "¿Qué tal está Dolores?": I.OTHER_RESIDENT,
    }

    def test_interpretacion(self):
        otros = [OTROS["res002"], OTROS["res003"]]
        for pregunta, esperada in self.CASOS_INTERPRETACION.items():
            with self.subTest(pregunta=pregunta):
                self.assertEqual(I.clasificar(pregunta, {"maria", "lopez"}, otros)["intencion"], esperada)

    def test_presentacion_con_apellido_y_tratamiento(self):
        propio = {"maria", "lopez"}
        pila = [{"carlos"}, {"maria"}]
        completos = [{"carlos", "lopez"}, {"maria", "perez"}]
        for frase, esperada in (("Soy María López", I.GREETING), ("Soy la señora María", I.GREETING),
                                ("Soy Carlos López", I.CHANGE_RESIDENT), ("Soy María Pérez", I.CHANGE_RESIDENT),
                                ("Soy diabética", I.UNKNOWN)):
            with self.subTest(frase=frase):
                self.assertEqual(I.clasificar(frase, propio, pila, completos)["intencion"], esperada)


class IdentidadTest(unittest.TestCase):
    def test_fecha_hablada(self):
        self.assertEqual(identidad.interpretar_fecha_hablada("10 de mayo de 1943"), {"dia": 10, "mes": 5, "anio": 1943})
        self.assertEqual(identidad.interpretar_fecha_hablada("primero de enero"), {"dia": 1, "mes": 1})
        self.assertEqual(identidad.interpretar_fecha_hablada("10/05/1943"), {"dia": 10, "mes": 5, "anio": 1943})

    def test_nombre_duplicado_pide_fecha_y_no_elige_al_azar(self):
        dos_marias = [dict(MARIA), {**MARIA, "id": "res009", "fecha_nacimiento": "1950-02-01"}]
        with patch.object(identidad, "buscar_residentes_por_nombre", return_value=dos_marias):
            self.assertEqual(identidad.resolver_residente("María"), (identidad.REQUIERE_FECHA, None))
            estado, residente = identidad.resolver_residente("María", "10 de mayo de 1943")
            self.assertEqual((estado, residente["id"]), (identidad.ENCONTRADO, "res001"))
            self.assertEqual(identidad.resolver_residente("María", "3 de julio")[0], identidad.NO_ENCONTRADO)


class BusquedaPorNombreTest(unittest.TestCase):
    def test_muletillas_no_impiden_encontrar_al_residente(self):
        from app.services import portada
        lista = [({"maria", "lopez"}, dict(MARIA)), ({"carlos", "ruiz"}, {**MARIA, "id": "res002", "nombre": "Carlos"})]
        with patch.object(portada, "_residentes", return_value=lista):
            for frase in ("Pues soy María", "Este... soy la señora María López, mucho gusto", "Oye Luna, soy María"):
                with self.subTest(frase=frase):
                    self.assertEqual([r["id"] for r in portada.buscar_residentes_por_nombre(frase)], ["res001"])
            # una palabra desconocida sigue sin identificar a nadie: no se adivina quien es
            self.assertEqual(portada.buscar_residentes_por_nombre("Soy María Fernanda"), [])


class AsistenteTest(unittest.TestCase):
    def setUp(self):
        gemini._cache.clear()
        gemini._pausa_hasta = 0
        self.contexto = {}
        self.sesion_vigente = True
        self.llamadas_api = []
        self.modelos_usados = []

        def obtener_sesion(_):
            if not self.sesion_vigente:
                return None
            return {"resident_id": "res001", "contexto": dict(self.contexto)}

        def guardar_contexto(_, contexto):
            self.contexto = contexto

        def llamar_api(clave, instrucciones, turnos, modelo):
            self.llamadas_api.append((instrucciones, turnos))
            self.modelos_usados.append(modelo)
            respuesta = MagicMock(status_code=200, ok=True)
            respuesta.json.return_value = {"candidates": [{"content": {"parts": [{"text": "**Respuesta** de Gemini."}]}}]}
            return respuesta

        self.cuota = MagicMock(return_value=(True, None, 99))
        parches = [
            patch.object(asistente.sesiones, "obtener_sesion", side_effect=obtener_sesion),
            patch.object(asistente.sesiones, "guardar_contexto", side_effect=guardar_contexto),
            patch.object(asistente.sesiones, "cerrar_sesion"),
            patch.object(asistente, "obtener_residente_publico", return_value=dict(MARIA)),
            patch.object(asistente, "nombres_de_residentes", return_value=NOMBRES),
            patch.object(asistente, "obtener_estado_del_dia", return_value="normal"),
            patch.object(asistente.medicacion, "medicamentos_activos", return_value=MEDICAMENTOS),
            patch.object(asistente.metricas, "registrar"),
            patch.object(gemini.cuota_gemini, "reservar", self.cuota),
            patch.object(gemini, "_llamar_api", side_effect=llamar_api),
            patch.object(gemini, "_leer_cache_persistente", return_value=None),
            patch.object(gemini, "_guardar_cache_persistente"),
            patch.object(config, "gemini_api_key", return_value="clave-de-prueba"),
        ]
        for parche in parches:
            parche.start()
            self.addCleanup(parche.stop)

    def preguntar(self, texto):
        return asistente.responder("sesion-de-prueba", texto)

    def test_conversacion_completa(self):
        r = self.preguntar("¿Qué medicamento me toca?")
        self.assertEqual(r["origen"], "local")
        self.assertIn("Te corresponde tomar Paracetamol", r["texto"])
        self.assertEqual(len(self.llamadas_api), 0)

        r = self.preguntar("¿Y para qué sirve?")
        self.assertEqual(r["origen"], "gemini")
        self.assertEqual(r["texto"], "Respuesta de Gemini.")  # sin markdown para el TTS
        self.assertEqual(len(self.llamadas_api), 1)
        enviado = str(self.llamadas_api[0])
        self.assertIn("Paracetamol 500 mg", enviado)
        for dato_personal in ("María", "López", "res001", "Losartán", "1943", "jardinería"):
            self.assertNotIn(dato_personal, enviado)

        r = self.preguntar("¿Cuántos años tengo?")
        self.assertRegex(r["texto"], r"^Tienes \d+ años")
        self.assertEqual(len(self.llamadas_api), 1)

        r = self.preguntar("Cuéntame un chiste.")
        self.assertEqual(r["origen"], "gemini")
        self.assertEqual(len(self.llamadas_api), 2)

        r = self.preguntar("¿Qué medicamentos toma Carlos?")
        self.assertEqual(r["intencion"], I.OTHER_RESIDENT)
        self.assertIn("Solo puedo darte información sobre ti", r["texto"])
        self.assertEqual(len(self.llamadas_api), 2)

    def test_consultas_locales_no_usan_gemini(self):
        for pregunta in ("¿Cómo me llamo?", "¿Cuántos años tengo?", "¿Qué medicamentos tomo?",
                         "¿Qué medicina me toca?", "¿A qué hora tomo mi medicamento?",
                         "¿Qué tengo programado hoy?", "¿Cuál es mi estado de salud?",
                         "¿Qué medicamento me toca después de comer?"):
            with self.subTest(pregunta=pregunta):
                self.assertEqual(self.preguntar(pregunta)["origen"], "local")
        self.assertEqual(self.llamadas_api, [])
        self.cuota.assert_not_called()

    def test_despues_de_comer_usa_indicaciones(self):
        r = self.preguntar("¿Qué medicamento me toca después de comer?")
        self.assertIn("Paracetamol", r["texto"])
        self.assertNotIn("Losartán", r["texto"])

    def test_explicacion_repetida_sale_de_cache_sin_gastar_cuota(self):
        self.preguntar("¿Para qué sirve el paracetamol?")
        r = self.preguntar("¿Para qué sirve el paracetamol?")
        self.assertEqual(r["origen"], "cache")
        self.assertEqual(len(self.llamadas_api), 1)
        self.assertEqual(self.cuota.call_count, 1)

    def test_cuota_agotada_no_llama_y_responde_amable(self):
        self.cuota.return_value = (False, "cuota_diaria", 0)
        r = self.preguntar("Cuéntame un chiste.")
        self.assertEqual(r["texto"], GEMINI_NO_DISPONIBLE)
        self.assertEqual(self.llamadas_api, [])
        # las consultas estructuradas siguen funcionando
        self.assertEqual(self.preguntar("¿Cuántos años tengo?")["origen"], "local")

    def test_rate_limit_y_errores_no_llegan_al_residente(self):
        respuesta = MagicMock(status_code=429, ok=False)
        with patch.object(gemini, "_llamar_api", return_value=respuesta):
            r = self.preguntar("Cuéntame un chiste.")
        self.assertEqual(r["texto"], GEMINI_NO_DISPONIBLE)
        self.assertNotIn("429", r["texto"])

    def test_timeout(self):
        import requests
        with patch.object(gemini, "_llamar_api", side_effect=requests.Timeout()):
            self.assertEqual(self.preguntar("Estoy aburrido.")["texto"], GEMINI_NO_DISPONIBLE)

    def test_sin_api_key(self):
        with patch.object(config, "gemini_api_key", return_value=None):
            self.assertEqual(self.preguntar("Estoy aburrido.")["texto"], GEMINI_NO_DISPONIBLE)
        self.cuota.assert_not_called()

    def test_seguridad_medica_y_emergencias_sin_gemini(self):
        self.assertEqual(self.preguntar("¿Puedo dejar de tomar este medicamento?")["texto"], CONSEJO_MEDICO)
        r = self.preguntar("Me duele mucho el pecho")
        self.assertEqual(r["texto"], EMERGENCIA)
        self.assertTrue(r["alerta"])
        self.assertEqual(self.llamadas_api, [])

    def test_otra_persona_se_presenta_y_se_cierra_la_sesion(self):
        r = self.preguntar("Soy Carlos")
        self.assertEqual(r["intencion"], I.CHANGE_RESIDENT)
        self.assertFalse(r["sesion_activa"])
        self.assertNotIn("María", r["texto"])
        asistente.sesiones.cerrar_sesion.assert_called_once()

    def test_leer_mi_informacion_es_local(self):
        proxima = {"medicamento": "Paracetamol", "dosis": "500 mg", "proxima_toma": None}
        with patch.object(asistente, "calcular_proxima_medicacion", return_value=proxima):
            r = self.preguntar("Léeme mi información")
        self.assertEqual(r["origen"], "local")
        self.assertIn("María", r["texto"])
        self.assertEqual(self.llamadas_api, [])

    def test_despedida_cierra_la_sesion(self):
        r = self.preguntar("Adiós")
        self.assertFalse(r["sesion_activa"])
        asistente.sesiones.cerrar_sesion.assert_called_once()

    def test_sesion_expirada(self):
        self.sesion_vigente = False
        r = self.preguntar("¿Cuántos años tengo?")
        self.assertFalse(r["sesion_activa"])
        self.assertEqual(r["texto"], SESION_EXPIRADA)

    def test_nombre_del_medicamento_sin_decir_medicina(self):
        r = self.preguntar("¿Qué es el losartán?")
        self.assertEqual(r["intencion"], I.MEDICATION_EXPLANATION)
        self.assertIn("Losartán 50 mg", str(self.llamadas_api[-1]))
        r = self.preguntar("¿Cuándo me toca el paracetamol?")
        self.assertEqual(r["intencion"], I.GET_MEDICATION_SCHEDULE)
        self.assertIn("Paracetamol", r["texto"])

    def test_dosis_olvidada_no_usa_gemini(self):
        r = self.preguntar("Se me olvidó tomar mi pastilla")
        self.assertIn("No tomes ninguna dosis extra", r["texto"])
        self.assertEqual(self.llamadas_api, [])

    def test_repetir_la_ultima_respuesta(self):
        primera = self.preguntar("¿Cuántos años tengo?")["texto"]
        self.assertEqual(self.preguntar("¿Mande?")["texto"], primera)
        self.assertEqual(self.preguntar("Otra vez")["texto"], primera)

    def test_nada_mas_deja_de_escuchar_sin_cerrar_la_sesion(self):
        r = self.preguntar("No, nada")
        self.assertFalse(r["seguir_escuchando"])
        self.assertTrue(r["sesion_activa"])
        asistente.sesiones.cerrar_sesion.assert_not_called()
        self.assertTrue(self.preguntar("¿Cuántos años tengo?")["seguir_escuchando"])

    def test_gemini_conoce_la_fecha(self):
        self.preguntar("Cuéntame un chiste.")
        self.assertIn("Hoy es", self.llamadas_api[-1][0])

    def test_presentarse_con_apellido_no_cierra_la_sesion(self):
        r = self.preguntar("Soy María López")
        self.assertEqual(r["intencion"], I.GREETING)
        self.assertTrue(r["sesion_activa"])
        self.assertEqual(self.preguntar("Soy María Pérez")["intencion"], I.CHANGE_RESIDENT)

    def test_memoria_corta_no_guarda_datos_medicos(self):
        self.preguntar("¿Qué medicamentos tomo?")
        self.preguntar("Cuéntame un chiste.")
        self.preguntar("Otro, por favor.")
        enviado = str(self.llamadas_api[-1])
        self.assertIn("Cuéntame un chiste.", enviado)
        self.assertNotIn("Losartán", enviado)

    def test_gemini_saturado_reintenta_con_el_modelo_de_respaldo(self):
        exito = MagicMock(status_code=200, ok=True)
        exito.json.return_value = {"candidates": [{"content": {"parts": [{"text": "Hola desde el respaldo."}]}}]}
        saturado = MagicMock(status_code=503, ok=False)
        saturado.json.return_value = {"error": {"message": "high demand"}}
        modelos = []

        def llamar_api(clave, instrucciones, turnos, modelo):
            modelos.append(modelo)
            return saturado if modelo == config.GEMINI_MODEL else exito

        with patch.object(gemini, "_llamar_api", side_effect=llamar_api):
            r = self.preguntar("Cuéntame un chiste.")
        self.assertEqual(r["texto"], "Hola desde el respaldo.")
        self.assertEqual(modelos, [config.GEMINI_MODEL, config.GEMINI_MODEL_RESPALDO])
        self.assertEqual(self.cuota.call_count, 1)  # los dos intentos cuentan como una sola pregunta

    def test_gemini_lento_lanza_un_segundo_intento_y_usa_el_primero_en_llegar(self):
        import threading
        import time
        primero_liberado = threading.Event()
        exito = MagicMock(status_code=200, ok=True)
        exito.json.return_value = {"candidates": [{"content": {"parts": [{"text": "Respuesta rápida."}]}}]}
        llamadas = []

        def llamar_api(clave, instrucciones, turnos, modelo):
            llamadas.append(modelo)
            if len(llamadas) == 1:
                primero_liberado.wait(2)  # el primer intento se queda colgado
            return exito

        with patch.object(config, "GEMINI_SEGUNDO_INTENTO_SECONDS", 0.05), \
                patch.object(gemini, "_llamar_api", side_effect=llamar_api):
            inicio = time.monotonic()
            r = self.preguntar("Cuéntame un chiste.")
            primero_liberado.set()
        self.assertEqual(r["texto"], "Respuesta rápida.")
        self.assertLess(time.monotonic() - inicio, 1)
        self.assertEqual(llamadas, [config.GEMINI_MODEL, config.GEMINI_MODEL])

    def test_rate_limit_no_reintenta(self):
        with patch.object(gemini, "_llamar_api", return_value=MagicMock(status_code=429, ok=False)) as api:
            self.preguntar("Cuéntame un chiste.")
        self.assertEqual(api.call_count, 1)

    def test_explicacion_guardada_en_firestore_no_llama_a_gemini(self):
        with patch.object(gemini, "_leer_cache_persistente", return_value="Sirve para el dolor."):
            r = self.preguntar("¿Para qué sirve el paracetamol?")
        self.assertEqual((r["origen"], r["texto"]), ("cache", "Sirve para el dolor."))
        self.assertEqual(self.llamadas_api, [])
        self.cuota.assert_not_called()

    def test_explicacion_nueva_se_guarda_en_firestore(self):
        self.preguntar("¿Para qué sirve el paracetamol?")
        gemini._ejecutor.submit(lambda: None).result()  # espera la escritura en segundo plano
        gemini._guardar_cache_persistente.assert_called_once()


    def test_ayuda_es_local_y_no_usa_gemini(self):
        r = self.preguntar("¿Qué puedes hacer?")
        self.assertEqual((r["intencion"], r["origen"]), (I.HELP, "local"))
        self.assertIn("medicamento", r["texto"])
        self.assertEqual(self.llamadas_api, [])
        # "¿para qué sirve?" (el medicamento) no se confunde con "¿para qué sirves?" (Luna)
        self.assertEqual(self.preguntar("¿Para qué sirve el paracetamol?")["intencion"], I.MEDICATION_EXPLANATION)


class DeshacerRegistroTest(unittest.TestCase):
    def setUp(self):
        from app.services import registros
        self.registros = registros
        self.ahora = datetime(2026, 10, 14, 12, 0)
        self.datos = {"id_enfermero": "enf1", "fecha_hora": (self.ahora - timedelta(minutes=3)).isoformat(),
                      "medicamento_id": "m1"}
        self.db = MagicMock()
        documento = self.db.collection.return_value.document.return_value.collection.return_value.document.return_value
        documento.get.return_value = MagicMock(exists=True, to_dict=lambda: self.datos)
        self.documento = documento
        parche = patch.object(registros, "db", self.db)
        parche.start()
        self.addCleanup(parche.stop)

    def deshacer(self, tipo="salud", uid="enf1"):
        return self.registros.deshacer_registro("res001", tipo, "r1", uid, ahora=self.ahora)

    def test_quien_lo_guardo_puede_deshacerlo_al_momento(self):
        self.assertEqual(self.deshacer(), {})
        self.documento.delete.assert_called_once()

    def test_otra_persona_no_puede_deshacerlo(self):
        with self.assertRaises(self.registros.NoSePuedeDeshacer):
            self.deshacer(uid="enf2")
        self.documento.delete.assert_not_called()

    def test_despues_de_unos_minutos_ya_no_se_puede(self):
        self.datos["fecha_hora"] = (self.ahora - timedelta(minutes=30)).isoformat()
        with self.assertRaises(self.registros.NoSePuedeDeshacer):
            self.deshacer()
        self.documento.delete.assert_not_called()

    def test_deshacer_una_toma_regresa_a_la_toma_anterior(self):
        anterior = (self.ahora - timedelta(hours=8)).isoformat()
        self.documento.get.side_effect = [
            MagicMock(exists=True, to_dict=lambda: self.datos),
            MagicMock(exists=True, to_dict=lambda: {"frecuencia": "Cada 8 horas"}),
        ]
        with patch.object(self.registros, "obtener_ultima_administracion", return_value={"fecha_hora": anterior}):
            resultado = self.deshacer(tipo="administracion")
        self.documento.update.assert_called_once_with({"ultima_administracion": anterior})
        self.assertEqual(resultado["proxima_toma"], self.ahora.isoformat())


class MedicamentoTerminadoTest(unittest.TestCase):
    def test_la_tarjeta_y_luna_ignoran_un_tratamiento_terminado(self):
        # caso real: la tarjeta mostraba Paracetamol y Luna decia que no habia medicamentos
        from app.services import medicacion, portada
        ayer = (datetime.now() - timedelta(days=4)).date().isoformat()
        terminado = {"id": "m1", "nombre": "Paracetamol", "dosis": "500 mg", "frecuencia": "Cada 8 horas",
                     "estado": "Activo", "fecha_termino": ayer,
                     "proxima_toma": (datetime.now() + timedelta(hours=2)).isoformat()}
        with patch.object(medicacion, "obtener_medicamentos", return_value=[terminado]):
            self.assertEqual(portada.calcular_proxima_medicacion("res001")["medicamento"], None)
            self.assertEqual(medicacion.medicamentos_activos("res001"), [])
        vigente = {**terminado, "fecha_termino": None}
        with patch.object(medicacion, "obtener_medicamentos", return_value=[vigente]):
            self.assertEqual(portada.calcular_proxima_medicacion("res001")["medicamento"], "Paracetamol")


class TarjetaYLunaCoincidenTest(unittest.TestCase):
    def test_bienvenida_no_anuncia_como_pendiente_una_toma_atrasada(self):
        from app.services.dictado import construir_texto
        pasada = (datetime.now() - timedelta(hours=2)).isoformat()
        texto = construir_texto(MARIA, {"medicamento": "Losartán", "dosis": "50 mg", "proxima_toma": pasada}, "normal")
        self.assertIn("estaba programada", texto)
        self.assertIn("Avísale a tu enfermero", texto)
        self.assertNotIn("Tu próxima medicina", texto)

    def test_cada_respuesta_trae_las_tarjetas_actuales(self):
        from app.services import portada
        proxima = {"medicamento": "Paracetamol", "dosis": "500 mg", "proxima_toma": "2026-10-15T08:00:00"}
        with patch.object(asistente.sesiones, "obtener_sesion", return_value={"resident_id": "res001", "contexto": {}}),                 patch.object(asistente.sesiones, "guardar_contexto"),                 patch.object(asistente, "obtener_residente_publico", return_value=dict(MARIA)),                 patch.object(asistente, "nombres_de_residentes", return_value=NOMBRES),                 patch.object(asistente, "calcular_proxima_medicacion", return_value=proxima),                 patch.object(asistente, "obtener_estado_del_dia", return_value="atencion"),                 patch.object(asistente.metricas, "registrar"):
            r = asistente.responder("sesion", "¿Cuántos años tengo?")
        self.assertEqual(r["tarjetas"], {"proxima_medicacion": proxima, "estado": "atencion"})


class CacheResidentesTest(unittest.TestCase):
    def setUp(self):
        from app.services import portada
        self.portada = portada
        self.lecturas = []

        def leer():
            self.lecturas.append(1)
            return [({"maria"}, {"id": f"res{len(self.lecturas)}", "nombre": "María"})]

        parche = patch.object(portada, "_leer_residentes", side_effect=leer)
        parche.start()
        self.addCleanup(parche.stop)
        portada._residentes_cache.update(leido=0.0, lista=[], recargando=False)

    def test_lista_vencida_responde_al_instante_y_se_recarga_aparte(self):
        import threading
        p = self.portada
        self.assertEqual(p._residentes()[0][1]["id"], "res1")  # primera vez: se lee y se espera
        p._residentes_cache["leido"] -= p.RESIDENTES_VIGENCIA + 1

        hilos_antes = set(threading.enumerate())
        self.assertEqual(p._residentes()[0][1]["id"], "res1")  # vencida: responde con la anterior
        for hilo in set(threading.enumerate()) - hilos_antes:
            hilo.join(2)
        self.assertEqual(p._residentes()[0][1]["id"], "res2")
        self.assertEqual(len(self.lecturas), 2)


if __name__ == "__main__":
    unittest.main()
