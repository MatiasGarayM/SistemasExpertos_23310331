# -*- coding: utf-8 -*-
"""
motor.py - Núcleo lógico del inferenciador proposicional (sin interfaz).

Incluye:
  * Representación de fórmulas y utilidades (formatear, es_literal, complemento).
  * Traductor de español a lógica proposicional (Traductor).
  * Tableros semánticos (clasificar, Nodo, expandir, modelos).
  * Encadenamiento hacia adelante y hacia atrás (con trazas ASCII/DOT).
  * Utilidades de entrada de texto (parsear_entrada, separar_meta, analizar...).

Este módulo NO importa streamlit: es lógica pura y reutilizable por los tests,
el futuro juego tipo Akinator y la interfaz de voz.
"""

import re
import unicodedata
from collections import namedtuple

# ------------------ REPRESENTACIÓN DE FÓRMULAS ------------------------------
# Las fórmulas son tuplas inmutables:
#   ('atom', 'p')           átomo
#   ('not', f)              ¬f
#   ('and', a, b)           a ∧ b
#   ('or', a, b)            a ∨ b
#   ('imp', a, b)           a → b
#   ('iff', a, b)           a ↔ b

SIMBOLOS = {'and': '∧', 'or': '∨', 'imp': '→', 'iff': '↔'}


def formatear(f, raiz=True):
    """Convierte una fórmula a texto con la jerarquía de paréntesis correcta."""
    tipo = f[0]
    if tipo == 'atom':
        return f[1]
    if tipo == 'not':
        return '¬' + formatear(f[1], False)
    texto = f"{formatear(f[1], False)} {SIMBOLOS[tipo]} {formatear(f[2], False)}"
    return texto if raiz else f"({texto})"


def es_literal(f):
    """Un literal es un átomo o la negación de un átomo."""
    return f[0] == 'atom' or (f[0] == 'not' and f[1][0] == 'atom')


def complemento(f):
    """Devuelve el literal complementario (p <-> ¬p)."""
    return f[1] if f[0] == 'not' else ('not', f)


# ------------- PARSER DE LENGUAJE NATURAL (ESPAÑOL) -> WFF -------------------
def sin_acentos(texto):
    """Elimina tildes para comparar palabras clave y claves de átomos."""
    nfd = unicodedata.normalize('NFD', texto)
    return ''.join(c for c in nfd if unicodedata.category(c) != 'Mn')

