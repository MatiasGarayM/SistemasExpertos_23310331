import re

with open('voz.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the constant and function
content = content.replace('_TALVEZ_FRAS = ("tal vez", "puede ser", "quizas", "a veces", "probablemente",\n                "no se", "no estoy seguro", "talvez")',
                          '_NOSE_FRAS = ("no se", "no lo se", "no lo sé", "puede ser", "quizas", "quizás",\n              "a veces", "probablemente", "no estoy seguro", "tal vez", "talvez")')

content = content.replace('return TAL_VEZ', 'return NO_SE')
content = content.replace('TAL_VEZ', 'NO_SE')
content = content.replace('SI / NO / TAL_VEZ', 'SI / NO / NO_SE')
content = content.replace('frases inequívocas de "tal vez" (incluye "no se")', 'frases inequívocas de "no se" (incluye "tal vez")')

with open('voz.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')