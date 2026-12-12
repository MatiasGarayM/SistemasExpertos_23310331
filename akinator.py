# -*- coding: utf-8 -*-
"""
akinator.py - Lógica del juego tipo Akinator (sin interfaz) - Versión Pokémon.

Modelo:
  * Cada entidad (p. ej. 'Pikachu') tiene un conjunto de rasgos verdaderos;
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
    # Tipos principales
    "tipo_electrico": "¿Es de tipo Eléctrico?",
    "tipo_fuego": "¿Es de tipo Fuego?",
    "tipo_agua": "¿Es de tipo Agua?",
    "tipo_planta": "¿Es de tipo Planta?",
    "tipo_volador": "¿Es de tipo Volador?",
    "tipo_psiquico": "¿Es de tipo Psíquico?",
    "tipo_dragon": "¿Es de tipo Dragón?",
    "tipo_normal": "¿Es de tipo Normal?",
    "tipo_lucha": "¿Es de tipo Lucha?",
    "tipo_veneno": "¿Es de tipo Veneno?",
    "tipo_tierra": "¿Es de tipo Tierra?",
    "tipo_roca": "¿Es de tipo Roca?",
    "tipo_hielo": "¿Es de tipo Hielo?",
    "tipo_bicho": "¿Es de tipo Bicho?",
    "tipo_fantasma": "¿Es de tipo Fantasma?",
    "tipo_siniestro": "¿Es de tipo Siniestro?",
    "tipo_acero": "¿Es de tipo Acero?",
    "tipo_hada": "¿Es de tipo Hada?",
    
    # Categorías especiales
    "legendario": "¿Es un Pokémon legendario o singular?",
    "inicial": "¿Es un Pokémon inicial (starter)?",
    "evoluciona": "¿Puede evolucionar?",
    "mega_evolucion": "¿Tiene mega evolución?",
    
    # Características físicas
    "vuela": "¿Puede volar?",
    
    # Generación y popularidad
    "gen1": "¿Es de la primera generación (Kanto)?",
    "gen2": "¿Es de la segunda generación (Johto)?",
    "gen3": "¿Es de la tercera generación (Hoenn)?",
    "gen4": "¿Es de la cuarta generación (Sinnoh)?",
    "gen5": "¿Es de la quinta generación (Unova)?",
    "gen6": "¿Es de la sexta generación (Kalos)?",
    "gen7": "¿Es de la séptima generación (Alola)?",
    "mascota": "¿Es la mascota de la franquicia (aparece en logo/anime)?",
    "popular": "¿Es muy popular (top 10 en encuestas oficiales)?",
}

# Categoría de cada rasgo para asegurar diversidad en las preguntas.
CATEGORIA_RASGO = {
    # Tipos
    "tipo_electrico": "tipo", "tipo_fuego": "tipo", "tipo_agua": "tipo",
    "tipo_planta": "tipo", "tipo_volador": "tipo", "tipo_psiquico": "tipo",
    "tipo_dragon": "tipo", "tipo_normal": "tipo", "tipo_lucha": "tipo",
    "tipo_veneno": "tipo", "tipo_tierra": "tipo", "tipo_roca": "tipo",
    "tipo_hielo": "tipo", "tipo_bicho": "tipo", "tipo_fantasma": "tipo",
    "tipo_siniestro": "tipo", "tipo_acero": "tipo", "tipo_hada": "tipo",
    # Categorías especiales
    "legendario": "categoria", "inicial": "categoria", "evoluciona": "categoria",
    "mega_evolucion": "categoria",
    # Físico
    "vuela": "fisico",
    # Generación
    "gen1": "generacion", "gen2": "generacion", "gen3": "generacion",
    "gen4": "generacion", "gen5": "generacion", "gen6": "generacion",
    "gen7": "generacion",
    # Popularidad
    "mascota": "popularidad", "popular": "popularidad",
}

# Formato: Entidad("Nombre", frozenset({rasgo1, rasgo2, ...}))
BASE_INICIAL = [
    # ==================== GENERACIÓN 1 ====================
    Entidad("Bulbasaur", frozenset({"tipo_planta", "tipo_veneno", "gen1", "inicial", "evoluciona"})),  # 001
    Entidad("Venusaur", frozenset({"tipo_planta", "tipo_veneno", "gen1", "inicial", "mega_evolucion"})),  # 003
    Entidad("Charmander", frozenset({"tipo_fuego", "gen1", "inicial", "evoluciona"})),  # 004
    Entidad("Charizard", frozenset({"tipo_fuego", "tipo_volador", "gen1", "inicial", "mega_evolucion", "popular"})),  # 006
    Entidad("Squirtle", frozenset({"tipo_agua", "gen1", "inicial", "evoluciona"})),  # 007
    Entidad("Blastoise", frozenset({"tipo_agua", "gen1", "inicial", "mega_evolucion"})),  # 009
    Entidad("Butterfree", frozenset({"tipo_bicho", "tipo_volador", "gen1"})),  # 012
    Entidad("Beedrill", frozenset({"tipo_bicho", "tipo_veneno", "gen1", "mega_evolucion"})),  # 015
    Entidad("Pikachu", frozenset({"tipo_electrico", "gen1", "mascota", "popular", "evoluciona", "inicial"})),  # 025
    Entidad("Raichu", frozenset({"tipo_electrico", "gen1", "popular", "mega_evolucion"})),  # 026
    Entidad("Jigglypuff", frozenset({"tipo_hada", "gen1", "evoluciona", "popular"})),  # 039
    Entidad("Arcanine", frozenset({"tipo_fuego", "gen1", "popular"})),  # 059
    Entidad("Alakazam", frozenset({"tipo_psiquico", "gen1", "mega_evolucion"})),  # 065
    Entidad("Gengar", frozenset({"tipo_fantasma", "tipo_veneno", "gen1", "mega_evolucion", "popular"})),  # 094
    Entidad("Onix", frozenset({"tipo_roca", "tipo_tierra", "gen1", "evoluciona"})),  # 095
    Entidad("Exeggutor", frozenset({"tipo_planta", "tipo_psiquico", "gen1"})),  # 103
    Entidad("Kangaskhan", frozenset({"tipo_normal", "gen1", "mega_evolucion"})),  # 115
    Entidad("Starmie", frozenset({"tipo_agua", "tipo_psiquico", "gen1", "mega_evolucion"})),  # 121
    Entidad("Mr. Mime", frozenset({"tipo_psiquico", "tipo_hada", "gen1"})),  # 122
    Entidad("Scyther", frozenset({"tipo_bicho", "tipo_volador", "gen1", "evoluciona"})),  # 123
    Entidad("Pinsir", frozenset({"tipo_bicho", "gen1", "mega_evolucion"})),  # 127
    Entidad("Gyarados", frozenset({"tipo_agua", "tipo_volador", "gen1", "mega_evolucion", "popular"})),  # 130
    Entidad("Lapras", frozenset({"tipo_agua", "tipo_hielo", "gen1", "popular"})),  # 131
    Entidad("Eevee", frozenset({"tipo_normal", "gen1", "popular", "evoluciona", "inicial"})),  # 133
    Entidad("Vaporeon", frozenset({"tipo_agua", "gen1", "popular"})),  # 134
    Entidad("Jolteon", frozenset({"tipo_electrico", "gen1", "popular"})),  # 135
    Entidad("Flareon", frozenset({"tipo_fuego", "gen1", "popular"})),  # 136
    Entidad("Snorlax", frozenset({"tipo_normal", "gen1", "popular"})),  # 143
    Entidad("Articuno", frozenset({"tipo_hielo", "tipo_volador", "gen1", "legendario"})),  # 144
    Entidad("Zapdos", frozenset({"tipo_electrico", "tipo_volador", "gen1", "legendario"})),  # 145
    Entidad("Moltres", frozenset({"tipo_fuego", "tipo_volador", "gen1", "legendario"})),  # 146
    Entidad("Dragonite", frozenset({"tipo_dragon", "tipo_volador", "gen1", "popular", "mega_evolucion"})),  # 149
    Entidad("Mewtwo", frozenset({"tipo_psiquico", "gen1", "legendario", "popular", "mega_evolucion"})),  # 150
    Entidad("Mew", frozenset({"tipo_psiquico", "gen1", "legendario", "popular"})),  # 151

    # ==================== GENERACIÓN 2 ====================
    Entidad("Chikorita", frozenset({"tipo_planta", "gen2", "inicial", "evoluciona"})),  # 152
    Entidad("Meganium", frozenset({"tipo_planta", "gen2", "inicial", "mega_evolucion"})),  # 154
    Entidad("Cyndaquil", frozenset({"tipo_fuego", "gen2", "inicial", "evoluciona"})),  # 155
    Entidad("Typhlosion", frozenset({"tipo_fuego", "gen2", "inicial"})),  # 157
    Entidad("Totodile", frozenset({"tipo_agua", "gen2", "inicial", "evoluciona"})),  # 158
    Entidad("Feraligatr", frozenset({"tipo_agua", "gen2", "inicial"})),  # 160
    Entidad("Ariados", frozenset({"tipo_bicho", "tipo_veneno", "gen2"})),  # 168
    Entidad("Pichu", frozenset({"tipo_electrico", "gen2", "evoluciona"})),  # 172
    Entidad("Togepi", frozenset({"tipo_hada", "gen2", "evoluciona"})),  # 175
    Entidad("Togetic", frozenset({"tipo_hada", "tipo_volador", "gen2", "evoluciona"})),  # 176
    Entidad("Ampharos", frozenset({"tipo_electrico", "gen2", "mega_evolucion"})),  # 181
    Entidad("Marill", frozenset({"tipo_agua", "tipo_hada", "gen2", "evoluciona"})),  # 183
    Entidad("Azumarill", frozenset({"tipo_agua", "tipo_hada", "gen2"})),  # 184
    Entidad("Espeon", frozenset({"tipo_psiquico", "gen2", "popular"})),  # 196
    Entidad("Umbreon", frozenset({"tipo_siniestro", "gen2", "popular"})),  # 197
    Entidad("Steelix", frozenset({"tipo_acero", "tipo_tierra", "gen2", "mega_evolucion"})),  # 208
    Entidad("Scizor", frozenset({"tipo_bicho", "tipo_acero", "gen2", "mega_evolucion"})),  # 212
    Entidad("Heracross", frozenset({"tipo_bicho", "tipo_lucha", "gen2", "mega_evolucion"})),  # 214
    Entidad("Skarmory", frozenset({"tipo_acero", "tipo_volador", "gen2", "mega_evolucion"})),  # 227
    Entidad("Lugia", frozenset({"tipo_psiquico", "tipo_volador", "gen2", "legendario"})),  # 249
    Entidad("Ho-Oh", frozenset({"tipo_fuego", "tipo_volador", "gen2", "legendario"})),  # 250

    # ==================== GENERACIÓN 3 ====================
    Entidad("Treecko", frozenset({"tipo_planta", "gen3", "inicial", "evoluciona"})),  # 252
    Entidad("Sceptile", frozenset({"tipo_planta", "gen3", "inicial"})),  # 254
    Entidad("Torchic", frozenset({"tipo_fuego", "gen3", "inicial", "evoluciona"})),  # 255
    Entidad("Blaziken", frozenset({"tipo_fuego", "tipo_lucha", "gen3", "inicial", "mega_evolucion"})),  # 257
    Entidad("Mudkip", frozenset({"tipo_agua", "gen3", "inicial", "evoluciona"})),  # 258
    Entidad("Swampert", frozenset({"tipo_agua", "tipo_tierra", "gen3", "inicial", "mega_evolucion"})),  # 260
    Entidad("Swellow", frozenset({"tipo_normal", "tipo_volador", "gen3"})),  # 277
    Entidad("Pelipper", frozenset({"tipo_agua", "tipo_volador", "gen3"})),  # 279
    Entidad("Ralts", frozenset({"tipo_psiquico", "tipo_hada", "gen3", "evoluciona"})),  # 280
    Entidad("Kirlia", frozenset({"tipo_psiquico", "tipo_hada", "gen3", "evoluciona"})),  # 281
    Entidad("Gardevoir", frozenset({"tipo_psiquico", "tipo_hada", "gen3", "mega_evolucion"})),  # 282
    Entidad("Breloom", frozenset({"tipo_planta", "tipo_lucha", "gen3"})),  # 286
    Entidad("Sableye", frozenset({"tipo_siniestro", "tipo_fantasma", "gen3", "mega_evolucion"})),  # 302
    Entidad("Mawile", frozenset({"tipo_acero", "tipo_hada", "gen3", "mega_evolucion"})),  # 303
    Entidad("Aggron", frozenset({"tipo_acero", "tipo_roca", "gen3", "mega_evolucion"})),  # 306
    Entidad("Manectric", frozenset({"tipo_electrico", "gen3", "mega_evolucion"})),  # 310
    Entidad("Sharpedo", frozenset({"tipo_agua", "tipo_siniestro", "gen3", "mega_evolucion"})),  # 319
    Entidad("Camerupt", frozenset({"tipo_fuego", "tipo_tierra", "gen3", "mega_evolucion"})),  # 323
    Entidad("Flygon", frozenset({"tipo_tierra", "tipo_dragon", "gen3"})),  # 330
    Entidad("Milotic", frozenset({"tipo_agua", "gen3"})),  # 350
    Entidad("Absol", frozenset({"tipo_siniestro", "gen3", "mega_evolucion"})),  # 359
    Entidad("Salamence", frozenset({"tipo_dragon", "tipo_volador", "gen3", "mega_evolucion"})),  # 373
    Entidad("Metagross", frozenset({"tipo_acero", "tipo_psiquico", "gen3", "mega_evolucion"})),  # 376
    Entidad("Regirock", frozenset({"tipo_roca", "gen3", "legendario"})),  # 377
    Entidad("Regice", frozenset({"tipo_hielo", "gen3", "legendario"})),  # 378
    Entidad("Registeel", frozenset({"tipo_acero", "gen3", "legendario"})),  # 379
    Entidad("Latias", frozenset({"tipo_dragon", "tipo_psiquico", "gen3", "legendario", "mega_evolucion"})),  # 380
    Entidad("Latios", frozenset({"tipo_dragon", "tipo_psiquico", "gen3", "legendario", "mega_evolucion"})),  # 381
    Entidad("Kyogre", frozenset({"tipo_agua", "gen3", "legendario", "mega_evolucion"})),  # 382
    Entidad("Groudon", frozenset({"tipo_tierra", "gen3", "legendario", "mega_evolucion"})),  # 383
    Entidad("Rayquaza", frozenset({"tipo_dragon", "tipo_volador", "gen3", "legendario", "mega_evolucion"})),  # 384
    Entidad("Jirachi", frozenset({"tipo_acero", "tipo_psiquico", "gen3", "legendario"})),  # 385
    Entidad("Deoxys", frozenset({"tipo_psiquico", "gen3", "legendario"})),  # 386

    # ==================== GENERACIÓN 4 ====================
    Entidad("Turtwig", frozenset({"tipo_planta", "gen4", "inicial", "evoluciona"})),  # 387
    Entidad("Torterra", frozenset({"tipo_planta", "tipo_tierra", "gen4", "inicial"})),  # 389
    Entidad("Chimchar", frozenset({"tipo_fuego", "gen4", "inicial", "evoluciona"})),  # 390
    Entidad("Infernape", frozenset({"tipo_fuego", "tipo_lucha", "gen4", "inicial"})),  # 392
    Entidad("Piplup", frozenset({"tipo_agua", "gen4", "inicial", "evoluciona"})),  # 393
    Entidad("Empoleon", frozenset({"tipo_agua", "tipo_acero", "gen4", "inicial"})),  # 395
    Entidad("Staraptor", frozenset({"tipo_normal", "tipo_volador", "gen4"})),  # 398
    Entidad("Bidoof", frozenset({"tipo_normal", "gen4", "evoluciona"})),  # 399
    Entidad("Luxray", frozenset({"tipo_electrico", "gen4"})),  # 405
    Entidad("Gible", frozenset({"tipo_dragon", "tipo_tierra", "gen4", "evoluciona"})),  # 443
    Entidad("Garchomp", frozenset({"tipo_dragon", "tipo_tierra", "gen4", "mega_evolucion"})),  # 445
    Entidad("Riolu", frozenset({"tipo_lucha", "gen4", "evoluciona"})),  # 447
    Entidad("Lucario", frozenset({"tipo_lucha", "tipo_acero", "gen4", "mega_evolucion", "popular"})),  # 448
    Entidad("Togekiss", frozenset({"tipo_hada", "tipo_volador", "gen4"})),  # 468
    Entidad("Yanmega", frozenset({"tipo_bicho", "tipo_volador", "gen4"})),  # 469
    Entidad("Leafeon", frozenset({"tipo_planta", "gen4", "popular"})),  # 470
    Entidad("Glaceon", frozenset({"tipo_hielo", "gen4", "popular"})),  # 471
    Entidad("Gliscor", frozenset({"tipo_tierra", "tipo_volador", "gen4"})),  # 472
    Entidad("Porygon-Z", frozenset({"tipo_normal", "gen4"})),  # 474
    Entidad("Dialga", frozenset({"tipo_acero", "tipo_dragon", "gen4", "legendario"})),  # 483
    Entidad("Palkia", frozenset({"tipo_agua", "tipo_dragon", "gen4", "legendario"})),  # 484
    Entidad("Heatran", frozenset({"tipo_fuego", "tipo_acero", "gen4", "legendario", "mega_evolucion"})),  # 485
    Entidad("Giratina", frozenset({"tipo_fantasma", "tipo_dragon", "gen4", "legendario"})),  # 487
    Entidad("Cresselia", frozenset({"tipo_psiquico", "gen4", "legendario"})),  # 488
    Entidad("Darkrai", frozenset({"tipo_siniestro", "gen4", "legendario", "mega_evolucion"})),  # 491

    # ==================== GENERACIÓN 5 ====================
    Entidad("Snivy", frozenset({"tipo_planta", "gen5", "inicial", "evoluciona"})),  # 495
    Entidad("Serperior", frozenset({"tipo_planta", "gen5", "inicial"})),  # 497
    Entidad("Tepig", frozenset({"tipo_fuego", "gen5", "inicial", "evoluciona"})),  # 498
    Entidad("Emboar", frozenset({"tipo_fuego", "tipo_lucha", "gen5", "inicial", "mega_evolucion"})),  # 500
    Entidad("Oshawott", frozenset({"tipo_agua", "gen5", "inicial", "evoluciona"})),  # 501
    Entidad("Samurott", frozenset({"tipo_agua", "gen5", "inicial"})),  # 503
    Entidad("Musharna", frozenset({"tipo_psiquico", "gen5"})),  # 518
    Entidad("Excadrill", frozenset({"tipo_tierra", "tipo_acero", "gen5", "mega_evolucion"})),  # 530
    Entidad("Krookodile", frozenset({"tipo_tierra", "tipo_siniestro", "gen5"})),  # 553
    Entidad("Zoroark", frozenset({"tipo_siniestro", "gen5"})),  # 571
    Entidad("Reuniclus", frozenset({"tipo_psiquico", "gen5"})),  # 579
    Entidad("Escavalier", frozenset({"tipo_bicho", "tipo_acero", "gen5"})),  # 589
    Entidad("Galvantula", frozenset({"tipo_bicho", "tipo_electrico", "gen5"})),  # 597
    Entidad("Ferrothorn", frozenset({"tipo_planta", "tipo_acero", "gen5"})),  # 598
    Entidad("Klinklang", frozenset({"tipo_acero", "gen5"})),  # 601
    Entidad("Eelektross", frozenset({"tipo_electrico", "gen5", "mega_evolucion"})),  # 604
    Entidad("Chandelure", frozenset({"tipo_fantasma", "tipo_fuego", "gen5", "mega_evolucion"})),  # 609
    Entidad("Haxorus", frozenset({"tipo_dragon", "gen5"})),  # 612
    Entidad("Beartic", frozenset({"tipo_hielo", "gen5"})),  # 615
    Entidad("Accelgor", frozenset({"tipo_bicho", "gen5"})),  # 617
    Entidad("Braviary", frozenset({"tipo_normal", "tipo_volador", "gen5"})),  # 628
    Entidad("Durant", frozenset({"tipo_bicho", "tipo_acero", "gen5"})),  # 631
    Entidad("Hydreigon", frozenset({"tipo_dragon", "tipo_siniestro", "gen5"})),  # 635
    Entidad("Volcarona", frozenset({"tipo_bicho", "tipo_fuego", "gen5"})),  # 637
    Entidad("Cobalion", frozenset({"tipo_acero", "tipo_lucha", "gen5", "legendario"})),  # 638

    # ==================== GENERACIÓN 6 ====================
    Entidad("Chespin", frozenset({"tipo_planta", "gen6", "inicial", "evoluciona"})),  # 650
    Entidad("Chesnaught", frozenset({"tipo_planta", "tipo_lucha", "gen6", "inicial", "mega_evolucion"})),  # 652
    Entidad("Fennekin", frozenset({"tipo_fuego", "gen6", "inicial", "evoluciona"})),  # 653
    Entidad("Delphox", frozenset({"tipo_fuego", "tipo_psiquico", "gen6", "inicial", "mega_evolucion"})),  # 655
    Entidad("Froakie", frozenset({"tipo_agua", "gen6", "inicial", "evoluciona"})),  # 656
    Entidad("Greninja", frozenset({"tipo_agua", "tipo_siniestro", "gen6", "inicial", "popular", "mega_evolucion"})),  # 658
    Entidad("Talonflame", frozenset({"tipo_fuego", "tipo_volador", "gen6"})),  # 663
    Entidad("Vivillon", frozenset({"tipo_bicho", "tipo_volador", "gen6"})),  # 666
    Entidad("Flabébé", frozenset({"tipo_hada", "gen6", "evoluciona"})),  # 669
    Entidad("Floette", frozenset({"tipo_hada", "gen6", "evoluciona", "mega_evolucion"})),  # 670
    Entidad("Florges", frozenset({"tipo_hada", "gen6"})),  # 671
    Entidad("Pangoro", frozenset({"tipo_lucha", "tipo_siniestro", "gen6"})),  # 675
    Entidad("Aegislash", frozenset({"tipo_acero", "tipo_fantasma", "gen6"})),  # 681
    Entidad("Malamar", frozenset({"tipo_psiquico", "tipo_siniestro", "gen6", "mega_evolucion"})),  # 687
    Entidad("Sylveon", frozenset({"tipo_hada", "gen6", "popular"})),  # 700
    Entidad("Hawlucha", frozenset({"tipo_lucha", "tipo_volador", "gen6", "mega_evolucion"})),  # 701
    Entidad("Dedenne", frozenset({"tipo_electrico", "tipo_hada", "gen6"})),  # 702
    Entidad("Carbink", frozenset({"tipo_roca", "tipo_hada", "gen6"})),  # 703
    Entidad("Goodra", frozenset({"tipo_dragon", "gen6"})),  # 706
    Entidad("Klefki", frozenset({"tipo_acero", "tipo_hada", "gen6"})),  # 707
    Entidad("Trevenant", frozenset({"tipo_fantasma", "tipo_planta", "gen6"})),  # 709
    Entidad("Noivern", frozenset({"tipo_volador", "tipo_dragon", "gen6"})),  # 714
    Entidad("Xerneas", frozenset({"tipo_hada", "gen6", "legendario"})),  # 716
    Entidad("Yveltal", frozenset({"tipo_volador", "tipo_siniestro", "gen6", "legendario"})),  # 717
    Entidad("Diancie", frozenset({"tipo_roca", "tipo_hada", "gen6", "legendario", "mega_evolucion"})),  # 719

    # ==================== GENERACIÓN 7 ====================
    Entidad("Rowlet", frozenset({"tipo_planta", "tipo_volador", "gen7", "inicial", "evoluciona"})),  # 722
    Entidad("Decidueye", frozenset({"tipo_planta", "tipo_fantasma", "gen7", "inicial"})),  # 724
    Entidad("Litten", frozenset({"tipo_fuego", "gen7", "inicial", "evoluciona"})),  # 725
    Entidad("Incineroar", frozenset({"tipo_fuego", "tipo_siniestro", "gen7", "inicial", "popular"})),  # 727
    Entidad("Popplio", frozenset({"tipo_agua", "gen7", "inicial", "evoluciona"})),  # 728
    Entidad("Primarina", frozenset({"tipo_agua", "tipo_hada", "gen7", "inicial"})),  # 730
    Entidad("Vikavolt", frozenset({"tipo_bicho", "tipo_electrico", "gen7"})),  # 738
    Entidad("Ribombee", frozenset({"tipo_bicho", "tipo_hada", "gen7"})),  # 743
    Entidad("Lycanroc", frozenset({"tipo_roca", "gen7"})),  # 745
    Entidad("Araquanid", frozenset({"tipo_bicho", "tipo_agua", "gen7"})),  # 752
    Entidad("Lurantis", frozenset({"tipo_planta", "gen7"})),  # 754
    Entidad("Shiinotic", frozenset({"tipo_planta", "tipo_hada", "gen7"})),  # 756
    Entidad("Bewear", frozenset({"tipo_normal", "tipo_lucha", "gen7"})),  # 760
    Entidad("Palossand", frozenset({"tipo_fantasma", "tipo_tierra", "gen7"})),  # 770
    Entidad("Turtonator", frozenset({"tipo_fuego", "tipo_dragon", "gen7"})),  # 776
    Entidad("Togedemaru", frozenset({"tipo_electrico", "tipo_acero", "gen7"})),  # 777
    Entidad("Mimikyu", frozenset({"tipo_fantasma", "tipo_hada", "gen7", "popular"})),  # 778
    Entidad("Kommo-o", frozenset({"tipo_dragon", "tipo_lucha", "gen7"})),  # 784
    Entidad("Tapu Koko", frozenset({"tipo_electrico", "tipo_hada", "gen7", "legendario"})),  # 785
    Entidad("Tapu Lele", frozenset({"tipo_psiquico", "tipo_hada", "gen7", "legendario"})),  # 786
    Entidad("Solgaleo", frozenset({"tipo_psiquico", "tipo_acero", "gen7", "legendario"})),  # 791
    Entidad("Lunala", frozenset({"tipo_psiquico", "tipo_fantasma", "gen7", "legendario"})),  # 792
    Entidad("Celesteela", frozenset({"tipo_acero", "tipo_volador", "gen7", "legendario"})),  # 797
    Entidad("Kartana", frozenset({"tipo_planta", "tipo_acero", "gen7", "legendario"})),  # 798
    Entidad("Magearna", frozenset({"tipo_acero", "tipo_hada", "gen7", "legendario"})),  # 801
]

# Respuestas válidas.
SI, NO, NO_SE = "si", "no", "no_se"


def rasgos_totales(candidatas):
    """Conjunto de todas las claves de rasgo presentes en las candidatas."""
    tot = set()
    for e in candidatas:
        tot |= set(e.rasgos)
    return tot


def filtrar(candidatas, rasgo, respuesta):
    """Candidatas compatibles con una respuesta a `rasgo`.
    'si' deja las que TIENEN el rasgo; 'no' las que NO lo tienen;
    'no_se' no elimina a nadie."""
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
    None si no queda ninguna pregunta que discrimine a las candidatas.
    
    Mejora: asegura diversidad categórica. Primero selecciona el mejor rasgo
    de cada categoría, luego elige entre ellos el de mayor ganancia global.
    Esto evita que solo se pregunten tipos y se ignoren generación/popularidad.
    """
    n = len(candidatas)
    if n <= 1:
        return None
    ya = set(ya_preguntadas)
    
    # Calcula ganancia para todos los rasgos disponibles
    ganancias = {}
    for rasgo in sorted(rasgos_totales(candidatas) - ya):
        k = sum(1 for e in candidatas if rasgo in e.rasgos)
        if k == 0 or k == n:
            continue
        ganancias[rasgo] = _ganancia(n, k)
    
    if not ganancias:
        return None
    
    # Agrupa por categoría y selecciona el mejor de cada una
    mejor_por_categoria = {}
    for rasgo, gan in ganancias.items():
        cat = CATEGORIA_RASGO.get(rasgo, "otro")
        if cat not in mejor_por_categoria or gan > mejor_por_categoria[cat][1]:
            mejor_por_categoria[cat] = (rasgo, gan)
    
    # Elige el mejor global entre los representantes de cada categoría
    mejor = max(mejor_por_categoria.values(), key=lambda x: x[1])[0]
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