class Traductor:
    """
    Traduce frases en español a fórmulas.
    Precedencia (de menor a mayor ligadura):
        si y solo si  <  si...entonces  <  o  <  y  <  no
    """
    LETRAS = list("pqrstuvwxyzabcdefghijklmno")

    def __init__(self):
        self.clave_a_letra = {}   # clave normalizada -> letra
        self.letra_a_texto = {}   # letra -> significado en español (orden de aparición)

    # --- tokenización -------------------------------------------------------
    @staticmethod
    def tokenizar(texto):
        """Devuelve lista de pares (palabra_original, palabra_normalizada)."""
        texto = texto.strip().lower()
        palabras = re.findall(r"\w+|,", texto)
        return [(w, sin_acentos(w)) for w in palabras]

    @staticmethod
    def _recortar(toks):
        """Quita comas sobrantes al inicio y al final."""
        while toks and toks[0][1] == ',':
            toks = toks[1:]
        while toks and toks[-1][1] == ',':
            toks = toks[:-1]
        return toks

    @staticmethod
    def _buscar(norms, secuencia, desde=0):
        """Busca una secuencia de palabras; devuelve el índice o None."""
        n = len(secuencia)
        for i in range(desde, len(norms) - n + 1):
            if norms[i:i + n] == secuencia:
                return i
        return None

    @staticmethod
    def _dividir(toks, palabra):
        """Divide la lista de tokens por una palabra conectiva (sin partes vacías)."""
        partes, actual = [], []
        for t in toks:
            if t[1] == palabra:
                partes.append(actual)
                actual = []
            else:
                actual.append(t)
        partes.append(actual)
        return partes

    # --- átomos ----------------------------------------
    def _atomo(self, toks):
        """Registra (o recupera) el átomo asociado a una frase simple."""
        clave = ' '.join(n for _, n in toks)
        if clave not in self.clave_a_letra:
            idx = len(self.clave_a_letra)
            letra = self.LETRAS[idx] if idx < len(self.LETRAS) else f"p{idx}"
            self.clave_a_letra[clave] = letra
            self.letra_a_texto[letra] = ' '.join(w for w, _ in toks)
        return ('atom', self.clave_a_letra[clave])

    # --- parser recursivo ---------------------
    def _parse(self, toks):
        toks = self._recortar(toks)
        if not toks:
            raise ValueError("Frase vacía o mal formada.")
        norms = [n for _, n in toks]

        # 1) "A si y solo si B"  ->  A ↔ B
        i = self._buscar(norms, ["si", "y", "solo", "si"], 1)
        if i is not None:
            return ('iff', self._parse(toks[:i]), self._parse(toks[i + 4:]))

        # 2) "Si A (,) entonces B"  ->  A → B
        if norms[0] == "si":
            if "entonces" in norms:
                j = norms.index("entonces")
            elif "," in norms:
                j = norms.index(",")
            else:
                raise ValueError("Condicional sin 'entonces': " + ' '.join(w for w, _ in toks))
            return ('imp', self._parse(toks[1:j]), self._parse(toks[j + 1:]))

        # 3) "A solo si B" -> A → B ;  "B si A" -> A → B
        i = self._buscar(norms, ["solo", "si"], 1)
        if i is not None:
            return ('imp', self._parse(toks[:i]), self._parse(toks[i + 2:]))
        if "si" in norms[1:]:
            i = norms.index("si", 1)
            return ('imp', self._parse(toks[i + 1:]), self._parse(toks[:i]))

        # Las comas restantes ya no son estructurales
        toks = [t for t in toks if t[1] != ',']
        norms = [n for _, n in toks]

        # 4) Disyunción "o"
        partes = [p for p in self._dividir(toks, "o") if p]
        if len(partes) > 1:
            f = self._parse(partes[0])
            for p in partes[1:]:
                f = ('or', f, self._parse(p))
            return f

        # 5) Conjunción "y"
        partes = [p for p in self._dividir(toks, "y") if p]
        if len(partes) > 1:
            f = self._parse(partes[0])
            for p in partes[1:]:
                f = ('and', f, self._parse(p))
            return f

        # 6) Negación "no ..." / "no es cierto que ..."
        if norms[0] == "no":
            resto = toks[4:] if norms[1:4] == ["es", "cierto", "que"] else toks[1:]
            return ('not', self._parse(resto))

        # 7) Átomo
        return self._atomo(toks)

    def traducir(self, texto):
        """Punto de entrada: texto en español -> fórmula."""
        return self._parse(self.tokenizar(texto))

# ------------------ TABLEROS SEMÁNTICOS -------------------------------------
def clasificar(f):
    """
    Devuelve (tipo, componentes) para una fórmula no literal.
      alfa -> lista de fórmulas que se agregan a la MISMA rama.
      beta -> lista de listas; cada una forma una rama NUEVA.
    """
    neg = lambda x: ('not', x)
    t = f[0]
    if t == 'and':
        return 'alfa', [f[1], f[2]]
    if t == 'or':
        return 'beta', [[f[1]], [f[2]]]
    if t == 'imp':
        return 'beta', [[neg(f[1])], [f[2]]]
    if t == 'iff':
        return 'beta', [[f[1], f[2]], [neg(f[1]), neg(f[2])]]
    # t == 'not'
    g = f[1]
    if g[0] == 'not':
        return 'alfa', [g[1]]                                   # ¬¬a
    if g[0] == 'or':
        return 'alfa', [neg(g[1]), neg(g[2])]                   # ¬(a ∨ b)
    if g[0] == 'imp':
        return 'alfa', [g[1], neg(g[2])]                        # ¬(a → b)
    if g[0] == 'and':
        return 'beta', [[neg(g[1])], [neg(g[2])]]               # ¬(a ∧ b)
    if g[0] == 'iff':
        return 'beta', [[g[1], neg(g[2])], [neg(g[1]), g[2]]]   # ¬(a ↔ b)
    raise ValueError("Fórmula no reconocida")


