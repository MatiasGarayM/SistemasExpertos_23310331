# -*- coding: utf-8 -*-
"""Pruebas del núcleo lógico (motor.py) usando la librería estándar.

Ejecutar con:
    python -m unittest test_motor -v
"""

import unittest

import motor


def formulas_de(texto):
    """Traduce un bloque 'ETIQUETA: frase' y devuelve (traductor, formulas)."""
    tr = motor.Traductor()
    fs = [(etq, frase, tr.traducir(frase))
          for etq, frase in motor.parsear_entrada(texto)]
    return tr, fs


class TestFormulas(unittest.TestCase):
    def test_formatear_raiz_y_parentesis(self):
        f = ('and', ('atom', 'p'), ('atom', 'q'))
        self.assertEqual(motor.formatear(f), 'p ∧ q')
        self.assertEqual(motor.formatear(f, False), '(p ∧ q)')

    def test_es_literal(self):
        self.assertTrue(motor.es_literal(('atom', 'p')))
        self.assertTrue(motor.es_literal(('not', ('atom', 'p'))))
        self.assertFalse(motor.es_literal(('and', ('atom', 'p'), ('atom', 'q'))))

    def test_complemento(self):
        p = ('atom', 'p')
        self.assertEqual(motor.complemento(p), ('not', p))
        self.assertEqual(motor.complemento(('not', p)), p)


class TestTraductor(unittest.TestCase):
    def test_condicional(self):
        self.assertEqual(motor.Traductor().traducir("si llueve entonces me quedo")[0], 'imp')

    def test_condicional_con_coma(self):
        self.assertEqual(motor.Traductor().traducir("si llueve, me quedo")[0], 'imp')

    def test_conjuncion_y_disyuncion(self):
        tr = motor.Traductor()
        self.assertEqual(tr.traducir("llueve y hace frio")[0], 'and')
        self.assertEqual(tr.traducir("llueve o hace frio")[0], 'or')

    def test_negacion(self):
        self.assertEqual(motor.Traductor().traducir("no estudio")[0], 'not')

    def test_bicondicional(self):
        self.assertEqual(motor.Traductor().traducir("apruebo si y solo si estudio")[0], 'iff')

    def test_precedencia_o_sobre_y(self):
        f = motor.Traductor().traducir("llueve o hace frio y esta nublado")
        self.assertEqual(f[0], 'or')
        self.assertEqual(f[2][0], 'and')


class TestClausulas(unittest.TestCase):
    def test_a_clausulas_implicacion(self):
        tr = motor.Traductor()
        cls = motor.a_clausulas(tr.traducir("si a entonces b"))
        self.assertEqual(len(cls), 1)
        cl = next(iter(cls))
        self.assertIn(('not', ('atom', 'p')), cl)
        self.assertIn(('atom', 'q'), cl)

class TestEncadenamiento(unittest.TestCase):
    TEXTO_CADENA = (
        "R1: Si llueve y hace frío, entonces me quedo en casa\n"
        "R2: Si me quedo en casa, entonces preparo café\n"
        "H1: Llueve\n"
        "H2: Hace frío")

    def test_adelante_deriva_meta(self):
        tr, fs = formulas_de(self.TEXTO_CADENA)
        hechos, reglas, _ = motor.extraer_reglas(fs)
        conocidos, pasos, contrad = motor.encadenar_adelante(hechos, reglas)
        self.assertIn(tr.traducir("preparo café"), conocidos)
        self.assertGreaterEqual(len(pasos), 2)
        self.assertEqual(contrad, [])

    def test_atras_demuestra(self):
        tr, fs = formulas_de(self.TEXTO_CADENA)
        hechos, reglas, _ = motor.extraer_reglas(fs)
        traza = motor.encadenar_atras(tr.traducir("preparo café"),
                                      {l for _, l in hechos}, reglas)
        self.assertTrue(traza["ok"])

    def test_atras_falla(self):
        tr, fs = formulas_de("R1: Si llueve entonces me quedo\nH1: Llueve")
        hechos, reglas, _ = motor.extraer_reglas(fs)
        traza = motor.encadenar_atras(tr.traducir("hace calor"),
                                      {l for _, l in hechos}, reglas)
        self.assertFalse(traza["ok"])
        self.assertIn(traza["tipo"], ("sin_regla", "fallo"))

    def test_atras_ciclo_no_cuelga(self):
        tr = motor.Traductor()
        f1 = tr.traducir("si a entonces b")
        f2 = tr.traducir("si b entonces a")
        _, reglas, _ = motor.extraer_reglas([("R1", "", f1), ("R2", "", f2)])
        traza = motor.encadenar_atras(tr.traducir("a"), set(), reglas)
        self.assertFalse(traza["ok"])

    def test_contrapositivas_resuelven_disyuncion(self):
        tr, fs = formulas_de(
            "R1: Llueve o hace frío\n"
            "R2: Si llueve, entonces me quedo en casa\n"
            "H1: No me quedo en casa")
        hechos, reglas, _ = motor.extraer_reglas(fs, usar_clausulas=True)
        conocidos, _, _ = motor.encadenar_adelante(hechos, reglas)
        self.assertIn(tr.traducir("hace frío"), conocidos)


