import akinator

g = akinator.nueva_partida()
print('Total Pokemon:', len(g['candidatas']))

for rasgo in ['tipo_hada', 'gen5', 'gen6', 'gen7', 'tipo_acero', 'tipo_lucha', 'tipo_siniestro', 'tipo_fantasma', 'tipo_bicho', 'tipo_roca', 'tipo_hielo', 'tipo_tierra', 'tipo_veneno']:
    count = sum(1 for e in g['candidatas'] if rasgo in e.rasgos)
    print(f'{rasgo}: {count}/{len(g["candidatas"])} = {count/len(g["candidatas"])*100:.1f}%')