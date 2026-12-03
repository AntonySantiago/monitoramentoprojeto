
import cv2
import time
import numpy as np

from reconhecimento import (
    detectar_rostos,
    extrair_caracteristicas,
    comparar_rostos
)

from banco import criar_tabelas, cadastrar_pessoa

DURACAO = 15
MAXIMO_CAPTURAS = 12
MINIMO_CAPTURAS = 5
INTERVALO_CAPTURA = 0.7

criar_tabelas()

nome = input("Nome da pessoa: ").strip()

if not nome:
    print("Nome inválido!")
    exit()

print("\nClassificação:")
print("1 - Confiável")
print("2 - Desconhecido")
print("3 - Não confiável")

opcao = input("Escolha: ")

classificacoes = {
    "1": "confiável",
    "2": "desconhecido",
    "3": "não confiável"
}

if opcao not in classificacoes:
    print("Classificação inválida!")
    exit()

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("Não foi possível abrir a câmera!")
    exit()

capturas = []
inicio = time.time()
ultima_captura = 0

print("\nCadastro automático iniciado!")
print("Olhe naturalmente para a câmera.")
print("Você pode virar o rosto se desejar.")
print("Pressione Q para cancelar.")

while True:
    sucesso, imagem = camera.read()

    if not sucesso:
        print("Erro ao capturar imagem!")
        break

    tempo_decorrido = time.time() - inicio
    tempo_restante = max(0, DURACAO - int(tempo_decorrido))

    rostos = detectar_rostos(imagem)

    mensagem = "Posicione seu rosto na camera"

    if rostos is not None and len(rostos) == 1:
        rosto = rostos[0]

        x, y, largura, altura = map(int, rosto[:4])
        confianca = float(rosto[14])

        cv2.rectangle(
            imagem,
            (x, y),
            (x + largura, y + altura),
            (0, 255, 0),
            2
        )

        if largura >= 80 and altura >= 80 and confianca >= 0.80:
            mensagem = "Rosto detectado - mantenha natural"

            if (
                time.time() - ultima_captura >= INTERVALO_CAPTURA
                and len(capturas) < MAXIMO_CAPTURAS
            ):
                regiao = imagem[
                    max(0, y):min(imagem.shape[0], y + altura),
                    max(0, x):min(imagem.shape[1], x + largura)
                ]

                if regiao.size > 0:
                    nitidez = cv2.Laplacian(
                        cv2.cvtColor(regiao, cv2.COLOR_BGR2GRAY),
                        cv2.CV_64F
                    ).var()

                    if nitidez >= 45:
                        caracteristicas = extrair_caracteristicas(
                            imagem,
                            rosto
                        )

                        duplicada = False

                        for captura in capturas:
                            similaridade = comparar_rostos(
                                caracteristicas,
                                captura
                            )

                            if similaridade >= 0.985:
                                duplicada = True
                                break

                        if not duplicada:
                            capturas.append(caracteristicas)
                            ultima_captura = time.time()
                            print(
                                f"Captura {len(capturas)}/{MAXIMO_CAPTURAS}"
                            )

        else:
            mensagem = "Aproxime-se e mantenha o rosto visivel"

    elif rostos is not None and len(rostos) > 1:
        mensagem = "Deixe apenas uma pessoa na camera"

    cv2.putText(
        imagem,
        mensagem,
        (15, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (0, 255, 0),
        2
    )

    cv2.putText(
        imagem,
        f"Capturas: {len(capturas)}/{MAXIMO_CAPTURAS}",
        (15, 65),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2
    )

    cv2.putText(
        imagem,
        f"Tempo restante: {tempo_restante}s",
        (15, 100),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2
    )

    cv2.imshow("Cadastro automatico Sentinel", imagem)

    tecla = cv2.waitKey(1) & 0xFF

    if tecla == ord("q"):
        print("Cadastro cancelado.")
        capturas = []
        break

    if tempo_decorrido >= DURACAO:
        break

camera.release()
cv2.destroyAllWindows()

if len(capturas) < MINIMO_CAPTURAS:
    print(
        f"Cadastro nao realizado. Foram obtidas apenas "
        f"{len(capturas)} capturas validas."
    )
    exit()

pessoa_id = cadastrar_pessoa(
    nome,
    classificacoes[opcao],
    capturas
)

print("\nCadastro concluido!")
print(f"Pessoa: {nome}")
print(f"ID: {pessoa_id}")
print(f"Capturas salvas: {len(capturas)}")