class Nodo:
    """Nodo (segmento lineal) del tablero."""
    def __init__(self, lineas):
        self.lineas = list(lineas)   # texto a mostrar
        self.hijos = []
        self.cerrada = False
        self.razon = ""
        self.abierta = False
        self.modelo = {}
        self.literales = set()


def seleccionar(pendientes):
    """Prioridad: literales, luego reglas alfa, luego reglas beta."""
    for i, f in enumerate(pendientes):
        if es_literal(f):
            return i
    for i, f in enumerate(pendientes):
        if clasificar(f)[0] == 'alfa':
            return i
    return 0


def expandir(nodo, pendientes, literales):
    """Expande recursivamente la rama representada por 'nodo'."""
    pendientes = list(pendientes)
    while True:
        if not pendientes:                       # solo quedan literales
            nodo.abierta = True
            nodo.literales = set(literales)
            return
        f = pendientes.pop(seleccionar(pendientes))

        if es_literal(f):
            comp = complemento(f)
            if comp in literales:                # contradicción explícita
                nodo.cerrada = True
                nodo.razon = f"{formatear(f)} y {formatear(comp)}"
                return
            literales.add(f)
            continue

        tipo, comps = clasificar(f)
        if tipo == 'alfa':
            nodo.lineas.append(f"α  {formatear(f)}  ⇒  " + ", ".join(formatear(c) for c in comps))
            pendientes = comps + pendientes
        else:
            nodo.lineas.append(f"β  {formatear(f)}  ⇒  bifurcación")
            for rama in comps:
                hijo = Nodo([", ".join(formatear(c) for c in rama)])
                nodo.hijos.append(hijo)
                expandir(hijo, rama + pendientes, set(literales))
            return


def hojas(nodo):
    """Recorre el árbol y devuelve las hojas en orden (izquierda a derecha)."""
    if not nodo.hijos:
        return [nodo]
    res = []
    for h in nodo.hijos:
        res.extend(hojas(h))
    return res


def modelo_de(nodo, letras):
    """Obtiene la asignación de verdad de una rama abierta."""
    asign = {}
    for l in letras:
        if ('atom', l) in nodo.literales:
            asign[l] = 'V'
        elif ('not', ('atom', l)) in nodo.literales:
            asign[l] = 'F'
        else:
            asign[l] = 'V ó F (indiferente)'
    return asign

# --------------------- VISUALIZACIÓN DEL TABLERO ----------------------------
def estado_hoja(nodo, letras):
    if nodo.cerrada:
        return f"[✕] CERRADA  (contradicción: {nodo.razon})"
    m = modelo_de(nodo, letras)
    return "[○] ABIERTA  →  " + ", ".join(f"{k} = {v}" for k, v in m.items())


def _ramas(prefijo, ultimo):
    """Conectores ASCII (├──/└──) para una rama hija."""
    return (prefijo + ("└── " if ultimo else "├── "),
            prefijo + ("    " if ultimo else "│   "))


def dibujar_ascii(nodo, cabeza, cuerpo, letras, salida):
    """Genera el árbol en texto con conectores ├── y └── (acumula en 'salida')."""
    for i, linea in enumerate(nodo.lineas):
        salida.append((cabeza if i == 0 else cuerpo) + linea)
    if not nodo.hijos:
        salida.append(cuerpo + estado_hoja(nodo, letras))
        return
    salida.append(cuerpo + "│")
    for j, h in enumerate(nodo.hijos):
        ultimo = (j == len(nodo.hijos) - 1)
        cab, sub = _ramas(cuerpo, ultimo)
        dibujar_ascii(h, cab, sub, letras, salida)
        if not ultimo:
            salida.append(cuerpo + "│")


def _esc(txt):
    return txt.replace("\\", "\\\\").replace('"', '\\"')


def _dot_cabecera(nombre, nodesep, relleno, etiqueta_arista=False):
    """Cabecera común para los grafos Graphviz (DOT): tablero y encadenamiento."""
    nodo = ('  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, '
            + ('fillcolor="#F4F6F8", ' if relleno else '')
            + 'color="#8A94A6"];')
    arista = ('  edge [color="#8A94A6"'
              + (', fontname="Helvetica", fontsize=10' if etiqueta_arista else '')
              + '];')
    return [
        f"digraph {nombre} {{",
        "  rankdir=TB;",
        f"  graph [nodesep={nodesep}, ranksep=0.5];",
        nodo,
        arista,
    ]


