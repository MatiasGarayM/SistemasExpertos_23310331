# SistemasExpertos_23310331

Inferenciador proposicional y juego tipo Akinator con interfaz de voz, hecho en
Python + Streamlit. Permite:

- **Traducir** frases en español a lógica proposicional.
- **Tableros semánticos** (consistencia / modelos).
- **Encadenamiento hacia adelante y hacia atrás** (modus ponens, contrapositivas).
- **Juego tipo Akinator**: adivina un ser vivo haciendo preguntas sí/no.
- **Interfaz de voz**: responde por micrófono y escucha las preguntas.

## Estructura

| Archivo | Contenido |
|---|---|
| `arbolsemántico.py` | Interfaz Streamlit (inferenciador + juego). |
| `motor.py` | Núcleo lógico: parser, tableros y encadenamientos (sin Streamlit). |
| `akinator.py` | Lógica del juego tipo Akinator (sin Streamlit). |
| `voz.py` | STT (SpeechRecognition) y TTS (pyttsx3), opcionales. |
| `test_motor.py`, `test_akinator.py`, `test_voz.py` | Pruebas (unittest). |
| `requirements.txt` | Dependencias. |
| `prueba.txt` | Base de conocimiento de ejemplo. |

## Instalación

Requiere Python 3.12.

```
py -3.12 -m pip install -r requirements.txt
```

## Ejecución

```
py -3.12 -m streamlit run arbolsemántico.py
```

En la barra lateral, elige **Modo**: *Inferenciador* o *Juego (Akinator)*.

## Pruebas

```
py -3.12 -m unittest discover -p "test_*.py" -v
```

## Interfaz de voz

- **STT**: `SpeechRecognition` + `PyAudio` (micrófono); el reconocimiento usa
  `recognize_google` (requiere internet).
- **TTS**: `pyttsx3` (offline, voces del sistema).
- Funciona con el micrófono/altavoces de la **misma máquina** que ejecuta la app
  (uso local). Si falta alguna librería, los controles de voz se desactitan y el
  juego sigue funcionando con los botones de texto.