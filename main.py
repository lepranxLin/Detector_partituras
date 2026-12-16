# Proyecto de Visión por Computadores: Detector_partituras
# ----------------------------------------------------------------------
import argparse
import cv2
import pygame
from pathlib import Path
from music_functions.controles import BPM_DEFECTO, BPM_MINIMO, BPM_MAXIMO
# Importar scripts de las funciones
import detect_lines
import music_player
import sheet_reading
from cargar_partitura import cargar_partitura

# Scripts de YOLO
from YOLO_detect_simbol import detectar_figuras, visualizar_figuras, asociar_figuras
from YOLO_detect_head import detectar_simbolos, visualizar_detecciones, filtro_simbolos


class Data:

    def __init__(self):
        self.num_lineas = 0
        self.num_pentagramas = 0
        self.posicion_lineas = []
        self.claves = []
        self.notas = []
        self.sistemas = []


# ---------------------------------------------------------------
# Mejorar la calidad de la imagen
# ---------------------------------------------------------------

def mejorar_calidad(imagen, escala=2):

    # Convertir a escala de grises
    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)

    # Mejorar el contraste local
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gris = clahe.apply(gris)

    # Mejorar la nitidez de los símbolos
    suavizada = cv2.GaussianBlur(gris, (0, 0), 0.8)
    gris = cv2.addWeighted(gris, 1.5, suavizada, -0.5, 0)

    # Aumentar la resolución después de aplicar los filtros
    gris = cv2.resize(gris, None, fx=escala, fy=escala, interpolation=cv2.INTER_LANCZOS4)

    # Recuperar los tres canales
    return cv2.cvtColor(gris, cv2.COLOR_GRAY2BGR)



# ---------------------------------------------------------------
# Procesar una página de la partitura
# ---------------------------------------------------------------
def procesar_pagina(partitura, num_pagina):

    # Transformar a escala de grises
    partitura_grey = cv2.cvtColor(partitura, cv2.COLOR_BGR2GRAY)
    data = Data()

    altura, anchura, data.num_pentagramas, imagen_lineas, imagen_simbolos, posiciones_lineas = detect_lines.procesar_partitura(partitura_grey)
    data.num_lineas = len(posiciones_lineas)

    if data.num_pentagramas == 0:
        print("No se han detectado pentagramas.")
        return data

    # Agrupar las líneas de cinco en cinco
    for i in range(0, data.num_lineas, 5):
        pentagrama = posiciones_lineas[i:i + 5]
        data.posicion_lineas.append(pentagrama)


    # ------------------------------------------------------------
    # Detectar símbolos
    # ------------------------------------------------------------

    # Detectar símbolos mediante best1.pt
    simbolos = detectar_simbolos(partitura)
    visualizar_detecciones(partitura, simbolos)

    # Detectar figuras musicales mediante best.pt
    figuras = detectar_figuras(partitura)
    visualizar_figuras(partitura, figuras)

    # Guardar las detecciones correspondientes a cada página
    carpeta = Path("detecciones_paginas")
    carpeta.mkdir(exist_ok=True)

    archivo_simbolos = Path("detecciones.png")
    archivo_figuras = Path("detecciones_figuras.png")

    if archivo_simbolos.exists():
        archivo_simbolos.replace(carpeta / f"pagina_{num_pagina}_simbolos.png")

    if archivo_figuras.exists():
        archivo_figuras.replace(carpeta / f"pagina_{num_pagina}_figuras.png")

    # Combinar la información de ambos modelos
    simbolos = asociar_figuras(simbolos, figuras)

    # Extraer las claves musicales
    claves = [simbolo for simbolo in simbolos if simbolo["nombre"] in ("claveSol", "claveFa")]
    claves.sort(key=lambda s: s["x"])

    # Asociar cada clave a su pentagrama
    for i in range(data.num_pentagramas):

        primera_linea = data.posicion_lineas[i][0]
        ultima_linea = data.posicion_lineas[i][4]
        tipo_clave = None

        for clave in claves:
            y = clave["y"]

            if primera_linea <= y <= ultima_linea:
                tipo_clave = clave["nombre"]
                break

        data.claves.append(tipo_clave)

    # ------------------------------------------------------------
    # Asignar notas dependiendo de su posición
    # ------------------------------------------------------------

    # Inicializar el vector de notas
    data.notas = [None] * data.num_pentagramas

    # Ordenar los pentagramas: Fa antes que Sol
    orden_pentagramas = sorted(range(data.num_pentagramas), key=lambda i: 0 if data.claves[i] == "claveFa" else 1)

    for i in orden_pentagramas:
        simbolos_ordenados = filtro_simbolos(data, simbolos, i)
        vector = sheet_reading.lectura(data.claves[i], data, simbolos_ordenados, i)
        data.notas[i] = vector

    # Identificar los sistemas musicales
    data.sistemas = sheet_reading.agrupar_pentagramas(data)

    return data


# ---------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------
def main():

    print("_______________Detector de Partituras__________________\n")
    print("Pausar / Reanudar: S")
    print("Retroceder:       R")
    print("Avanzar:          J")
    print("Aumentar BPM:     +")
    print("Disminuir BPM:    -")
    print("Salir:            X\n")

    parser = argparse.ArgumentParser(description="Programa para cargar e interpretar partituras")
    parser.add_argument("--imagen", "-i", type=str, default="sencillo.png", help="Ruta de la imagen o documento PDF")
    args = parser.parse_args()

    # Eliminar las detecciones de ejecuciones anteriores
    carpeta = Path("detecciones_paginas")
    carpeta.mkdir(exist_ok=True)

    for archivo in carpeta.glob("pagina_*.png"):
        if archivo.is_file():
            archivo.unlink()

    eventos_totales = []
    duracion_total = 0
    num_paginas = 0

    try:

        # Recorrer las páginas de la partitura
        for num_pagina, partitura in cargar_partitura(args.imagen):

            num_paginas += 1
            data = procesar_pagina(partitura, num_pagina)

            eventos, duracion_pagina = music_player.construir_partitura(data)

            # Ajustar los tiempos de la página
            for evento in eventos:
                evento["inicio"] += duracion_total
                evento["fin"] += duracion_total
                evento["pagina"] = num_pagina
                eventos_totales.append(evento)

            duracion_total += duracion_pagina

        eventos_totales.sort(key=lambda e: e["inicio"])

        # Mostrar información general
        if not eventos_totales:
            print("No se han encontrado notas para reproducir.")
            return

        # Reproducir la partitura
        start = input("\n¿Reproducir partitura? (s/n): ")

        if start.lower().strip() == "s":

            while True:

                try:
                    entrada = input(f"Velocidad de reproducción ({BPM_DEFECTO} BPM): ").strip()
                    bpm = int(entrada) if entrada else BPM_DEFECTO

                    if BPM_MINIMO <= bpm <= BPM_MAXIMO:
                        break

                    print(f"Introduce un valor entre {BPM_MINIMO} y {BPM_MAXIMO} BPM.")

                except ValueError:
                    print("Introduce un número entero válido.")

            music_player.reproducir_eventos(eventos_totales, duracion_total, bpm=bpm)

    except KeyboardInterrupt:
        print("\nPrograma interrumpido.")

    except (FileNotFoundError, ValueError) as error:
        print(f"\nError: {error}")

    finally:
        if pygame.mixer.get_init():
            pygame.mixer.stop()

        pygame.quit()


if __name__ == "__main__":
    main()
