import pygame
import time
from pathlib import Path

pygame.mixer.init(frequency=44100, size=-16, channels=2)
pygame.mixer.set_num_channels(32)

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
    intervalo = 0.75

    for i in range(max(len(NOTAS), len(NOTAS2))):

        if i < len(NOTAS):
            piano(NOTAS[i], intervalo)

        if i < len(NOTAS2):
            piano(NOTAS2[i], intervalo)

        time.sleep(intervalo)

    while pygame.mixer.get_busy():
        time.sleep(0.05)


if __name__ == "__main__":
    reproducir()
