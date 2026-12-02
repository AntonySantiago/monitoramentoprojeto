
import cv2
import os

CAMINHO_MODELO = "modelos/face_detection_yunet_2023mar.onnx"

if not os.path.exists(CAMINHO_MODELO):
    print("Modelo YuNet não encontrado!")
    exit()

print("Carregando detector YuNet...")

detector = cv2.FaceDetectorYN.create(
    CAMINHO_MODELO,
    "",
    (640, 480),
    0.75,
    0.3,
    5000
)

print("Detector carregado!")

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("Erro ao abrir a câmera!")
    exit()

print("Detecção facial iniciada!")
print("Pressione Q para sair.")

while True:
    sucesso, imagem = camera.read()

    if not sucesso:
        print("Erro ao capturar imagem!")
        break

    altura, largura = imagem.shape[:2]

    detector.setInputSize((largura, altura))

    resultado, rostos = detector.detect(imagem)

    quantidade = 0

    if rostos is not None:
        for rosto in rostos:
            x, y, w, h = map(int, rosto[:4])
            confianca = float(rosto[14])

            cv2.rectangle(
                imagem,
                (x, y),
                (x + w, y + h),
                (0, 255, 0),
                2
            )

            cv2.putText(
                imagem,
                f"Rosto: {confianca:.0%}",
                (x, max(y - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

            quantidade += 1

    cv2.putText(
        imagem,
        f"Rostos: {quantidade}",
        (10, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2
    )

    cv2.imshow("Sentinel - YuNet", imagem)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
