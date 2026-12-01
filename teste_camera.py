
import cv2

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("ERRO: Não foi possível acessar a webcam.")
    exit()

print("Webcam conectada com sucesso!")
print("Pressione Q para fechar a janela.")

while True:
    sucesso, imagem = camera.read()

    if not sucesso:
        print("Erro ao capturar imagem.")
        break

    cv2.imshow("Teste da Webcam - Sentinel", imagem)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