def a_dot(raiz, letras):
    """Convierte el tablero en un grafo Graphviz (DOT) para st.graphviz_chart."""
    out = _dot_cabecera("Tablero", 0.4, True)
    contador = [0]

    def visitar(nodo):
        nid = f"n{contador[0]}"
        contador[0] += 1
        etiqueta = list(nodo.lineas)
        color = None
        if not nodo.hijos:
            if nodo.cerrada:
                etiqueta.append("✕ CERRADA")
                etiqueta.append(f"({nodo.razon})")
                color = "#F8D7DA"
            else:
                m = modelo_de(nodo, letras)
                etiqueta.append("○ ABIERTA")
                etiqueta.append(", ".join(f"{k}={v}" for k, v in m.items()))
                color = "#D4EDDA"
        texto_etq = "\\n".join(_esc(l) for l in etiqueta)
        attrs = f'label="{texto_etq}"'
        if color:
            attrs += f', fillcolor="{color}"'
        out.append(f"  {nid} [{attrs}];")
        for h in nodo.hijos:
            hid = visitar(h)
            out.append(f"  {nid} -> {hid};")
        return nid

    visitar(raiz)
    out.append("}")
    return "\n".join(out)

# =====================================================================
#            ENCADENAMIENTO HACIA ADELANTE Y HACIA ATRÁS
# =====================================================================
# Se trabaja con HECHOS (literales) y REGLAS  premisas → conclusión,
# donde las premisas y la conclusión son literales (p ó ¬p).
Regla = namedtuple("Regla", "etq premisas conclusion")


def txt_regla(r):
    return " ∧ ".join(formatear(p) for p in r.premisas) + " → " + formatear(r.conclusion)


def significado(l, tr):
    """Texto en español de un literal."""
    if l[0] == 'atom':
        return tr.letra_a_texto.get(l[1], l[1])
    return "NO: " + tr.letra_a_texto.get(l[1][1], l[1][1])


# --- conversión a cláusulas (para el modo "usar contrapositivas") -----------
def a_nnf(f, neg=False):
    """Forma normal negativa: negaciones solo sobre átomos, sin → ni ↔."""
    t = f[0]
    if t == 'atom':
        return ('not', f) if neg else f
    if t == 'not':
        return a_nnf(f[1], not neg)
    if t in ('and', 'or'):
        if neg:
            t = 'or' if t == 'and' else 'and'
        return (t, a_nnf(f[1], neg), a_nnf(f[2], neg))
    if t == 'imp':
        return a_nnf(('or', ('not', f[1]), f[2]), neg)
    if t == 'iff':
        return a_nnf(('and', ('imp', f[1], f[2]), ('imp', f[2], f[1])), neg)
    raise ValueError("Fórmula no reconocida")


def a_clausulas(f):
    """Devuelve la fórmula en CNF como lista de cláusulas (frozensets de literales)."""
    def rec(h):
        if h[0] == 'and':
            return rec(h[1]) + rec(h[2])
        if h[0] == 'or':
            return [c1 | c2 for c1 in rec(h[1]) for c2 in rec(h[2])]
        return [frozenset([h])]

    res = []
    for c in rec(a_nnf(f)):
        if any(complemento(l) in c for l in c):   # tautología
            continue
        if c not in res:
            res.append(c)
    return res


def a_conjuncion(f):
    """Lista de literales si f es una conjunción de literales; si no, None."""
    if es_literal(f):
        return [f]
    if f[0] == 'and':
        a, b = a_conjuncion(f[1]), a_conjuncion(f[2])
        if a is not None and b is not None:
            return a + b
    return None


