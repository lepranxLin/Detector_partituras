import pygame
import time
from pathlib import Path
import threading

pygame.mixer.init(frequency=44100, size=-16, channels=2)
pygame.mixer.set_num_channels(32)
#Variables de control de la reproduccion
pausado = False
reproduciendo = False
velocidad = 1.0
hilo_reproduccion = None #guarda el hilo que ejecutará la musica en segundo planoo
bloqueo = threading.Lock() #protege variables compartidas entre hilos
notas_actuales = []
indice_actual = -1

CARPETA = Path(__file__).resolve().parent / "Notas.wav"

# Cargar todas las grabaciones del piano
SONIDOS = {
    archivo.stem: pygame.mixer.Sound(str(archivo))
    for archivo in CARPETA.glob("*.wav")
}

print(f"Se han cargado {len(SONIDOS)} notas del piano")


def piano(nota, duracion=0.75):
    """Reproduce una nota grabada de tu piano."""

    if nota not in SONIDOS:
        print(f"Nota no encontrada: {nota}")
        return

    canal = pygame.mixer.find_channel()

    if canal:
        canal.play(
            SONIDOS[nota],
            maxtime=int(duracion * 1000)
        )

#FUNCIONES DE CONTROL DE LA REPRODUCCION
def pausar():
    global pausado

    with bloqueo:
        if reproduciendo and not pausado:
            pausado = True
            pygame.mixer.pause()

def reanudar():
    global pausado

    with bloqueo:
        if reproduciendo and pausado:
            pausado = False
            pygame.mixer.unpause()

def detener():
    global reproduciendo, pausado

    with bloqueo:
        reproduciendo = False
        pausado = False
        pygame.mixer.stop()

def cambiar_velocidad(nueva_velocidad):
    global velocidad

    if nueva_velocidad > 0:
        with bloqueo:
            velocidad = nueva_velocidad

  
# Clave de sol
NOTAS = [
    "Do4",
    "Re4",
    "Mi4",
    "Fa4",
    "Sol4",
    "La4",
    "Si4"
]

# Clave de fa
NOTAS2 = [
    "Do3",
    "Mi3",
    "Sol3",
    "Do3",
    "Mi3",
    "Sol3",
    "Do3"
]

def reproducir():
    global reproduciendo, pausado, notas_actuales, indice_actual
    with bloqueo:
        if reproduciendo:
            return

        reproduciendo = True
        pausado = False
    try:
        for i in range(max(len(NOTAS), len(NOTAS2))):
            while True:
                with bloqueo:
                    if not reproduciendo:
                        return
                    if not pausado:
                        intervalo = 0.75 / velocidad
                        indice_actual = i
                        notas_actuales = []
                        if i < len(NOTAS):
                            notas_actuales.append(NOTAS[i])
                            piano(NOTAS[i], intervalo)
                        if i < len(NOTAS2):
                            notas_actuales.append(NOTAS2[i])
                            piano(NOTAS2[i], intervalo)
                        break

                time.sleep(0.01)

            tiempo_restante = intervalo
            while tiempo_restante > 0:
                with bloqueo:
                    if not reproduciendo:
                        return
                    if not pausado:
                        tiempo_restante -= 0.01
                time.sleep(0.01)
    finally:
        with bloqueo:
            pygame.mixer.stop()
            reproduciendo = False
            pausado = False
            notas_actuales = []
            indice_actual = -1

# Iniciar la reproduccion en un hilo independiente
def iniciar_reproduccion():
    global hilo_reproduccion
    with bloqueo:
        if hilo_reproduccion is not None:
            if hilo_reproduccion.is_alive():
                return

        hilo_reproduccion = threading.Thread(
            target=reproducir,
            daemon=True
        )

        hilo_reproduccion.start()
# Consultar el estado actual de la reproduccion
def obtener_estado():
    with bloqueo:
        return {
            "reproduciendo": reproduciendo,
            "pausado": pausado,
            "velocidad": velocidad,
            "notas_actuales": notas_actuales.copy(),
            "indice_actual": indice_actual
        }


if __name__ == "__main__":
    iniciar_reproduccion()
    time.sleep(1)

    print("Pausando musica")
    pausar()
    print(obtener_estado())
    time.sleep(2)

    print("Reanudando musica")
    reanudar()
    time.sleep(1)

    print("Aumentando velocidad")
    cambiar_velocidad(2.0)
    time.sleep(1)

    print("Deteniendo musica")
    detener()
    hilo_reproduccion.join()
    print(obtener_estado())
