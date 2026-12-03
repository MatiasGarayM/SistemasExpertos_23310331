# -*- coding: utf-8 -*-
"""
akinator.py - Lógica del juego tipo Akinator (sin interfaz).

Modelo:
  * Cada entidad (p. ej. 'perro') tiene un conjunto de rasgos verdaderos;
    cualquier rasgo que no esté en el conjunto se considera falso.
  * Cada rasgo se corresponde con una pregunta de sí/no (PREGUNTAS).
  * El juego mantiene un conjunto de candidatas y, tras cada respuesta,
    elimina las incompatibles y elige la pregunta más informativa
    (mayor ganancia de información, i.e. el reparto más balanceado).
  * Para "demostrar" la conjetura se reutiliza el motor de encadenamiento.

Este módulo NO importa streamlit: es lógica pura y reutilizable.
"""

import math
from collections import namedtuple

import motor

# Una entidad tiene un nombre y el conjunto de rasgos que son VERDADEROS.
Entidad = namedtuple("Entidad", "nombre rasgos")


# Catálogo de preguntas: clave de rasgo -> pregunta en español.
PREGUNTAS = {
    "animal": "¿Es un animal?",
    "mascota": "¿Es una mascota?",
    "pelo": "¿Tiene pelo?",
    "ladra": "¿Ladra?",
    "maulla": "¿Maúlla?",
    "vuela": "¿Puede volar?",
    "agua": "¿Vive en el agua?",
    "grande": "¿Es un animal grande?",
}

# Base de conocimiento inicial (cada entidad con sus rasgos verdaderos).
BASE_INICIAL = [
    Entidad("perro", frozenset({"animal", "mascota", "pelo", "ladra"})),
    Entidad("gato", frozenset({"animal", "mascota", "pelo", "maulla"})),
    Entidad("pez", frozenset({"animal", "agua"})),
    Entidad("loro", frozenset({"animal", "mascota", "vuela"})),
    Entidad("león", frozenset({"animal", "grande", "pelo"})),
    Entidad("águila", frozenset({"animal", "vuela", "grande"})),
]

# Respuestas válidas.
SI, NO, TAL_VEZ = "si", "no", "tal_vez"


def rasgos_totales(candidatas):
    """Conjunto de todas las claves de rasgo presentes en las candidatas."""
    tot = set()
    for e in candidatas:
        tot |= set(e.rasgos)
    return tot


def filtrar(candidatas, rasgo, respuesta):
    """Candidatas compatibles con una respuesta a `rasgo`.
    'si' deja las que TIENEN el rasgo; 'no' las que NO lo tienen;
    'tal_vez' no elimina a nadie."""
    if respuesta == SI:
        return [e for e in candidatas if rasgo in e.rasgos]
    if respuesta == NO:
        return [e for e in candidatas if rasgo not in e.rasgos]
    return list(candidatas)

def _log2(x):
    return math.log2(x) if x > 0 else 0.0


def _ganancia(n, k):
    """Ganancia de información esperada al preguntar un rasgo que `k` de `n`
    candidatas poseen (entidades equiprobables). Equivale a minimizar el
    tamaño esperado del subconjunto restante."""
    restante = (k / n) * _log2(k) + ((n - k) / n) * _log2(n - k)
    return _log2(n) - restante


def elegir_pregunta(candidatas, ya_preguntadas):
    """Clave del rasgo (no preguntado) con mayor ganancia de información, o
    None si no queda ninguna pregunta que discrimine a las candidatas."""
    n = len(candidatas)
    if n <= 1:
        return None
    ya = set(ya_preguntadas)
    mejor, mejor_gan = None, -1.0
    for rasgo in sorted(rasgos_totales(candidatas) - ya):
        k = sum(1 for e in candidatas if rasgo in e.rasgos)
        if k == 0 or k == n:
            continue  # no discrimina (todas sí o todas no)
        gan = _ganancia(n, k)
        if gan > mejor_gan:
            mejor_gan, mejor = gan, rasgo
    return mejor