def extraer_reglas(formulas, usar_clausulas=False):
    """
    Obtiene (hechos, reglas, ignoradas) a partir de las fórmulas.

    Modo directo (usar_clausulas=False):
        literal / conjunción de literales      -> hechos
        (conj. literales) → (conj. literales)  -> reglas  (↔ genera dos)
        cualquier otra fórmula                 -> se ignora
    Modo cláusulas (usar_clausulas=True):
        cada fórmula pasa a CNF y cada cláusula  l1 ∨ ... ∨ lk  genera las
        reglas  ¬(los otros) → li. Incluye contrapositivas (modus tollens)
        y permite usar disyunciones.
    """
    hechos, reglas, ignoradas = [], [], []
    vistos = set()

    def add_hecho(etq, l):
        if l not in [h[1] for h in hechos]:
            hechos.append((etq, l))

    def add_regla(etq, prem, concl):
        prem = tuple(dict.fromkeys(prem))
        if concl in prem:
            return
        clave = (frozenset(prem), concl)
        if clave in vistos:
            return
        vistos.add(clave)
        reglas.append(Regla(etq, prem, concl))

    def imp_regla(etq, a, b):
        ant, cons = a_conjuncion(a), a_conjuncion(b)
        if ant is None or cons is None:
            return False
        for c in cons:
            add_regla(etq, ant, c)
        return True

    for etq, _, f in formulas:
        if usar_clausulas:
            for c in a_clausulas(f):
                lits = sorted(c, key=formatear)
                if len(lits) == 1:
                    add_hecho(etq, lits[0])
                else:
                    for l in lits:
                        add_regla(etq, [complemento(x) for x in lits if x != l], l)
            continue

        conj = a_conjuncion(f)
        if conj is not None:
            for l in conj:
                add_hecho(etq, l)
        elif f[0] == 'imp':
            if not imp_regla(etq, f[1], f[2]):
                ignoradas.append(etq)
        elif f[0] == 'iff':
            ok1 = imp_regla(etq, f[1], f[2])
            ok2 = imp_regla(etq, f[2], f[1])
            if not (ok1 and ok2):
                ignoradas.append(etq)
        else:
            ignoradas.append(etq)
    return hechos, reglas, ignoradas

# --- encadenamiento hacia adelante ---------------------------------------
def encadenar_adelante(hechos, reglas):
    """
    Aplica modus ponens hasta saturar.
    Devuelve (conocidos, pasos, contradicciones):
      conocidos: dict literal -> origen
      pasos: lista de reglas aplicadas, en orden
    """
    conocidos = {}
    for etq, l in hechos:
        conocidos.setdefault(l, f"hecho {etq}")
    pasos = []
    cambio = True
    while cambio:
        cambio = False
        for r in reglas:
            if r.conclusion not in conocidos and all(p in conocidos for p in r.premisas):
                conocidos[r.conclusion] = f"regla {r.etq}"
                pasos.append(r)
                cambio = True
    contradicciones = [l for l in conocidos if l[0] == 'atom' and ('not', l) in conocidos]
    return conocidos, pasos, contradicciones


# --- encadenamiento hacia atrás ------------------------------------------
def encadenar_atras(meta, hechos_set, reglas, pila=()):
    """
    Demuestra 'meta' de forma recursiva (búsqueda en profundidad).
    Devuelve un nodo de traza:
      {"meta", "ok", "tipo", "alternativas": [{"regla", "hijos", "ok"}]}
    tipo: 'hecho' | 'ciclo' | 'regla' | 'sin_regla' | 'fallo'
    """
    nodo = {"meta": meta, "ok": False, "tipo": "", "alternativas": []}
    if meta in hechos_set:
        nodo.update(ok=True, tipo="hecho")
        return nodo
    if meta in pila:
        nodo["tipo"] = "ciclo"
        return nodo

    candidatas = [r for r in reglas if r.conclusion == meta]
    if not candidatas:
        nodo["tipo"] = "sin_regla"
        return nodo

    for r in candidatas:
        hijos, todo_ok = [], True
        for p in r.premisas:
            h = encadenar_atras(p, hechos_set, reglas, pila + (meta,))
            hijos.append(h)
            if not h["ok"]:
                todo_ok = False
                break                      # basta una premisa fallida
        nodo["alternativas"].append({"regla": r, "hijos": hijos, "ok": todo_ok})
        if todo_ok:
            nodo.update(ok=True, tipo="regla")
            return nodo
    nodo["tipo"] = "fallo"
    return nodo

_DESC_ATRAS = {
    "hecho": "(es un hecho)",
    "ciclo": "(ciclo: ya se está intentando probar)",
    "sin_regla": "(ni es hecho ni hay regla que lo concluya)",
    "fallo": "(ninguna regla lo logra probar)",
    "regla": "",
}


