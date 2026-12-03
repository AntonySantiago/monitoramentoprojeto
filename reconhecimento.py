
import cv2
import numpy as np
import os

CAMINHO_YUNET = "modelos/face_detection_yunet_2023mar.onnx"
CAMINHO_SFACE = "modelos/face_recognition_sface_2021dec.onnx"

if not os.path.exists(CAMINHO_YUNET):
    raise FileNotFoundError("Modelo YuNet não encontrado!")

if not os.path.exists(CAMINHO_SFACE):
    raise FileNotFoundError("Modelo SFace não encontrado!")

detector = cv2.FaceDetectorYN.create(
    CAMINHO_YUNET,
    "",
    (640, 480),
    0.75,
    0.3,
    5000
)

reconhecedor = cv2.FaceRecognizerSF.create(
    CAMINHO_SFACE,
    ""
)

def detectar_rostos(imagem):
    altura, largura = imagem.shape[:2]
    detector.setInputSize((largura, altura))
    _, rostos = detector.detect(imagem)
    return rostos

def extrair_caracteristicas(imagem, rosto):
    rosto_alinhado = reconhecedor.alignCrop(imagem, rosto)
    caracteristicas = reconhecedor.feature(rosto_alinhado)
    return caracteristicas.flatten()

def comparar_rostos(embedding1, embedding2):
    embedding1 = np.asarray(embedding1, dtype=np.float32).reshape(1, -1)
    embedding2 = np.asarray(embedding2, dtype=np.float32).reshape(1, -1)

    similaridade = reconhecedor.match(
        embedding1,
        embedding2,
        cv2.FaceRecognizerSF_FR_COSINE
    )

    return float(similaridade)

print("Modelos YuNet e SFace carregados com sucesso!")
