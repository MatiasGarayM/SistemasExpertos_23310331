import akinator
import math

g = akinator.nueva_partida()
candidatas = g['candidatas']
n = len(candidatas)

def _log2(x):
    return math.log2(x) if x > 0 else 0.0

from akinator import rasgos_totales

print(f'Total Pokemon: {n}')
print('--- Information Gain Analysis ---')

ya = set()
for rasgo in sorted(rasgos_totales(candidatas) - ya):
    k = sum(1 for e in candidatas if rasgo in e.rasgos)
    if k == 0 or k == n:
        continue
    restante = (k / n) * _log2(k) + ((n - k) / n) * _log2(n - k)
    gan = _log2(n) - restante
    pct = k/n*100
    print(f'{rasgo}: k={k} ({pct:.1f}%), gain={gan:.4f}')

print("\nBest first question:", akinator.elegir_pregunta(candidatas, []))