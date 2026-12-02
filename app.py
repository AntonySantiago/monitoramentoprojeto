
from flask import Flask, render_template, jsonify, Response
from datetime import datetime
from threading import Lock
from ultralytics import YOLO
import cv2
import torch
import os

app = Flask(__name__)

# Otimização do processamento pela CPU
torch.set_num_threads(3)

try:
    torch.set_num_interop_threads(1)
except RuntimeError:
    pass

cv2.setNumThreads(1)

trava = Lock()

estado = {
    "monitoramento": False,
    "camera": "Aguardando conexão",
    "esp32": "Não conectada",
    "pessoas": 0,
    "rostos": 0,
    "rastreamentos": []
}

eventos = []

print("Carregando modelo YOLO...")
modelo = YOLO("yolo11n.pt")
print("Modelo YOLO carregado!")

CAMINHO_YUNET = "modelos/face_detection_yunet_2023mar.onnx"

if not os.path.exists(CAMINHO_YUNET):
    raise FileNotFoundError("Modelo YuNet não encontrado!")

print("Carregando detector facial YuNet...")

detector_rosto = cv2.FaceDetectorYN.create(
    CAMINHO_YUNET,
    "",
    (640, 480),
    0.75,
    0.3,
    5000
)

print("Detector YuNet carregado!")

def registrar_evento(mensagem):
    horario = datetime.now().strftime("%H:%M:%S")

    with trava:
        eventos.insert(0, {
            "horario": horario,
            "mensagem": mensagem
        })
        del eventos[50:]

@app.route("/")
def inicio():
    return render_template("index.html")

@app.route("/api/status")
def status():
    with trava:
        dados = estado.copy()
        dados["eventos"] = eventos.copy()

    return jsonify(dados)

@app.route("/api/iniciar", methods=["POST"])
def iniciar():
    with trava:
        precisa_registrar = not estado["monitoramento"]
        estado["monitoramento"] = True

    if precisa_registrar:
        registrar_evento("Monitoramento iniciado")

    return jsonify({"sucesso": True})

@app.route("/api/pausar", methods=["POST"])
def pausar():
    with trava:
        precisa_registrar = estado["monitoramento"]
        estado["monitoramento"] = False
        estado["pessoas"] = 0
        estado["rostos"] = 0
        estado["rastreamentos"] = []

    if precisa_registrar:
        registrar_evento("Monitoramento pausado")

    return jsonify({"sucesso": True})

def gerar_imagem():
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not camera.isOpened():
        with trava:
            estado["camera"] = "Não conectada"
        return

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    # Configura o tamanho do YuNet uma única vez
    detector_rosto.setInputSize((640, 480))

    with trava:
        estado["camera"] = "Conectada"

    try:
        while True:
            sucesso, imagem = camera.read()

            if not sucesso:
                break

            with trava:
                monitorando = estado["monitoramento"]

            if monitorando:
                # Detecção e rastreamento de pessoas
                resultado = modelo.track(
                    imagem,
                    persist=True,
                    tracker="bytetrack.yaml",
                    imgsz=416,
                    conf=0.40,
                    classes=[0],
                    verbose=False,
                    device="cpu"
                )[0]

                quantidade_pessoas = len(resultado.boxes)

                ids = []

                if resultado.boxes.id is not None:
                    ids = resultado.boxes.id.int().cpu().tolist()

                imagem_exibicao = resultado.plot()

                # Detecção de rostos
                _, rostos_detectados = detector_rosto.detect(imagem)

                quantidade_rostos = 0

                if rostos_detectados is not None:
                    for rosto in rostos_detectados:
                        x, y, w, h = map(int, rosto[:4])
                        confianca = float(rosto[14])

                        cv2.rectangle(
                            imagem_exibicao,
                            (x, y),
                            (x + w, y + h),
                            (0, 255, 0),
                            2
                        )

                        cv2.putText(
                            imagem_exibicao,
                            f"Rosto: {confianca:.0%}",
                            (x, max(y - 10, 20)),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            (0, 255, 0),
                            2
                        )

                        quantidade_rostos += 1

                with trava:
                    estado["pessoas"] = quantidade_pessoas
                    estado["rostos"] = quantidade_rostos
                    estado["rastreamentos"] = ids

                imagem = imagem_exibicao

            else:
                with trava:
                    estado["pessoas"] = 0
                    estado["rostos"] = 0
                    estado["rastreamentos"] = []

            sucesso, buffer = cv2.imencode(
                ".jpg",
                imagem,
                [cv2.IMWRITE_JPEG_QUALITY, 75]
            )

            if not sucesso:
                continue

            quadro = buffer.tobytes()

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" +
                quadro +
                b"\r\n"
            )

    finally:
        camera.release()

        with trava:
            estado["camera"] = "Não conectada"
            estado["pessoas"] = 0
            estado["rostos"] = 0
            estado["rastreamentos"] = []

@app.route("/video_feed")
def video_feed():
    return Response(
        gerar_imagem(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

if __name__ == "__main__":
    registrar_evento("Sistema Sentinel iniciado")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        threaded=True
    )