def ascii_atras(nodo, cabeza, cuerpo, salida):
    marca = "✔" if nodo["ok"] else "✘"
    salida.append(f"{cabeza}{marca} Meta: {formatear(nodo['meta'])}  {_DESC_ATRAS[nodo['tipo']]}".rstrip())
    alts = nodo["alternativas"]
    for k, alt in enumerate(alts):
        ult = (k == len(alts) - 1)
        m = "✔" if alt["ok"] else "✘"
        salida.append(f"{cuerpo}{'└── ' if ult else '├── '}por {alt['regla'].etq}: "
                      f"{txt_regla(alt['regla'])}  {m}")
        sub = cuerpo + ("    " if ult else "│   ")
        for j, h in enumerate(alt["hijos"]):
            ul = (j == len(alt["hijos"]) - 1)
            cab, subcuerpo = _ramas(sub, ul)
            ascii_atras(h, cab, subcuerpo, salida)


def dot_atras(raiz):
    out = _dot_cabecera("Atras", 0.35, False, etiqueta_arista=True)
    contador = [0]

    def visitar(n):
        nid = f"m{contador[0]}"
        contador[0] += 1
        color = "#D4EDDA" if n["ok"] else ("#FFF3CD" if n["tipo"] == "ciclo" else "#F8D7DA")
        etq = f"{'✔' if n['ok'] else '✘'} {formatear(n['meta'])}"
        if n["tipo"] == "hecho":
            etq += "\\n(hecho)"
        elif n["tipo"] == "ciclo":
            etq += "\\n(ciclo)"
        elif n["tipo"] == "sin_regla":
            etq += "\\n(sin regla)"
        out.append(f'  {nid} [label="{_esc(etq)}", fillcolor="{color}"];')
        for alt in n["alternativas"]:
            estilo = "solid" if alt["ok"] else "dashed"
            for h in alt["hijos"]:
                hid = visitar(h)
                out.append(f'  {nid} -> {hid} [label="{_esc(alt["regla"].etq)}", style={estilo}];')
        return nid

    visitar(raiz)
    out.append("}")
    return "\n".join(out)

# =====================================================================
#              API DE ALTO NIVEL (encadenamiento + explicación)
# =====================================================================
def _estado_meta(conocidos, meta):
    """Clasifica la meta respecto a los hechos conocidos (enc. adelante)."""
    if meta is None:
        return "sin_meta", None
    if meta in conocidos:
        return "deducida", conocidos[meta]
    if complemento(meta) in conocidos:
        return "negada", conocidos[complemento(meta)]
    return "desconocida", None


def encadenar(formulas, meta=None, usar_clausulas=False, auto_clausulas=True):
    """
    API de alto nivel: ejecuta ambos encadenamientos sobre `formulas`
    (lista de (etq, texto, formula)) y, opcionalmente, comprueba `meta`.

    Si `auto_clausulas` es True y la meta no se deduce en modo directo, se
    reintenta automáticamente en modo cláusulas/contrapositivas.

    Devuelve un dict con: modo, auto, hechos, reglas, ignoradas, conocidos,
    pasos, contradicciones, meta, estado, origen y (si hay meta) traza_atras.
    estado ∈ {'deducida', 'negada', 'desconocida', 'sin_meta'}.
    """
    def _corrida(usar):
        hechos, reglas, ignoradas = extraer_reglas(formulas, usar)
        conocidos, pasos, contrad = encadenar_adelante(hechos, reglas)
        return {"hechos": hechos, "reglas": reglas, "ignoradas": ignoradas,
                "conocidos": conocidos, "pasos": pasos, "contradicciones": contrad}

    r = _corrida(usar_clausulas)
    auto = False
    if meta is not None and not usar_clausulas and auto_clausulas:
        if (_estado_meta(r["conocidos"], meta)[0] == "desconocida"
                and not r["contradicciones"]):
            r2 = _corrida(True)
            if (_estado_meta(r2["conocidos"], meta)[0] != "desconocida"
                    or r2["contradicciones"]):
                r, auto = r2, True

    estado, origen = _estado_meta(r["conocidos"], meta)
    resultado = {
        "modo": "clausulas" if (usar_clausulas or auto) else "directo",
        "auto": auto,
        "hechos": r["hechos"],
        "reglas": r["reglas"],
        "ignoradas": r["ignoradas"],
        "conocidos": r["conocidos"],
        "pasos": r["pasos"],
        "contradicciones": r["contradicciones"],
        "meta": meta,
        "estado": estado,
        "origen": origen,
    }
    if meta is not None:
        hechos_set = {l for _, l in r["hechos"]}
        resultado["traza_atras"] = encadenar_atras(meta, hechos_set, r["reglas"])
    return resultado


