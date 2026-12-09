import pygame
from pathlib import Path
from time import perf_counter
from itertools import zip_longest, groupby
import os
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
# Inicializar salida estéreo
pygame.mixer.init(
    frequency=44100,
    size=-16,
    channels=2,
    buffer=512
)

# Permitir hasta 64 sonidos simultáneos
pygame.mixer.set_num_channels(64)

# Carpeta de las notas
RUTA = Path(__file__).parent / "Notas.wav"

# Configuración musical
BPM = 110
COMPAS = (4, 4)

# Duración de una negra en milisegundos
PULSO = 60000 / BPM

# Almacenar los sonidos cargados
SONIDOS = {}

# Duraciones expresadas en pulsos
DURACIONES = {

    # Cabezas detectadas
    "cabezaRedonda": 4,
    "cabezaBlanca": 2,
    "cabezaNegra": 1,

    # Figuras musicales completas
    "redonda": 4,
    "blanca": 2,
    "negra": 1,
    "corchea": 0.5,
    "semicorchea": 0.25,
    "fusa": 0.125,
    "semifusa": 0.0625,

    # Silencios
    "silencioRedonda": 4,
    "silencioBlanca": 2,
    "silencioNegra": 1,
    "silencioCorchea": 0.5,
    "silencioSemicorchea": 0.25,
    "silencioFusa": 0.125,
    "silencioSemifusa": 0.0625
}


# --------------------------------------------------
# Convertir las alteraciones a notas con sostenidos
# --------------------------------------------------
def convertir_nota(nota, octava, alteracion):

    semitonos = {
        "Do": 0,
        "Re": 2,
        "Mi": 4,
        "Fa": 5,
        "Sol": 7,
        "La": 9,
        "Si": 11
    }

    cromatica = [
        "Do", "Do#",
        "Re", "Re#",
        "Mi",
        "Fa", "Fa#",
        "Sol", "Sol#",
        "La", "La#",
        "Si"
    ]

    indice = octava * 12 + semitonos[nota]

    if alteracion in ("#", "♯"):
        indice += 1

    elif alteracion in ("b", "♭"):
        indice -= 1

    elif alteracion == "##":
        indice += 2

    elif alteracion == "bb":
        indice -= 2

    nueva_octava = indice // 12
    nueva_nota = cromatica[indice % 12]

    # Adaptar a nuestra nomenclatura: Do4#
    if nueva_nota.endswith("#"):
        return f"{nueva_nota[:-1]}{nueva_octava}#"

    return f"{nueva_nota}{nueva_octava}"


# --------------------------------------------------
# Precargar los archivos WAV
# --------------------------------------------------
def cargar_sonidos():

    SONIDOS.clear()

    for archivo in RUTA.glob("*.wav"):

        SONIDOS[archivo.stem] = pygame.mixer.Sound(
            str(archivo)
        )


# --------------------------------------------------
# Reproducir una nota
# --------------------------------------------------
def reproducir_nota(nota, lado):

    sonido = SONIDOS.get(nota)

    if sonido is None:

        print(f"No se encuentra la nota: {nota}.wav")
        return None

    # Separar los canales según la mano
    if lado == "izquierda":
        canales = range(0, 32)

    elif lado == "derecha":
        canales = range(32, 64)

    else:
        canales = range(0, 64)

    # Buscar un canal libre
    for i in canales:

        canal = pygame.mixer.Channel(i)

        if not canal.get_busy():

            canal.play(sonido)

            # Configurar salida estéreo
            if lado == "izquierda":
                canal.set_volume(0.5, 0.0)

            elif lado == "derecha":
                canal.set_volume(0.0, 1.0)

            else:
                canal.set_volume(1.0, 1.0)

            return i

    print(f"No hay canales libres para la mano {lado}")

    return None


# --------------------------------------------------
# Agrupar notas que se tocan simultáneamente
# --------------------------------------------------
def agrupar_notas(vector, lineas):

    grupos = []

    # Calcular tolerancia horizontal
    espacio = (lineas[4] - lineas[0]) / 4
    tolerancia = espacio * 0.6

    vector = sorted(vector, key=lambda s: s["x"])

    for simbolo in vector:

        tipo = simbolo["tipo"]

        if tipo not in DURACIONES:
            continue

        # Los silencios forman eventos independientes
        if tipo.startswith("silencio"):

            grupos.append([simbolo])
            continue

        # Crear el primer grupo
        if not grupos:

            grupos.append([simbolo])
            continue

        anterior = grupos[-1][0]

        diferencia = abs(
            simbolo["x"] - anterior["x"]
        )

        # Comprobar si pertenecen al mismo acorde
        if (
            diferencia <= tolerancia
            and not anterior["tipo"].startswith("silencio")
        ):

            grupos[-1].append(simbolo)

        else:

            grupos.append([simbolo])

    return grupos


