import akinator

g = akinator.nueva_partida()
print('Total Pokemon:', len(g['candidatas']))

# Check trait coverage
for rasgo in ['tipo_hada', 'gen5', 'gen6', 'gen7', 'tipo_acero', 'tipo_lucha', 'tipo_siniestro', 'tipo_fantasma', 'tipo_bicho', 'tipo_roca', 'tipo_hielo', 'tipo_tierra', 'tipo_veneno']:
    count = sum(1 for e in g['candidatas'] if rasgo in e.rasgos)
    print(f'{rasgo}: {count}/{len(g["candidatas"])} = {count/len(g["candidatas"])*100:.1f}%')

# Check information gain for first question
print("\n--- Information Gain Analysis ---")
from akinator import elegir_pregunta, rasgos_totales
candidatas = g['candidatas']
ya = set()
n = len(candidatas)
for rasgo in sorted(rasgos_totales(candidatas) - ya):
    k = sum(1 for e in candidatas if rasgo in e.rasgos)
    if k == 0 or k == n:
        continue
    # Calculate gain
    import math
    def _log2(x):
        return math.log2(x) if x > 0 else 0.0
    restante = (k / n) * _log2(k) + ((n - k) / n) * _log2(n - k)
    gan = _log2(n) - restante
    print(f'{rasgo}: k={k}, n={n}, gain={gan:.4f}')

print("\nBest first question:", elegir_pregunta(candidatas, []))