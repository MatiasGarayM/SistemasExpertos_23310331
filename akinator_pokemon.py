# -*- coding: utf-8 -*-
"""
akinator_pokemon.py - Versión Pokémon del juego tipo Akinator.
"""

import math
from collections import namedtuple
import motor

Entidad = namedtuple("Entidad", "nombre rasgos")

# PREGUNTAS: clave de rasgo -> pregunta en español
PREGUNTAS = {
    # Tipos
    "tipo_electrico": "¿Es de tipo Eléctrico?",
    "tipo_fuego": "¿Es de tipo Fuego?",
    "tipo_agua": "¿Es de tipo Agua?",
    "tipo_planta": "¿Es de tipo Planta?",
    "tipo_normal": "¿Es de tipo Normal?",
    "tipo_volador": "¿Es de tipo Volador?",
    "tipo_psiquico": "¿Es de tipo Psíquico?",
    "tipo_lucha": "¿Es de tipo Lucha?",
    "tipo_veneno": "¿Es de tipo Veneno?",
    "tipo_tierra": "¿Es de tipo Tierra?",
    "tipo_roca": "¿Es de tipo Roca?",
    "tipo_hielo": "¿Es de tipo Hielo?",
    "tipo_bicho": "¿Es de tipo Bicho?",
    "tipo_fantasma": "¿Es de tipo Fantasma?",
    "tipo_dragon": "¿Es de tipo Dragón?",
    "tipo_siniestro": "¿Es de tipo Siniestro?",
    "tipo_acero": "¿Es de tipo Acero?",
    "tipo_hada": "¿Es de tipo Hada?",
    
    # Características
    "legendario": "¿Es un Pokémon legendario o singular?",
    "inicial": "¿Es un Pokémon inicial (starter)?",
    "evoluciona": "¿Puede evolucionar?",
    "pre_evolucion": "¿Tiene una pre-evolución?",
    "mega_evolucion": "¿Tiene mega evolución?",
    "forma_regional": "¿Tiene forma regional?",
    
    # Stats
    "ataque_alto": "¿Tiene un ataque base alto (>= 100)?",
    "velocidad_alta": "¿Tiene una velocidad base alta (>= 100)?",
    "defensa_alta": "¿Tiene una defensa base alta (>= 100)?",
    "ps_altos": "¿Tiene PS base altos (>= 100)?",
    
    # Apariencia
    "pequeno": "¿Es pequeño (menos de 1m)?",
    "grande": "¿Es grande (más de 2m)?",
    "bipedo": "¿Camina sobre dos patas?",
    "quadrupedo": "¿Camina sobre cuatro patas?",
    "vuela": "¿Puede volar?",
    "acuatico": "¿Vive en el agua?",
    "cola": "¿Tiene cola prominente?",
    "orejas_puntiagudas": "¿Tiene orejas puntiagudas?",
    
    # Generación
    "gen1": "¿Es de la 1ra generación (Kanto)?",
    "gen2": "¿Es de la 2da generación (Johto)?",
    "gen3": "¿Es de la 3ra generación (Hoenn)?",
    "gen4": "¿Es de la 4ta generación (Sinnoh)?",
    "gen5": "¿Es de la 5ta generación (Unova)?",
    "gen6": "¿Es de la 6ta generación (Kalos)?",
    "gen7": "¿Es de la 7ma generación (Alola)?",
    "gen8": "¿Es de la 8va generación (Galar)?",
    "gen9": "¿Es de la 9na generación (Paldea)?",
    "mascota": "¿Es la mascota de alguna versión?",
    "popular": "¿Es muy popular/conocido?",
    
    # Habilidades
    "habilidad_especial": "¿Tiene una habilidad exclusiva?",
    "movimiento_firma": "¿Tiene un movimiento firma?",
}