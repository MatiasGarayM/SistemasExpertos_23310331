# -*- coding: utf-8 -*-
# para correr ingrese lo siguiente en terminal:
#   py -3.12 -m streamlit run arbolsemántico.py
#
# La lógica (parser, tableros semánticos y encadenamientos) vive en motor.py;
# este archivo solo contiene la interfaz de usuario en Streamlit.

import os
import sys

# Asegura que motor.py (en el mismo directorio) sea importable aunque
# Streamlit se ejecute desde otro directorio de trabajo.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import copy

import streamlit as st

import akinator
import voz

from motor import (
    a_dot,
    analizar,
    ascii_atras,
    complemento,
    dibujar_ascii,
    dot_atras,
    encadenar,
    es_literal,
    explicacion_adelante,
    explicacion_atras,
    formatear,
    leer_archivo,
    modelo_de,
    parsear_entrada,
    separar_meta,
    significado,
    txt_regla,
)

# ------------------------------ INTERFAZ STREAMLIT ---------------------------
# ejemplo -> (base de conocimiento, meta)
EJEMPLOS = {
    "Día / trabajo (consistente)": (
        "R1: Si es de día, entonces voy a trabajar\n"
        "R2: Si llueve, entonces no voy a trabajar\n"
        "H1: Es de día",
        "Voy a trabajar"),
    "Inconsistente": (
        "R1: Si es de día, entonces voy a trabajar\n"
        "R2: Si llueve, entonces no voy a trabajar\n"
        "H1: Es de día\n"
        "H2: Llueve",
        "Voy a trabajar"),
    "Disyunción (requiere contrapositivas)": (
        "R1: Llueve o hace frío\n"
        "R2: Si llueve, entonces me quedo en casa\n"
        "H1: No me quedo en casa",
        "Hace frío"),
    "Bicondicional": (
        "R1: Apruebo si y solo si estudio\n"
        "H1: No estudio\n"
        "H2: Apruebo",
        "Estudio"),
    "Cadena larga": (
        "R1: Si llueve y hace frío, entonces me quedo en casa\n"
        "R2: Si me quedo en casa, entonces preparo café\n"
        "R3: Si preparo café, entonces leo un libro\n"
        "H1: Llueve\n"
        "H2: Hace frío",
        "Leo un libro"),
}

def mostrar_base(hechos, reglas, ignoradas, tr):
    """Muestra los hechos y reglas que usan los encadenamientos."""
    with st.expander(f"Hechos ({len(hechos)}) y reglas ({len(reglas)}) usados"):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Hechos**")
            st.dataframe(
                [{"Origen": e, "Literal": formatear(l), "Significado": significado(l, tr)}
                 for e, l in hechos],
                hide_index=True, use_container_width=True)
        with c2:
            st.markdown("**Reglas**")
            st.dataframe(
                [{"Origen": r.etq, "Regla": txt_regla(r)} for r in reglas],
                hide_index=True, use_container_width=True)
    if ignoradas:
        st.warning("Estas fórmulas no tienen forma de hecho ni de regla y se ignoraron: "
                   + ", ".join(ignoradas)
                   + ". El encadenamiento ya intenta automáticamente el modo **cláusulas/contrapositivas**; "
                   "si aun así no bastan, puedes forzarlo activando **«Usar cláusulas y contrapositivas»**.")

