# -*- coding: utf-8 -*-
"""
voz.py - Interfaz de voz para el juego tipo Akinator (sin Streamlit).

  * STT (voz -> texto): SpeechRecognition 3.18.0 (+ PyAudio para el micrófono).
  * TTS (texto -> voz): pyttsx3 (>=2.90) (offline, voces del sistema).

Las importaciones son OPCIONALES: si una librería (o PyAudio) no está
instalada, las funciones degradan de forma segura (devuelven None / False)
y el juego sigue funcionando con los botones de texto.
"""

import re

from motor import sin_acentos
from akinator import SI, NO, NO_SE

# --- importaciones opcionales ------------------------------------------------
try:
    import speech_recognition as sr
except Exception:
    sr = None

try:
    import pyttsx3
except Exception:
    pyttsx3 = None


# --- interpretación de respuestas (puro, testeable) --------------------------
_SI_PAL = {"si", "claro", "correcto", "afirmativo", "sip", "aja", "yes",
           "efectivamente", "vale", "ok", "okey", "exacto"}
_NO_PAL = {"no", "nunca", "negativo", "nop", "jamas", "nada"}
_NOSE_FRAS = ("no se", "no lo se", "no lo sé", "puede ser", "quizas", "quizás",
              "a veces", "probablemente", "no estoy seguro", "tal vez", "talvez")


def interpretar_respuesta(texto):
    """Convierte texto (p. ej. el reconocido por STT) en SI / NO / NO_SE.
    Devuelve None si no se reconoce ninguna respuesta."""
    if not texto:
        return None
    t = sin_acentos(str(texto).lower())
    t = re.sub(r"[^a-z0-9 ]+", " ", t)      # quita puntuación
    t = re.sub(r"\s+", " ", t).strip()
    if not t:
        return None

    # 1) frases inequívocas de "no se" (incluye "tal vez")
    if any(f in t for f in _NOSE_FRAS):
        return NO_SE
    # 2) "creo que ..." -> depende de la última palabra
    if "creo que" in t:
        ult = t.split()[-1]
        if ult in _SI_PAL:
            return SI
        if ult in _NO_PAL:
            return NO
        return NO_SE

    # 3) sí / no por palabra (evita subcadenas)
    palabras = t.split()
    if "asi es" in t or any(w in _SI_PAL for w in palabras):
        return SI
    if any(w in _NO_PAL for w in palabras):
        return NO
    return None


# --- capacidades -------------------------------------------------------------
def disponible_stt():
    """True si SpeechRecognition está importada (el micrófono se prueba al usar)."""
    return sr is not None


def disponible_tts():
    """True si pyttsx3 está importada."""
    return pyttsx3 is not None


# --- STT: voz -> texto -------------------------------------------------------
def escuchar_microfono(timeout=5, phrase_time_limit=8, language="es-ES"):
    """Captura una frase del micrófono y la transcribe. None si algo falla
    (sin PyAudio, sin micrófono, sin red o audio ininteligible)."""
    if sr is None:
        return None
    try:
        r = sr.Recognizer()
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=0.5)
            audio = r.listen(source, timeout=timeout,
                             phrase_time_limit=phrase_time_limit)
        return r.recognize_google(audio, language=language)
    except Exception:
        return None


# --- TTS: texto -> voz -------------------------------------------------------
_engine_tts = None


def _motor_tts():
    """Devuelve un motor pyttsx3 reutilizable (se crea una sola vez)."""
    global _engine_tts
    if _engine_tts is None:
        _engine_tts = pyttsx3.init()
    return _engine_tts


def _seleccionar_voz(engine, idioma):
    """Elige una voz cuyo id/nombre codifique el idioma (p. ej. 'es', 'es-ES').
    Evita coincidencias por subcadena corta (como 'es' dentro de otra palabra)."""
    try:
        for v in engine.getProperty("voices"):
            nombre = (getattr(v, "name", "") or "").lower()
            ident = (getattr(v, "id", "") or "").lower()
            tokens = set(t for t in re.split(r"[^a-z]+", nombre + " " + ident) if t)
            if idioma in tokens or any(t.startswith(idioma + "-") for t in tokens):
                engine.setProperty("voice", v.id)
                return True
    except Exception:
        pass
    return False


def hablar(texto, idioma="es", rate=180):
    """Reproduce `texto` por los altavoces. Devuelve False si no se pudo."""
    global _engine_tts
    if pyttsx3 is None or not texto:
        return False
    try:
        engine = _motor_tts()
        _seleccionar_voz(engine, idioma)
        engine.setProperty("rate", rate)
        engine.say(texto)
        engine.runAndWait()
        return True
    except Exception:
        _engine_tts = None            # fuerza reintentar con un motor nuevo
        return False


def reintentar_tts():
    """Fuerza recreación del motor TTS en el siguiente uso."""
    global _engine_tts
    _engine_tts = None