# --------------------------------------------------
# Sincronizar los pentagramas de un sistema
# --------------------------------------------------
def sincronizar_pentagramas(data, indices):

    grupos = []

    # Obtener los acordes de cada pentagrama
    for i in indices:

        acordes = agrupar_notas(
            data.notas[i],
            data.posicion_lineas[i]
        )

        for acorde in acordes:

            grupos.append({
                "x": acorde[0]["x"],
                "pentagrama": i,
                "simbolos": acorde
            })

    # Ordenar las notas de ambas manos por X
    grupos.sort(key=lambda g: g["x"])

    # Calcular tolerancia horizontal media
    espacios = []

    for i in indices:

        lineas = data.posicion_lineas[i]

        espacio = (lineas[4] - lineas[0]) / 4

        espacios.append(espacio)

    espacio = sum(espacios) / len(espacios)

    tolerancia = espacio * 0.6

    columnas = []

    for grupo in grupos:

        if columnas:

            anterior = columnas[-1]

            pentagramas = [
                g["pentagrama"] for g in anterior
            ]

            # Comprobar si coinciden horizontalmente
            if (
                abs(grupo["x"] - anterior[0]["x"]) <= tolerancia
                and grupo["pentagrama"] not in pentagramas
            ):

                anterior.append(grupo)
                continue

        columnas.append([grupo])

    return columnas


# --------------------------------------------------
# Determinar la mano que toca cada pentagrama
# --------------------------------------------------
def obtener_lado(data, indice, sistema):

    # Sistema formado por dos pentagramas
    if len(sistema) == 2:

        if indice == sistema[0]:
            return "derecha"

        return "izquierda"

    # Pentagrama independiente
    if data.claves[indice] == "claveFa":
        return "izquierda"

    return "derecha"


# --------------------------------------------------
# Construir la secuencia completa de la partitura
# --------------------------------------------------
def construir_partitura(data):

    eventos = []
    tiempo = 0

    for num_sistema, indices in enumerate(data.sistemas):

        columnas = sincronizar_pentagramas(data, indices)

        # Ambas manos parten del mismo instante
        tiempos = {i: tiempo for i in indices}

        claves_manos = {
            "izquierda": None,
            "derecha": None
        }

        for i in indices:

            lado = obtener_lado(data, i, indices)

            claves_manos[lado] = data.claves[i]

        tiempo_anterior = tiempo

        for columna in columnas:

            # Las notas alineadas comienzan simultáneamente
            inicio = max(
                tiempo_anterior,
                max(
                    tiempos[g["pentagrama"]]
                    for g in columna
                )
            )

            for grupo in columna:

                indice = grupo["pentagrama"]

                lado = obtener_lado(
                    data, indice, indices
                )

                duracion_grupo = 0

                for simbolo in grupo["simbolos"]:

                    tipo = simbolo["tipo"]

                    if tipo not in DURACIONES:
                        continue

                    duracion = DURACIONES[tipo] * PULSO

                    duracion_grupo = max(
                        duracion_grupo,
                        duracion
                    )

                    # Los silencios ocupan tiempo,
                    # pero no generan sonido
                    if tipo.startswith("silencio"):
                        continue

                    nota = simbolo["nota"]
                    octava = simbolo["octava"]

                    if nota is None or octava is None:
                        continue

                    nombre_nota = convertir_nota(
                        nota,
                        octava,
                        simbolo.get("alteracion") or ""
                    )

                    eventos.append({
                        "inicio": inicio,
                        "fin": inicio + duracion,
                        "nota": nombre_nota,
                        "tipo": tipo,
                        "lado": lado,
                        "clave": data.claves[indice],
                        "pentagrama": indice,
                        "sistema": num_sistema,
                        "pentagramas": list(indices),
                        "claves_manos": claves_manos.copy()
                    })

                # Actualizar solamente el tiempo de esta mano
                tiempos[indice] = inicio + duracion_grupo

            tiempo_anterior = inicio

        # Pasar al siguiente sistema cuando terminan ambas manos
                # Comprobar la duración de ambos pentagramas
        duraciones = {
            indice: tiempos[indice] - tiempo
            for indice in indices
        }

        print(f"\nSistema {num_sistema + 1}")

        for indice, duracion in duraciones.items():
            print(
                f"Pentagrama {indice + 1}: "
                f"{duracion:.0f} ms"
            )

        if len(duraciones) > 1:
            diferencia = (
                max(duraciones.values())
                - min(duraciones.values())
            )

            if diferencia > 1:
                print(
                    f"AVISO: diferencia de {diferencia:.0f} ms "
                    "entre pentagramas"
                )

        # Pasar al siguiente sistema
        tiempo = max(tiempos.values())

    eventos.sort(key=lambda e: e["inicio"])

    return eventos, tiempo


