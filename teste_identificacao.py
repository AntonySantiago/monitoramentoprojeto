
import cv2
import numpy as np
from reconhecimento import detectar_rostos, extrair_caracteristicas, comparar_rostos
from banco import criar_tabelas, listar_rostos

criar_tabelas()

cadastros = listar_rostos()

if not cadastros:
    print("Nenhuma pessoa cadastrada!")
    exit()

print(f"{len(cadastros)} cadastro(s) carregado(s).")

limite_similaridade = 0.363

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("Não foi possível abrir a câmera!")
    exit()

print("Reconhecimento iniciado. Pressione Q para sair.")

while True:
    sucesso, imagem = camera.read()

    if not sucesso:
        break

    rostos = detectar_rostos(imagem)

    if rostos is not None:
        for rosto in rostos:
            x, y, largura, altura = map(int, rosto[:4])

            caracteristicas = extrair_caracteristicas(imagem, rosto)

            melhor_pessoa = None
            maior_similaridade = -1

            for cadastro in cadastros:
                vetor_salvo = np.frombuffer(
                    cadastro["embedding"],
                    dtype=np.float32
                )

                similaridade = comparar_rostos(
                    caracteristicas,
                    vetor_salvo
                )

                if similaridade > maior_similaridade:
                    maior_similaridade = similaridade
                    melhor_pessoa = cadastro

            if maior_similaridade >= limite_similaridade:
                nome = melhor_pessoa["nome"]
                classificacao = melhor_pessoa["classificacao"]
                texto = f"{nome} - {classificacao}"
            else:
                texto = "Desconhecido"

            cv2.rectangle(
                imagem,
                (x, y),
                (x + largura, y + altura),
                (0, 255, 0),
                2
            )

            cv2.putText(
                imagem,
                texto,
                (x, max(y - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 0),
                2
            )

            print(
                f"{texto} | Similaridade: {maior_similaridade:.3f}"
            )

    cv2.imshow("Sentinel - Identificacao facial", imagem)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