def pantalla_juego(leer_en_voz=True):
    """Pantalla interactiva del juego tipo Akinator."""
    if "juego" not in st.session_state:
        st.session_state["juego"] = akinator.nueva_partida()

    win = st.session_state.pop("win", None)
    if win:
        st.success(f"¡Adiviné! Era **{win}**.")
        st.balloons()
        # Reset TTS deduplication keys and failure counter for new game
        st.session_state["juego"]["_ultima_pregunta"] = None
        st.session_state["juego"]["_ultima_adivinanza"] = None
        st.session_state["tts_fallos"] = 0
    learned = st.session_state.pop("learned", None)
    if learned:
        st.success(f"He aprendido sobre **{learned}**. ¡Juguemos otra vez!")
        # Reset TTS deduplication keys and failure counter for new game
        st.session_state["juego"]["_ultima_pregunta"] = None
        st.session_state["juego"]["_ultima_adivinanza"] = None
        st.session_state["tts_fallos"] = 0

    vmsg = st.session_state.pop("voz_msg", None)
    if vmsg:
        st.warning(vmsg)

    g = st.session_state["juego"]
    total = len(g["base"])
    restan = len(g["candidatas"])
    if total:
        st.progress((total - restan) / total,
                    text=f"Candidatas restantes: {restan} de {total}")

    estado = g["estado"]

    if estado == "jugando":
        sg = akinator.siguiente_pregunta(g)
        if sg is None:
            st.warning("No tengo más preguntas que hacer…")
        else:
            rasgo, pregunta = sg
            st.markdown(f"### {pregunta}")
            if leer_en_voz and voz.disponible_tts() and g.get("_ultima_pregunta") != rasgo:
                ok = voz.hablar(pregunta)
                if not ok:
                    st.session_state["tts_fallos"] = st.session_state.get("tts_fallos", 0) + 1
                    st.session_state["voz_msg"] = (
                        "⚠️ No se pudo reproducir audio. Verifica que pyttsx3 "
                        "tenga voces del sistema instaladas."
                    )
                else:
                    st.session_state["tts_fallos"] = 0
                g["_ultima_pregunta"] = rasgo
            c1, c2, c3 = st.columns(3)
            if c1.button("Sí", key=f"si_{rasgo}", use_container_width=True):
                akinator.responder(g, rasgo, akinator.SI)
                st.rerun()
            if c2.button("No", key=f"no_{rasgo}", use_container_width=True):
                akinator.responder(g, rasgo, akinator.NO)
                st.rerun()
            if c3.button("No se", key=f"tv_{rasgo}", use_container_width=True):
                akinator.responder(g, rasgo, akinator.NO_SE)
                st.rerun()

            v1, v2 = st.columns(2)
            if v1.button("Responder por voz", key=f"voz_{rasgo}",
                         use_container_width=True, disabled=not voz.disponible_stt()):
                with st.spinner("Escuchando… di «sí», «no» o «no se»"):
                    texto = voz.escuchar_microfono()
                resp = voz.interpretar_respuesta(texto)
                if resp:
                    akinator.responder(g, rasgo, resp)
                    st.rerun()
                else:
                    st.session_state["voz_msg"] = (
                        "No entendí la respuesta"
                        + (f" («{texto}»)" if texto else "")
                        + ". Usa los botones o vuelve a intentarlo.")
            if v2.button("Repetir la pregunta", key=f"tts_{rasgo}",
                         use_container_width=True, disabled=not voz.disponible_tts()):
                ok = voz.hablar(pregunta)
                if not ok:
                    st.session_state["tts_fallos"] = st.session_state.get("tts_fallos", 0) + 1
                    st.session_state["voz_msg"] = (
                        "⚠️ No se pudo reproducir audio. Verifica que pyttsx3 "
                        "tenga voces del sistema instaladas."
                    )
                else:
                    st.session_state["tts_fallos"] = 0

    elif estado == "adivinado":
        ent = g["conjetura"]
        st.markdown(f"## ¿Estás pensando en **{ent.nombre}**?")
        if leer_en_voz and voz.disponible_tts() and g.get("_ultima_adivinanza") != ent.nombre:
            ok = voz.hablar(f"¿Estás pensando en {ent.nombre}?")
            if not ok:
                st.session_state["tts_fallos"] = st.session_state.get("tts_fallos", 0) + 1
                st.session_state["voz_msg"] = (
                    "⚠️ No se pudo reproducir audio. Verifica que pyttsx3 "
                    "tenga voces del sistema instaladas."
                )
            else:
                st.session_state["tts_fallos"] = 0
            g["_ultima_adivinanza"] = ent.nombre
        with st.expander("Ver la regla del experto"):
            st.code(akinator.texto_regla(ent), language=None)
            conf = akinator.confirmar_con_motor(g, ent)
            if conf["estado"] == "deducida":
                for linea in explicacion_adelante(conf["pasos"], conf["tr"]):
                    st.write(linea)
            else:
                st.caption("Es la única candidata compatible con tus respuestas.")
        c1, c2 = st.columns(2)
        if c1.button("Sí, es esa", key="gwin", use_container_width=True):
            st.session_state["win"] = ent.nombre
            st.session_state["juego"] = akinator.nueva_partida(g["base"])
            st.rerun()
        if c2.button("No", key="glose", use_container_width=True):
            akinator.descartar_conjetura(g)
            st.rerun()
        if st.button("Escuchar", key="tts_guess", disabled=not voz.disponible_tts()):
            ok = voz.hablar(f"¿Estás pensando en {ent.nombre}?")
            if not ok:
                st.session_state["tts_fallos"] = st.session_state.get("tts_fallos", 0) + 1
                st.session_state["voz_msg"] = (
                    "⚠️ No se pudo reproducir audio. Verifica que pyttsx3 "
                    "tenga voces del sistema instaladas."
                )
            else:
                st.session_state["tts_fallos"] = 0

    elif estado == "sin_candidatas":
        st.warning("No conseguí adivinar… ¿Me ayudas a aprender?")
        nombre = st.text_input("¿En qué estabas pensando?", key="aprender_nombre")
        if st.button("Enseñar y reiniciar", key="aprender_btn",
                     disabled=not nombre.strip(), use_container_width=True):
            akinator.aprender(g, nombre)
            st.session_state["learned"] = nombre.strip()
            st.session_state["juego"] = akinator.nueva_partida(g["base"])
            st.rerun()

    elif estado == "sin_preguntas":
        st.info("Me quedan varias posibilidades y no tengo más preguntas útiles:")
        st.write(", ".join(e.nombre for e in g["candidatas"]))
        if st.button("Reiniciar partida", key="reset_sp"):
            st.session_state["juego"] = akinator.nueva_partida(g["base"])
            st.rerun()

    if g["historial"]:
        with st.expander("Ver preguntas y respuestas"):
            etiquetas = {akinator.SI: "Sí", akinator.NO: "No",
                         akinator.NO_SE: "No se"}
            for h in g["historial"]:
                st.write(f"- {h['pregunta']} → {etiquetas[h['respuesta']]}")


