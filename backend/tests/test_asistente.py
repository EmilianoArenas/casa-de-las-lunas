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
    }

    def test_cobertura(self):
        otros = [OTROS["res002"], OTROS["res003"]]
        for pregunta, esperada in self.CASOS_COBERTURA.items():
            with self.subTest(pregunta=pregunta):
                self.assertEqual(I.clasificar(pregunta, {"maria"}, otros)["intencion"], esperada)

    def test_no_confunde_sintomas_ni_comidas(self):
        # las reglas nuevas no deben tapar emergencias, sintomas ni el horario con comidas
        self.assertEqual(I.clasificar("Me duele el pecho")["intencion"], I.EMERGENCY)
        self.assertEqual(I.clasificar("Tengo frío")["intencion"], I.UNKNOWN)
        self.assertEqual(I.clasificar("¿La tomo después de comer?")["intencion"], I.GET_MEDICATION_SCHEDULE)
        self.assertEqual(I.clasificar("Ya me di cuenta")["intencion"], I.UNKNOWN)

    def test_filtro_comida(self):
        self.assertEqual(I.clasificar("¿Qué me toca después de comer?")["filtro_comida"], "despues")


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


class AsistenteTest(unittest.TestCase):
    def setUp(self):
        gemini._cache.clear()
        gemini._pausa_hasta = 0
        self.contexto = {}
        self.sesion_vigente = True
        self.llamadas_api = []

        def obtener_sesion(_):
            if not self.sesion_vigente:
                return None
            return {"resident_id": "res001", "contexto": dict(self.contexto)}

        def guardar_contexto(_, contexto):
            self.contexto = contexto

        def llamar_api(clave, instrucciones, turnos):
            self.llamadas_api.append((instrucciones, turnos))
            respuesta = MagicMock(status_code=200, ok=True)
            respuesta.json.return_value = {"candidates": [{"content": {"parts": [{"text": "**Respuesta** de Gemini."}]}}]}
            return respuesta

        self.cuota = MagicMock(return_value=(True, None, 99))
        parches = [
            patch.object(asistente.sesiones, "obtener_sesion", side_effect=obtener_sesion),
            patch.object(asistente.sesiones, "guardar_contexto", side_effect=guardar_contexto),
            patch.object(asistente.sesiones, "cerrar_sesion"),
            patch.object(asistente, "obtener_residente_publico", return_value=dict(MARIA)),
            patch.object(asistente, "nombres_de_residentes", return_value=OTROS),
            patch.object(asistente, "obtener_estado_del_dia", return_value="normal"),
            patch.object(asistente.medicacion, "medicamentos_activos", return_value=MEDICAMENTOS),
            patch.object(asistente.metricas, "registrar"),
            patch.object(gemini.cuota_gemini, "reservar", self.cuota),
            patch.object(gemini, "_llamar_api", side_effect=llamar_api),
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

    def test_memoria_corta_no_guarda_datos_medicos(self):
        self.preguntar("¿Qué medicamentos tomo?")
        self.preguntar("Cuéntame un chiste.")
        self.preguntar("Otro, por favor.")
        enviado = str(self.llamadas_api[-1])
        self.assertIn("Cuéntame un chiste.", enviado)
        self.assertNotIn("Losartán", enviado)


if __name__ == "__main__":
    unittest.main()