def nueva_partida(base=None):
    """Crea el estado inicial de una partida."""
    base = list(base) if base is not None else list(BASE_INICIAL)
    return {
        "base": base,
        "candidatas": list(base),
        "preguntadas": [],   # lista de (rasgo, respuesta)
        "historial": [],     # lista de {rasgo, pregunta, respuesta}
        "estado": "jugando",  # jugando | adivinado | sin_candidatas | sin_preguntas
        "conjetura": None,
    }


def _actualizar_estado(estado):
    """Recalcula candidatas restantes y el estado de la partida."""
    cands = estado["candidatas"]
    if not cands:
        estado["estado"], estado["conjetura"] = "sin_candidatas", None
    elif len(cands) == 1:
        estado["estado"], estado["conjetura"] = "adivinado", cands[0]
    elif elegir_pregunta(cands, [r for r, _ in estado["preguntadas"]]) is None:
        estado["estado"], estado["conjetura"] = "sin_preguntas", None
    else:
        estado["estado"], estado["conjetura"] = "jugando", None


def siguiente_pregunta(estado):
    """Devuelve (clave, texto) de la próxima pregunta, o None si no procede."""
    if estado["estado"] != "jugando":
        return None
    rasgo = elegir_pregunta(estado["candidatas"], [r for r, _ in estado["preguntadas"]])
    return (rasgo, PREGUNTAS.get(rasgo, rasgo)) if rasgo else None


def responder(estado, rasgo, respuesta):
    """Registra una respuesta, filtra candidatas y actualiza el estado."""
    estado["preguntadas"].append((rasgo, respuesta))
    estado["historial"].append({
        "rasgo": rasgo,
        "pregunta": PREGUNTAS.get(rasgo, rasgo),
        "respuesta": respuesta,
    })
    estado["candidatas"] = filtrar(estado["candidatas"], rasgo, respuesta)
    _actualizar_estado(estado)
    return estado


def descartar_conjetura(estado):
    """Descarta la conjetura actual (el usuario dice que no es esa) y recalcula."""
    if estado["conjetura"] is not None:
        estado["candidatas"] = [e for e in estado["candidatas"]
                                if e.nombre != estado["conjetura"].nombre]
        estado["conjetura"] = None
        _actualizar_estado(estado)
    return estado

def aprender(estado, nombre, rasgos_extra=None):
    """Añade a la base una nueva entidad con los rasgos respondidos 'sí'
    (más los `rasgos_extra` que se indiquen). Devuelve la nueva Entidad."""
    si = {r for r, resp in estado["preguntadas"] if resp == SI}
    if rasgos_extra:
        si |= set(rasgos_extra)
    nueva = Entidad(nombre.strip(), frozenset(si))
    estado["base"].append(nueva)
    return nueva


def texto_regla(entidad):
    """Texto legible de la regla que define a la entidad: rasgos → entidad."""
    if not entidad.rasgos:
        return f"{entidad.nombre} (sin rasgos)"
    return "Si " + " y ".join(sorted(entidad.rasgos)) + f", entonces {entidad.nombre}"


def confirmar_con_motor(estado, entidad):
    """Reutiliza el motor de encadenamiento para intentar 'demostrar' la
    entidad a partir de los rasgos respondidos 'sí'. Devuelve el dict de
    motor.encadenar (estado/origen/pasos/traza_atras...)."""
    tr = motor.Traductor()
    formulas = []
    preguntados = set()
    for rasgo, resp in estado["preguntadas"]:
        preguntados.add(rasgo)
        if resp == SI:
            formulas.append((rasgo, rasgo, tr.traducir(rasgo)))
    # Regla de la entidad usando solo los rasgos de los que ya hay evidencia
    # (así la demostración por encadenamiento realmente se dispara).
    premisas = sorted(r for r in entidad.rasgos if r in preguntados)
    if premisas:
        regla_txt = "Si " + " y ".join(premisas) + f", entonces {entidad.nombre}"
        formulas.append(("E", regla_txt, tr.traducir(regla_txt)))
    meta = tr.traducir(entidad.nombre)
    res = motor.encadenar(formulas, meta)
    res["tr"] = tr
    return res