def main():
    st.set_page_config(page_title="Inferenciador / Akinator", page_icon="", layout="wide")

    with st.sidebar:
        modo = st.radio("Modo", ["Inferenciador", "Juego (Akinator)"], key="modo")

    if modo == "Juego (Akinator)":
        with st.sidebar:
            st.header("Juego")
            leer_en_voz = st.toggle("Leer las preguntas en voz alta",
                                    value=True, key="leer_voz",
                                    help="Lee automáticamente cada pregunta en voz alta.")
            
            # --- Estado del TTS ---
            st.divider()
            st.subheader("Voz (TTS)")
            tts_ok = voz.disponible_tts()
            if tts_ok:
                st.success("✅ TTS disponible")
            else:
                st.error("❌ TTS no disponible (falta pyttsx3)")
            
            # Contador de fallos consecutivos para detectar problemas
            if "tts_fallos" not in st.session_state:
                st.session_state["tts_fallos"] = 0
            
            if st.session_state["tts_fallos"] > 0:
                st.warning(f"⚠️ {st.session_state['tts_fallos']} fallo(s) consecutivo(s)")
                if st.button("🔄 Reintentar TTS", use_container_width=True):
                    # Fuerza recreación del motor en siguiente uso
                    if hasattr(voz, 'reintentar_tts'):
                        voz.reintentar_tts()
                    else:
                        # Fallback: reiniciar variable global
                        import voz as voz_mod
                        voz_mod._engine_tts = None
                    st.session_state["tts_fallos"] = 0
                    st.rerun()
        
        st.title("Akinator")
        st.caption("Piensa en un ser vivo y responde a las preguntas; intentaré adivinarlo.")
        pantalla_juego(leer_en_voz)
        return

    st.title(" Inferenciador")
    st.caption("Escribe o sube una base de conocimiento (una frase por línea) "
               "y obtén su traducción a lógica proposicional, el tablero, los modelos "
               "y el encadenamiento hacia adelante y hacia atrás.")

    # --- barra lateral: entrada ---
    with st.sidebar:
        st.header("Base de conocimiento")

        ejemplo = st.selectbox("Cargar ejemplo", list(EJEMPLOS.keys()))
        if st.session_state.get("_ejemplo") != ejemplo:
            st.session_state["_ejemplo"] = ejemplo
            st.session_state["kb_texto"], st.session_state["meta_texto"] = EJEMPLOS[ejemplo]

        archivo = st.file_uploader(
            "…o sube un archivo (.txt / .md)", type=["txt", "md"],
            help="Una frase por línea, con formato opcional ETIQUETA: frase. "
                 "Las líneas que empiezan con # son comentarios y una línea "
                 "«META: frase» define la meta del encadenamiento.")
        if archivo is None:
            st.session_state["_archivo"] = None
        else:
            firma = (archivo.name, archivo.size)
            if st.session_state.get("_archivo") != firma:
                st.session_state["_archivo"] = firma
                kb_txt, meta_archivo = separar_meta(leer_archivo(archivo))
                st.session_state["kb_texto"] = kb_txt
                if meta_archivo:
                    st.session_state["meta_texto"] = meta_archivo

        texto = st.text_area("Frases (formato opcional  ETIQUETA: frase)",
                             key="kb_texto", height=260)
        with st.expander("Conectores y formato"):
            st.markdown(
                "**Conectores reconocidos:** `si … entonces`, `y`, `o`, `no`, "
                "`no es cierto que`, `si y solo si`, `solo si`."
            )
            st.caption("Una frase por línea. Prefijo opcional `ETIQUETA:` "
                       "(p. ej. `R1:`). Las líneas con `#` son comentarios.")

        st.divider()
        st.subheader("Encadenamiento")
        st.text_input("Meta a demostrar (un hecho simple, afirmado o negado)",
                      key="meta_texto", placeholder="Ej.: Voy a trabajar")
        usar_clausulas = st.checkbox(
            "Usar cláusulas y contrapositivas",
            help="Convierte la KB a cláusulas y genera todas las reglas equivalentes "
                 "(p. ej. de «a → b» obtiene también «¬b → ¬a»). Permite usar "
                 "disyunciones y modus tollens.")

        ejecutar = st.button("Analizar", type="primary", use_container_width=True)

    if not ejecutar and "resultado" not in st.session_state:
        st.info("Elige un ejemplo, sube un archivo o escribe tus frases y pulsa **Analizar**.")
        return

    if ejecutar:
        texto_limpio, meta_en_texto = separar_meta(texto)
        kb = parsear_entrada(texto_limpio)
        if not kb:
            st.warning("Escribe al menos una frase.")
            return
        try:
            st.session_state["resultado"] = (kb, analizar(kb))
            st.session_state["meta_extra"] = meta_en_texto
        except ValueError as e:
            st.session_state.pop("resultado", None)
            st.error(f"No se pudo traducir la base de conocimiento: {e}")
            return

    kb, r = st.session_state["resultado"]
    tr, formulas, letras = r["tr"], r["formulas"], r["letras"]

    # --- 1 y 2: átomos y fórmulas ---
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("1) Tabla de equivalencias")
        st.dataframe(
            [{"Átomo": l, "Significado": t} for l, t in tr.letra_a_texto.items()],
            hide_index=True, use_container_width=True)
    with col2:
        st.subheader("2) Fórmulas")
        st.dataframe(
            [{"Etiqueta": e, "Fórmula": formatear(f), "Frase original": t}
             for e, t, f in formulas],
            hide_index=True, use_container_width=True)

    # --- preparación del encadenamiento ---
    meta_txt = (st.session_state.get("meta_texto", "").strip()
                or st.session_state.get("meta_extra", ""))
    meta, error_meta, tr_meta = None, None, tr
    if meta_txt:
        try:
            # Se traduce la meta con una copia del traductor para no añadir
            # átomos nuevos a la tabla de equivalencias de la KB; esa copia
            # (tr_meta) se usa para mostrar el significado de la meta.
            tr_meta = copy.deepcopy(tr)
            f_meta = tr_meta.traducir(meta_txt)
            if es_literal(f_meta):
                meta = f_meta
            else:
                error_meta = ("La meta debe ser una frase simple (afirmada o negada), "
                              "sin conectores como «y», «o» o «si».")
        except ValueError as e:
            error_meta = f"No se pudo traducir la meta: {e}"

    # Ejecuta ambos encadenamientos (con posible fallback automático a cláusulas).
    res = encadenar(formulas, meta, usar_clausulas)

    tab_t, tab_a, tab_b = st.tabs([
        "Tablero semantico",
        "Encadenamiento hacia adelante",
        "Encadenamiento hacia atras",
    ])

    # --- 3 y 4: tablero y resultados ---
    with tab_t:
        st.subheader("3) Tablero semantico")
        st.caption("α = regla sin bifurcación · β = regla con bifurcación · "
                   "rojo = rama cerrada (x) · verde = rama abierta (o)")
        st.graphviz_chart(a_dot(r["raiz"], letras), use_container_width=True)

        with st.expander("Ver versión en texto (ASCII)"):
            salida = []
            dibujar_ascii(r["raiz"], "", "", letras, salida)
            st.code("\n".join(salida), language=None)

        st.subheader("4) Resultados")
        c1, c2, c3 = st.columns(3)
        c1.metric("Ramas totales", len(r["ramas"]))
        c2.metric("Cerradas ✕", len(r["cerradas"]))
        c3.metric("Abiertas ○", len(r["abiertas"]))

        if not r["abiertas"]:
            st.error("Todas las ramas se cierran: la base de conocimiento es "
                     "**INCONSISTENTE / INSATISFACIBLE**.")
        else:
            st.success("La base de conocimiento es **CONSISTENTE / SATISFACIBLE**.")
            st.markdown("**Asignaciones que satisfacen la KB:**")
            filas = []
            for k, rama in enumerate(r["abiertas"], 1):
                m = modelo_de(rama, letras)
                fila = {"Modelo": k}
                fila.update(m)
                filas.append(fila)
            st.dataframe(filas, hide_index=True, use_container_width=True)

            for k, rama in enumerate(r["abiertas"], 1):
                m = modelo_de(rama, letras)
                sig = "; ".join(
                    f"«{tr.letra_a_texto[a]}» es "
                    f"{'verdadero' if v == 'V' else 'falso' if v == 'F' else 'indiferente'}"
                    for a, v in m.items())
                st.write(f"**Modelo {k}:** {sig}")

    # --- 5: encadenamiento hacia adelante ---
    with tab_a:
        st.subheader("5) Encadenamiento hacia adelante")
        st.caption("Parte de los hechos y aplica modus ponens con las reglas cuyas "
                   "premisas ya se conocen, hasta que no se pueda deducir nada nuevo. "
                   f"Modo actual: **{res['modo']}**.")
        if res["auto"]:
            st.info("La meta no se podía deducir en modo directo, así que se activó "
                    "automáticamente el modo **cláusulas/contrapositivas**.")
        mostrar_base(res["hechos"], res["reglas"], res["ignoradas"], tr)

        conocidos, pasos = res["conocidos"], res["pasos"]

        st.markdown("**Pasos de inferencia:**")
        if pasos:
            st.dataframe(
                [{"Paso": i, "Regla": p.etq, "Aplicación": txt_regla(p),
                  "Se deduce": formatear(p.conclusion),
                  "Significado": significado(p.conclusion, tr)}
                 for i, p in enumerate(pasos, 1)],
                hide_index=True, use_container_width=True)
            with st.expander("Ver explicación en lenguaje natural"):
                for linea in explicacion_adelante(pasos, tr):
                    st.write(linea)
        else:
            st.info("Con los hechos y reglas disponibles no se deduce nada nuevo.")

        st.markdown("**Hechos conocidos al terminar (cierre):**")
        st.dataframe(
            [{"Literal": formatear(l), "Significado": significado(l, tr), "Origen": o}
             for l, o in conocidos.items()],
            hide_index=True, use_container_width=True)

        if res["contradicciones"]:
            st.error("Se derivó una contradicción en: "
                     + ", ".join(formatear(l) for l in res["contradicciones"])
                     + ". La base de conocimiento es **inconsistente**.")

        if error_meta:
            st.error(error_meta)
        elif meta is not None:
            if res["estado"] == "deducida":
                st.success(f"La meta **{formatear(meta)}** («{significado(meta, tr_meta)}») "
                           f"**se deduce** ({res['origen']}).")
            elif res["estado"] == "negada":
                st.error(f"Se deduce lo contrario de la meta: "
                         f"**{formatear(complemento(meta))}**.")
            else:
                st.warning(f"La meta **{formatear(meta)}** **no se puede deducir** con las "
                           "reglas disponibles (esto no prueba que sea falsa).")
        else:
            st.caption("Escribe una meta en la barra lateral para ver si se deduce.")

    # --- 6: encadenamiento hacia atrás ---
    with tab_b:
        st.subheader("6) Encadenamiento hacia atrás")
        st.caption("Parte de la meta: si no es un hecho, busca reglas que la concluyan e "
                   "intenta demostrar sus premisas de forma recursiva. "
                   f"Modo actual: **{res['modo']}**.")
        mostrar_base(res["hechos"], res["reglas"], res["ignoradas"], tr)

        if error_meta:
            st.error(error_meta)
        elif meta is None:
            st.info("Escribe una meta en la barra lateral (por ejemplo: «Voy a trabajar»).")
        else:
            traza = res["traza_atras"]
            hechos_set = {l for _, l in res["hechos"]}

            if traza["ok"]:
                st.success(f"La meta **{formatear(meta)}** («{significado(meta, tr_meta)}») "
                           "**se demuestra**.")
            else:
                st.warning(f"La meta **{formatear(meta)}** **no se pudo demostrar** con las "
                           "reglas disponibles (esto no prueba que sea falsa).")
                if complemento(meta) in hechos_set:
                    st.error(f"Además, **{formatear(complemento(meta))}** es un hecho: "
                             "la meta contradice la base de conocimiento.")

            st.caption("verde = demostrado (ok) · rojo = falló (x) · amarillo = ciclo · "
                       "linea punteada = regla que fallo")
            st.graphviz_chart(dot_atras(traza), use_container_width=True)

            with st.expander("Ver versión en texto (ASCII)"):
                salida = []
                ascii_atras(traza, "", "", salida)
                st.code("\n".join(salida), language=None)

            with st.expander("Ver explicación en lenguaje natural"):
                for linea in explicacion_atras(traza, tr):
                    st.write(linea)


if __name__ == "__main__":
    main()
