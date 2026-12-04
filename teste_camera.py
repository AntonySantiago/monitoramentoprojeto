
import cv2

backends = [
    ("DirectShow", cv2.CAP_DSHOW),
    ("Media Foundation", cv2.CAP_MSMF),
    ("Automático", cv2.CAP_ANY)
]

camera_encontrada = False

for nome, backend in backends:
    for indice in range(5):
        print(f"\nTestando {nome} - câmera {indice}...")

        camera = cv2.VideoCapture(indice, backend)

        if camera.isOpened():
            sucesso, imagem = camera.read()

            if sucesso:
                print(f"SUCESSO! Backend: {nome} | Índice: {indice}")
                camera_encontrada = True

                while True:
                    sucesso, imagem = camera.read()

                    if not sucesso:
                        print("Falha ao capturar imagem.")
                        break

                    cv2.imshow("Teste da Webcam - Sentinel", imagem)

                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break

                camera.release()
                cv2.destroyAllWindows()
                exit()

        camera.release()

if not camera_encontrada:
    print("\nNenhuma câmera conseguiu capturar imagem.")
    print("Verifique a conexão USB e as permissões do Windows.")