# --------------------------------------------------
# Obtener el nombre de una figura musical
# --------------------------------------------------
def nombre_figura(tipo):

    traducciones = {
        "cabezaNegra": "negra",
        "cabezaBlanca": "blanca",
        "cabezaRedonda": "redonda"
    }

    return traducciones.get(tipo, tipo)


# --------------------------------------------------
# Mostrar la cabecera de los pentagramas
# --------------------------------------------------
def mostrar_cabecera(evento):

    pentagramas = evento["pentagramas"]

    if len(pentagramas) == 1:

        print(f"\nPentagrama {pentagramas[0] + 1}\n")

    else:

        print(
            f"\nPentagramas {pentagramas[0] + 1} "
            f"y {pentagramas[1] + 1}\n"
        )

    nombres_claves = {
        "claveSol": "Clave de Sol",
        "claveFa": "Clave de Fa",
        None: ""
    }

    derecha = nombres_claves.get(
        evento["claves_manos"]["derecha"], ""
    )

    izquierda = nombres_claves.get(
        evento["claves_manos"]["izquierda"], ""
    )

    print(f"{izquierda:<23}| {derecha}")
    print("-" * 23 + "+" + "-" * 23)


# --------------------------------------------------
# Mostrar las notas de ambas manos
# --------------------------------------------------
def mostrar_notas(derecha, izquierda):

    for nota_der, nota_izq in zip_longest(
        derecha,
        izquierda,
        fillvalue=None
    ):

        texto_der = ""
        texto_izq = ""

        if nota_der is not None:

            nota = nota_der["nota"]
            tipo = nombre_figura(nota_der["tipo"])

            texto_der = f"{nota} - {tipo}"

        if nota_izq is not None:

            nota = nota_izq["nota"]
            tipo = nombre_figura(nota_izq["tipo"])

            texto_izq = f"{nota} - {tipo}"

        print(
            f"{texto_izq:<23}| {texto_der}",
            flush=True
        )


# --------------------------------------------------
# Reproducir los eventos musicales
# --------------------------------------------------
def reproducir_eventos(eventos, duracion_total):

    cargar_sonidos()

    eventos = sorted(eventos, key=lambda e: e["inicio"])

    pagina_actual = None
    sistema_actual = None

    reloj = perf_counter()

    # Agrupar las notas por su instante de inicio
    for instante, grupo in groupby(
        eventos,
        key=lambda e: e["inicio"]
    ):

        grupo = list(grupo)

        # Esperar al instante correspondiente
        while (perf_counter() - reloj) * 1000 < instante:

            pygame.time.wait(1)

        reproducidas = []

        # Reproducir todas las notas simultáneas
        # ANTES de imprimir cualquier información
        for evento in grupo:

            canal = reproducir_nota(
                evento["nota"],
                evento["lado"]
            )

            if canal is not None:

                reproducidas.append(evento)

        # Mostrar las notas después de iniciar el sonido
        for identificador, bloque in groupby(
            reproducidas,
            key=lambda e: (
                e.get("pagina", 1),
                e["sistema"]
            )
        ):

            bloque = list(bloque)

            pagina, sistema = identificador

            if pagina != pagina_actual:

                pagina_actual = pagina
                sistema_actual = None

                print(
                    f"\n_______________Página "
                    f"{pagina}_______________"
                )

            if sistema != sistema_actual:

                sistema_actual = sistema

                mostrar_cabecera(bloque[0])

            derecha = [
                e for e in bloque
                if e["lado"] == "derecha"
            ]

            izquierda = [
                e for e in bloque
                if e["lado"] == "izquierda"
            ]

            mostrar_notas(derecha, izquierda)

    # Esperar a que terminen los sonidos
    while (
        (perf_counter() - reloj) * 1000 < duracion_total
        or pygame.mixer.get_busy()
    ):

        pygame.time.wait(5)

    print("\nReproducción finalizada.")


# --------------------------------------------------
# Reproducir una partitura individual
# --------------------------------------------------
def reproducir(data):

    eventos, duracion_total = construir_partitura(data)

    reproducir_eventos(eventos, duracion_total)
