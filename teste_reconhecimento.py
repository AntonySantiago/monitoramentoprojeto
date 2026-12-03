
import cv2
from reconhecimento import detectar_rostos, extrair_caracteristicas

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("Não foi possível abrir a câmera!")
    exit()

print("Câmera iniciada! Pressione Q para sair.")

while True:
    sucesso, imagem = camera.read()

    if not sucesso:
        print("Erro ao capturar imagem!")
        break

    rostos = detectar_rostos(imagem)

    quantidade = 0

    if rostos is not None:
        quantidade = len(rostos)

        for rosto in rostos:
            x, y, largura, altura = map(int, rosto[:4])

            caracteristicas = extrair_caracteristicas(imagem, rosto)

            cv2.rectangle(
                imagem,
                (x, y),
                (x + largura, y + altura),
                (0, 255, 0),
                2
            )

            cv2.putText(
                imagem,
                "Rosto detectado",
                (x, max(y - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

            print("Vetor facial:", caracteristicas.shape)

    cv2.putText(
        imagem,
        f"Rostos: {quantidade}",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2
    )

    cv2.imshow("Teste de reconhecimento facial - Sentinel", imagem)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