def explicacion_adelante(pasos, tr):
    """Lista de líneas en español que justifican cada paso del enc. adelante."""
    lineas = []
    for i, r in enumerate(pasos, 1):
        prem = " y ".join(f"«{significado(p, tr)}»" for p in r.premisas)
        lineas.append(
            f"Paso {i}: de {prem}, con la regla {r.etq} ({txt_regla(r)}), "
            f"se deduce «{significado(r.conclusion, tr)}».")
    return lineas


def explicacion_atras(traza, tr, nivel=0):
    """Lista de líneas en español que explican la traza del enc. hacia atrás."""
    sang = "  " * nivel
    marca = "✔" if traza["ok"] else "✘"
    detalle = {
        "hecho": "es un hecho conocido",
        "ciclo": "ciclo: ya se está intentando probar",
        "sin_regla": "no es un hecho ni hay regla que lo concluya",
        "fallo": "ninguna regla logra probarlo",
        "regla": "",
    }.get(traza["tipo"], "")
    linea = f"{sang}{marca} Para «{significado(traza['meta'], tr)}»"
    lineas = [(linea + f": {detalle}").rstrip() if detalle else linea]
    for alt in traza["alternativas"]:
        m = "✔" if alt["ok"] else "✘"
        lineas.append(f"{sang}  · con la regla {alt['regla'].etq} "
                      f"({txt_regla(alt['regla'])}) {m}")
        for h in alt["hijos"]:
            lineas.extend(explicacion_atras(h, tr, nivel + 2))
    return lineas


# --------------------- PROCESO COMPLETO -------------------------------------
_RE_META = re.compile(r"^\s*(?:meta|objetivo|consulta)\s*:\s*(.+)$", re.IGNORECASE)


def separar_meta(texto):
    """Separa líneas 'META: frase' del resto. Devuelve (texto_sin_meta, meta o '')."""
    meta, resto = "", []
    for linea in texto.splitlines():
        m = _RE_META.match(linea)
        if m:
            meta = m.group(1).strip()
        else:
            resto.append(linea)
    return "\n".join(resto), meta


def parsear_entrada(texto):
    """Cada línea: 'ETIQUETA: frase' o solo 'frase'. Las líneas con # son comentarios."""
    kb = []
    lineas = (l for l in texto.splitlines() if l.strip() and not l.strip().startswith("#"))
    for n, linea in enumerate(lineas, 1):
        m = re.match(r"^\s*([A-Za-z]\w{0,3})\s*:\s*(.+)$", linea)
        if m:
            kb.append((m.group(1), m.group(2).strip()))
        else:
            kb.append((f"F{n}", linea.strip()))
    return kb


def leer_archivo(archivo):
    """Decodifica un archivo subido (UTF-8 o, si falla, Latin-1)."""
    datos = archivo.getvalue()
    try:
        return datos.decode("utf-8-sig")
    except UnicodeDecodeError:
        return datos.decode("latin-1")


def analizar(kb):
    """Traduce, construye el tablero y devuelve todos los resultados."""
    tr = Traductor()
    formulas = [(etq, texto, tr.traducir(texto)) for etq, texto in kb]
    letras = list(tr.letra_a_texto.keys())

    raiz = Nodo(["Supuesto: todas las fórmulas de la KB son Verdaderas"] +
                [f"   {etq}: {formatear(f)}" for etq, _, f in formulas])
    expandir(raiz, [f for _, _, f in formulas], set())

    ramas = hojas(raiz)
    return {
        "tr": tr, "formulas": formulas, "letras": letras, "raiz": raiz,
        "ramas": ramas,
        "abiertas": [r for r in ramas if r.abierta],
        "cerradas": [r for r in ramas if r.cerrada],
    }
