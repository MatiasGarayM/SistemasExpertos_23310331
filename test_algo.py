import akinator

g = akinator.nueva_partida()
print('Total Pokemon:', len(g['candidatas']))
print()
print('=== Simulación respondiendo siempre NO ===')
for i in range(15):
    q = akinator.siguiente_pregunta(g)
    if not q:
        print(f'P{i+1}: No hay más preguntas (candidatas: {len(g["candidatas"])})')
        break
    rasgo, texto = q
    cat = akinator.CATEGORIA_RASGO.get(rasgo, 'otro')
    print(f'P{i+1}: {rasgo} [{cat}] - {texto}')
    akinator.responder(g, rasgo, akinator.NO)
print(f'Estado final: {g["estado"]}, Candidatas: {len(g["candidatas"])}')