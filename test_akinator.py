# -*- coding: utf-8 -*-
"""Pruebas de la lógica del juego tipo Akinator (akinator.py).

Ejecutar con:  python -m unittest test_akinator -v
"""

import unittest

import akinator


class TestFiltrado(unittest.TestCase):
    def setUp(self):
        self.base = akinator.BASE_INICIAL

    def test_filtrar_si(self):
        r = akinator.filtrar(self.base, "mascota", akinator.SI)
        self.assertTrue(all("mascota" in e.rasgos for e in r))
        self.assertEqual({e.nombre for e in r}, {"perro", "gato", "loro"})

    def test_filtrar_no(self):
        r = akinator.filtrar(self.base, "mascota", akinator.NO)
        self.assertTrue(all("mascota" not in e.rasgos for e in r))
        self.assertEqual({e.nombre for e in r}, {"pez", "león", "águila"})

    def test_filtrar_tal_vez_no_elimina(self):
        r = akinator.filtrar(self.base, "pelo", akinator.TAL_VEZ)
        self.assertEqual(len(r), len(self.base))


class TestPreguntas(unittest.TestCase):
    def test_elegir_pregunta_discrimina(self):
        rasgo, texto = akinator.siguiente_pregunta(akinator.nueva_partida())
        self.assertIn(rasgo, akinator.PREGUNTAS)
        self.assertTrue(texto.endswith("?"))

    def test_una_sola_candidata_no_pregunta(self):
        g = akinator.nueva_partida()
        g["candidatas"] = g["candidatas"][:1]
        self.assertIsNone(akinator.elegir_pregunta(g["candidatas"], []))


class TestPartida(unittest.TestCase):
    def test_adivina_perro(self):
        g = akinator.nueva_partida()
        akinator.responder(g, "mascota", akinator.SI)
        akinator.responder(g, "pelo", akinator.SI)
        akinator.responder(g, "ladra", akinator.SI)
        self.assertEqual(g["estado"], "adivinado")
        self.assertEqual(g["conjetura"].nombre, "perro")

    def test_adivina_gato(self):
        g = akinator.nueva_partida()
        akinator.responder(g, "mascota", akinator.SI)
        akinator.responder(g, "pelo", akinator.SI)
        akinator.responder(g, "maulla", akinator.SI)
        self.assertEqual(g["estado"], "adivinado")
        self.assertEqual(g["conjetura"].nombre, "gato")

    def test_descartar_conjetura_deja_sin_candidatas(self):
        g = akinator.nueva_partida()
        akinator.responder(g, "mascota", akinator.SI)
        akinator.responder(g, "pelo", akinator.SI)
        akinator.responder(g, "ladra", akinator.SI)  # queda solo perro
        self.assertEqual(g["conjetura"].nombre, "perro")
        akinator.descartar_conjetura(g)
        self.assertEqual(g["estado"], "sin_candidatas")

    def test_aprender_nueva_entidad(self):
        g = akinator.nueva_partida()
        akinator.responder(g, "mascota", akinator.SI)
        akinator.responder(g, "agua", akinator.SI)
        n = akinator.aprender(g, "delfín")
        self.assertEqual(n.nombre, "delfín")
        self.assertIn("mascota", n.rasgos)
        self.assertIn("agua", n.rasgos)
        self.assertIn(n, g["base"])


class TestConfirmacionMotor(unittest.TestCase):
    def test_confirmar_deduce(self):
        g = akinator.nueva_partida()
        for r in ("animal", "mascota", "pelo", "ladra"):
            akinator.responder(g, r, akinator.SI)
        conf = akinator.confirmar_con_motor(g, g["conjetura"])
        self.assertEqual(conf["estado"], "deducida")


if __name__ == "__main__":
    unittest.main()