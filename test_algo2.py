import akinator

g = akinator.nueva_partida()
print('Total Pokemon:', len(g['candidatas']))
print()
print('=== Simulación: buscando a Pikachu (eléctrico, gen1, popular, mascota, pequeño, bipedo) ===')
# Respuestas para Pikachu
answers = {
    'mega_evolucion': akinator.NO,
    'evoluciona': akinator.SI,      # Pikachu evoluciona
    'legendario': akinator.NO,
    'gen5': akinator.NO,
    'gen7': akinator.NO,
    'gen6': akinator.NO,
    'gen4': akinator.NO,
    'gen1': akinator.SI,            # Pikachu es gen1
    'gen2': akinator.NO,
    'tipo_agua': akinator.NO,
    'tipo_planta': akinator.NO,
    'tipo_dragon': akinator.NO,
    'tipo_electrico': akinator.SI,  # Pikachu es eléctrico
    'popular': akinator.SI,         # Pikachu es popular
    'mascota': akinator.SI,         # Pikachu es mascota
    'inicial': akinator.SI,         # Pikachu es inicial (en amarillo)
    'vuela': akinator.NO,
}

for i in range(20):
    q = akinator.siguiente_pregunta(g)
    if not q:
        print(f'P{i+1}: No hay más preguntas (candidatas: {len(g["candidatas"])})')
        break
    rasgo, texto = q
    cat = akinator.CATEGORIA_RASGO.get(rasgo, 'otro')
    resp = answers.get(rasgo, akinator.NO)
    print(f'P{i+1}: {rasgo} [{cat}] - {texto} -> {resp}')
    akinator.responder(g, rasgo, resp)

print(f'\nEstado final: {g["estado"]}')
if g["conjetura"]:
    print(f'Conjetura: {g["conjetura"].nombre}')
print(f'Candidatas restantes: {len(g["candidatas"])}')
if g["candidatas"]:
    print(f'Candidatas: {[e.nombre for e in g["candidatas"]]}')