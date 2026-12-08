from pathlib import Path
from ultralytics import YOLO
from collections import Counter
import cv2

# Ruta del modelo entrenado
PROYECTO = Path(__file__).parent
#MODELO = PROYECTO / "runs" / "music" / "modelo_entrenamiento" / "weights" / "last.pt"
MODELO = PROYECTO / "Entrenamiento" / "music" / "modelo_entrenamiento" / "weights" / "best1.pt"

# Cargar el modelo entrenado
model = YOLO(str(MODELO))

# Clases correspondientes a las cabezas de las notas
TRADUCCIONES = {
    # Cabezas negras
    24: "cabezaNegra",
    25: "cabezaNegra",
    26: "cabezaNegra",
    27: "cabezaNegra",
    156: "cabezaNegra",

    # Cabezas blancas
    28: "cabezaBlanca",
    29: "cabezaBlanca",
    30: "cabezaBlanca",
    31: "cabezaBlanca",
    157: "cabezaBlanca",

    # Cabezas de redonda
    32: "cabezaRedonda",
    33: "cabezaRedonda",
    34: "cabezaRedonda",
    35: "cabezaRedonda",
    158: "cabezaRedonda"
}

# Traducir las clases seleccionadas
model.model.names = {
    clase: TRADUCCIONES.get(clase, nombre)
    for clase, nombre in model.names.items()
}

# IDs de las clases que queremos detectar
CLASES_CABEZAS = list(TRADUCCIONES.keys())

print(model.names)


def detectar_simbolos(imagen):

    resultados = model.predict(
        source=imagen,
        classes=CLASES_CABEZAS,
        imgsz=1280,
        conf=0.15,
        max_det=3000,
        nms=None,
        iou=0.5,
        agnostic_nms=False,
        device=0,
        line_width=1,
        save=True,
        #save_txt=True,
        #save_conf=True,
        #project=str(PROYECTO),
        #name="Predicciones",
        #exist_ok=True
    )

    # Guardar la predicción actual
    #CARPETA = PROYECTO / "Predicciones"
    #CARPETA.mkdir(parents=True, exist_ok=True)

    #resultados[0].save(
        #filename=str(CARPETA / "prediccion.png"),
        #line_width=1,
        #conf=True
    #)

    simbolos = []

    for resultado in resultados:
        for box in resultado.boxes:

            clase = int(box.cls.item())
            nombre = model.names[clase]
            confianza = float(box.conf.item())

            # Coordenadas del rectángulo detectado
            x1, y1, x2, y2 = box.xyxy[0].tolist()

            # Guardar información del símbolo
            simbolos.append({
                "nombre": nombre,
                "clase": clase,
                "confianza": confianza,
                "x": (x1 + x2) / 2,
                "y": (y1 + y2) / 2,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2
            })

    return simbolos


def contar_simbolos(simbolos):

    conteo = Counter()

    for simbolo in simbolos:
        conteo[simbolo["nombre"]] += 1

    return conteo


def visualizar_detecciones(imagen, simbolos):

    resultado = imagen.copy()

    if len(resultado.shape) == 2:
        resultado = cv2.cvtColor(
            resultado, cv2.COLOR_GRAY2BGR
        )

    for simbolo in simbolos:

        x1 = int(simbolo["x1"])
        y1 = int(simbolo["y1"])
        x2 = int(simbolo["x2"])
        y2 = int(simbolo["y2"])

        cv2.rectangle(
            resultado,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            1
        )

        cv2.putText(
            resultado,
            simbolo["nombre"],
            (x1, max(y1 - 5, 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.35,
            (0, 255, 0),
            1
        )

    cv2.imwrite("detecciones.png", resultado)
