import unittest
from datetime import date

from app.services.reporte_voz import interpretar, interpretar_fechas, normalizar, FechaInvalida

HOY = date(2026, 10, 6)  # martes

RESIDENTES = [
    {"id": "r1", "nombre": "María", "apellidos": "López Pérez"},
    {"id": "r2", "nombre": "María", "apellidos": "Navarro"},
    {"id": "r3", "nombre": "José Luis", "apellidos": "Ramírez"},
    {"id": "r4", "nombre": "Dolores", "apellidos": "Luna"},
]


def fechas(texto):
    rango = interpretar_fechas(normalizar(texto), HOY)
    return tuple(f.isoformat() for f in rango) if rango else None


class FechasTest(unittest.TestCase):
    CASOS = {
        "del 1 al 7 de octubre": ("2026-10-01", "2026-10-06"),  # el fin no pasa de hoy
        "del 1 al 5 de octubre": ("2026-10-01", "2026-10-05"),
        "del uno al cinco de octubre": ("2026-10-01", "2026-10-05"),
        "del primero al tres de octubre": ("2026-10-01", "2026-10-03"),
        "del 28 de septiembre al 2 de octubre": ("2026-09-28", "2026-10-02"),
        "desde el 28 de septiembre hasta el 2 de octubre": ("2026-09-28", "2026-10-02"),
        "entre el 10 y el 20 de septiembre": ("2026-09-10", "2026-09-20"),
        "del 28 al 3 de octubre": ("2026-09-28", "2026-10-03"),
        "del 28 al 3 de enero de 2026": ("2025-12-28", "2026-01-03"),
        "del 3 de octubre": ("2026-10-03", "2026-10-03"),
        "el tres de octubre": ("2026-10-03", "2026-10-03"),
        "del día 15 de septiembre": ("2026-09-15", "2026-09-15"),
        "del 20 de diciembre": ("2025-12-20", "2025-12-20"),  # todavia no llega este año
        "del 3 de octubre de 2025": ("2025-10-03", "2025-10-03"),
        "del 3 de octubre del dos mil veinticinco": ("2025-10-03", "2025-10-03"),
        "desde el 1 de octubre hasta hoy": ("2026-10-01", "2026-10-06"),
        "del 1 al 4": ("2026-10-01", "2026-10-04"),
        "de hoy": ("2026-10-06", "2026-10-06"),
        "de ayer": ("2026-10-05", "2026-10-05"),
        "de antier": ("2026-10-04", "2026-10-04"),
        "de esta semana": ("2026-10-05", "2026-10-06"),
        "de la semana pasada": ("2026-09-28", "2026-10-04"),
        "de la última semana": ("2026-09-30", "2026-10-06"),
        "de este mes": ("2026-10-01", "2026-10-06"),
        "del mes pasado": ("2026-09-01", "2026-09-30"),
        "de los últimos 15 días": ("2026-09-22", "2026-10-06"),
        "de los últimos diez días": ("2026-09-27", "2026-10-06"),
        "del mes de agosto": ("2026-08-01", "2026-08-31"),
        "de septiembre": ("2026-09-01", "2026-09-30"),
    }

    def test_casos(self):
        for texto, esperado in self.CASOS.items():
            with self.subTest(texto=texto):
                self.assertEqual(fechas(texto), esperado)

    def test_sin_fecha(self):
        self.assertIsNone(fechas("genera un reporte de maria"))

    def test_fechas_invalidas(self):
        for texto in ["del 31 de septiembre", "del 1 de enero al 31 de diciembre de 2025",
                      "del 7 al 9 de octubre", "del 7 de octubre"]:
            with self.subTest(texto=texto), self.assertRaises(FechaInvalida):
                fechas(texto)


class PedidoTest(unittest.TestCase):
    def pedir(self, texto):
        return interpretar(texto, RESIDENTES, hoy=HOY)

    def test_pedido_completo(self):
        r = self.pedir("Oye Luna, genera un reporte de María López del 1 al 5 de octubre")
        self.assertTrue(r["listo"])
        self.assertEqual(r["residente"], {"id": "r1", "nombre_completo": "María López Pérez"})
        self.assertEqual((r["fecha_inicio"], r["fecha_fin"]), ("2026-10-01", "2026-10-05"))
        self.assertEqual(r["mensaje"], "Generando el reporte de María López Pérez del 1 al 5 de octubre.")

    def test_un_dia_y_meses_distintos(self):
        self.assertIn("del 3 de octubre.", self.pedir("reporte de José Luis del 3 de octubre")["mensaje"])
        self.assertIn("del 28 de septiembre al 2 de octubre",
                      self.pedir("reporte de Navarro del 28 de septiembre al 2 de octubre")["mensaje"])
        self.assertIn("de hoy", self.pedir("reporte de Ramírez de hoy")["mensaje"])

    def test_nombre_repetido_pide_apellido(self):
        r = self.pedir("genera el reporte de María de ayer")
        self.assertFalse(r["listo"])
        self.assertIsNone(r["residente"])
        self.assertIn("María López Pérez o María Navarro", r["mensaje"])
        # el frontend junta la respuesta con el pedido anterior
        r = self.pedir("genera el reporte de María de ayer Navarro")
        self.assertTrue(r["listo"])
        self.assertEqual(r["residente"]["id"], "r2")

    def test_falta_fecha(self):
        r = self.pedir("Oye Luna, genera un reporte de José Luis Ramírez")
        self.assertFalse(r["listo"])
        self.assertEqual(r["mensaje"], "¿De qué fechas quieres el reporte de José Luis Ramírez?")
        self.assertTrue(self.pedir("Oye Luna, genera un reporte de José Luis Ramírez de la semana pasada")["listo"])

    def test_falta_residente(self):
        r = self.pedir("genera un reporte de ayer")
        self.assertFalse(r["listo"])
        self.assertIn("¿De qué residente", r["mensaje"])

    def test_solo_palabra_clave(self):
        self.assertEqual(self.pedir("Oye Luna")["mensaje"], "¿De qué residente y de qué fechas quieres el reporte?")

    def test_la_palabra_clave_no_es_la_residente_luna(self):
        # "Oye Luna" no debe elegir a Dolores Luna; nombrarla si
        self.assertIsNone(self.pedir("Oye Luna, genera un reporte de ayer")["residente"])
        self.assertEqual(self.pedir("Oye Luna, reporte de Dolores Luna de ayer")["residente"]["id"], "r4")

    def test_fecha_imposible_lo_dice(self):
        r = self.pedir("reporte de Ramírez del 31 de septiembre")
        self.assertFalse(r["listo"])
        self.assertIn("no existe", r["mensaje"])


if __name__ == "__main__":
    unittest.main()
