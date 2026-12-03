# -*- coding: utf-8 -*-
"""Pruebas de la interfaz de voz (voz.py).

Solo prueban la lógica de texto (interpretar_respuesta) y las capacidades;
no requieren micrófono, altavoces ni las librerías instaladas.

Ejecutar con:  python -m unittest test_voz -v
"""

import unittest

import voz
from akinator import SI, NO, TAL_VEZ


class TestInterpretarRespuesta(unittest.TestCase):
    def test_si(self):
        for t in ["sí", "Si", "¡SÍ!", "claro", "correcto", "afirmativo",
                  "sip", "exacto", "asi es"]:
            self.assertEqual(voz.interpretar_respuesta(t), SI, t)

    def test_no(self):
        for t in ["no", "No", "nunca", "negativo", "para nada", "jamás", "nop"]:
            self.assertEqual(voz.interpretar_respuesta(t), NO, t)

    def test_tal_vez(self):
        for t in ["tal vez", "quizás", "puede ser", "no sé", "a veces",
                  "probablemente", "no estoy seguro"]:
            self.assertEqual(voz.interpretar_respuesta(t), TAL_VEZ, t)

    def test_creo_que(self):
        self.assertEqual(voz.interpretar_respuesta("creo que sí"), SI)
        self.assertEqual(voz.interpretar_respuesta("creo que no"), NO)

    def test_desconocido_o_vacio(self):
        self.assertIsNone(voz.interpretar_respuesta(""))
        self.assertIsNone(voz.interpretar_respuesta("   "))
        self.assertIsNone(voz.interpretar_respuesta("mmmh"))
        self.assertIsNone(voz.interpretar_respuesta(None))


class TestCapacidades(unittest.TestCase):
    def test_capacidades_son_bool(self):
        self.assertIsInstance(voz.disponible_stt(), bool)
        self.assertIsInstance(voz.disponible_tts(), bool)


if __name__ == "__main__":
    unittest.main()