class TestProceso(unittest.TestCase):
    def test_separar_meta(self):
        texto, meta = motor.separar_meta("META: Voy a trabajar\nH1: Llueve")
        self.assertEqual(meta, "Voy a trabajar")
        self.assertNotIn("META", texto)

    def test_parsear_entrada(self):
        kb = motor.parsear_entrada("R1: Si es de día\n# comentario\nEs de noche")
        self.assertEqual(kb[0], ("R1", "Si es de día"))
        self.assertEqual(kb[1], ("F2", "Es de noche"))

    def test_analizar_inconsistente(self):
        res = motor.analizar(motor.parsear_entrada("H1: Llueve\nH2: No llueve"))
        self.assertEqual(len(res["abiertas"]), 0)
        self.assertGreaterEqual(len(res["cerradas"]), 1)

    def test_render_dot_y_ascii(self):
        res = motor.analizar(motor.parsear_entrada(
            "R1: Si llueve entonces me quedo\nH1: Llueve"))
        self.assertTrue(motor.a_dot(res["raiz"], res["letras"]).startswith("digraph Tablero"))
        salida = []
        motor.dibujar_ascii(res["raiz"], "", "", res["letras"], salida)
        self.assertTrue(salida)

        hechos, reglas, _ = motor.extraer_reglas(res["formulas"])
        traza = motor.encadenar_atras(('atom', res["letras"][0]),
                                      {l for _, l in hechos}, reglas)
        self.assertTrue(motor.dot_atras(traza).startswith("digraph Atras"))
        salida2 = []
        motor.ascii_atras(traza, "", "", salida2)
        self.assertTrue(salida2)


class TestAPIAltoNivel(unittest.TestCase):
    CADENA = (
        "R1: Si llueve y hace frío, entonces me quedo en casa\n"
        "R2: Si me quedo en casa, entonces preparo café\n"
        "H1: Llueve\n"
        "H2: Hace frío")

    def test_encadenar_deduce_en_directo(self):
        tr, fs = formulas_de(self.CADENA)
        res = motor.encadenar(fs, tr.traducir("preparo café"))
        self.assertEqual(res["estado"], "deducida")
        self.assertEqual(res["modo"], "directo")
        self.assertFalse(res["auto"])
        self.assertTrue(res["traza_atras"]["ok"])

    def test_encadenar_auto_clausulas(self):
        tr, fs = formulas_de(
            "R1: Llueve o hace frío\n"
            "R2: Si llueve, entonces me quedo en casa\n"
            "H1: No me quedo en casa")
        res = motor.encadenar(fs, tr.traducir("hace frío"))
        self.assertEqual(res["estado"], "deducida")
        self.assertTrue(res["auto"])
        self.assertEqual(res["modo"], "clausulas")

    def test_encadenar_meta_negada(self):
        tr, fs = formulas_de("H1: No llueve")
        res = motor.encadenar(fs, tr.traducir("llueve"))
        self.assertEqual(res["estado"], "negada")

    def test_encadenar_sin_meta(self):
        _, fs = formulas_de(self.CADENA)
        res = motor.encadenar(fs, None)
        self.assertEqual(res["estado"], "sin_meta")
        self.assertNotIn("traza_atras", res)

    def test_explicacion_adelante(self):
        tr, fs = formulas_de(self.CADENA)
        res = motor.encadenar(fs, tr.traducir("preparo café"))
        lineas = motor.explicacion_adelante(res["pasos"], tr)
        self.assertTrue(lineas)
        self.assertIn("Paso 1", lineas[0])

    def test_explicacion_atras(self):
        tr, fs = formulas_de(self.CADENA)
        res = motor.encadenar(fs, tr.traducir("preparo café"))
        lineas = motor.explicacion_atras(res["traza_atras"], tr)
        self.assertTrue(lineas)
        self.assertTrue(any("Para" in l for l in lineas))

    def test_encadenar_ciclo_no_cuelga(self):
        tr = motor.Traductor()
        f1 = tr.traducir("si a entonces b")
        f2 = tr.traducir("si b entonces a")
        res = motor.encadenar([("R1", "", f1), ("R2", "", f2)], tr.traducir("a"))
        self.assertEqual(res["estado"], "desconocida")
        self.assertFalse(res["traza_atras"]["ok"])


if __name__ == "__main__":
    unittest.main()
