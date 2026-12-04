
import cv2
import numpy as np
from collections import deque, Counter

from reconhecimento import (
    detectar_rostos,
    extrair_caracteristicas,
    comparar_rostos
)

from banco import criar_tabelas, listar_rostos

criar_tabelas()

cadastros = listar_rostos()

if not cadastros:
    print("Nenhuma pessoa cadastrada!")
    exit()

pessoas = {}

for cadastro in cadastros:
    pessoa_id = cadastro["id"]

    if pessoa_id not in pessoas:
        pessoas[pessoa_id] = {
            "nome": cadastro["nome"],
            "classificacao": cadastro["classificacao"],
            "capturas": []
        }

    vetor = np.frombuffer(
        cadastro["embedding"],
        dtype=np.float32
    )

    pessoas[pessoa_id]["capturas"].append(vetor)

print(f"{len(pessoas)} pessoa(s) carregada(s).")

for pessoa in pessoas.values():
    print(
        f"{pessoa['nome']}: "
        f"{len(pessoa['capturas'])} capturas"
    )

limite_similaridade = 0.363
TAMANHO_HISTORICO = 7
MINIMO_CONFIRMACOES = 4
DISTANCIA_MAXIMA = 120

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("Não foi possível abrir a câmera!")
    exit()

rastros = []
contador_quadros = 0

print("\nReconhecimento iniciado. Pressione Q para sair.")

while True:
    sucesso, imagem = camera.read()

    if not sucesso:
        break

    contador_quadros += 1
    rostos = detectar_rostos(imagem)
    rastros_usados = []

    if rostos is not None:
        for rosto in rostos:
            x, y, largura, altura = map(int, rosto[:4])

            if largura < 60 or altura < 60:
                continue

            caracteristicas = extrair_caracteristicas(
                imagem,
                rosto
            )

            melhores_resultados = []

            for pessoa_id, pessoa in pessoas.items():
                maior_similaridade = max(
                    comparar_rostos(
                        caracteristicas,
                        captura
                    )
                    for captura in pessoa["capturas"]
                )

                melhores_resultados.append((
                    maior_similaridade,
                    pessoa_id
                ))

            melhores_resultados.sort(
                reverse=True,
                key=lambda resultado: resultado[0]
            )

            maior_similaridade, pessoa_id = melhores_resultados[0]

            if maior_similaridade >= limite_similaridade:
                pessoa = pessoas[pessoa_id]
                identificacao = (
                    f"{pessoa['nome']} - "
                    f"{pessoa['classificacao']}"
                )
            else:
                identificacao = "Desconhecido"

            centro_x = x + largura // 2
            centro_y = y + altura // 2

            melhor_rastro = None
            menor_distancia = DISTANCIA_MAXIMA

            for rastro in rastros:
                if rastro in rastros_usados:
                    continue

                distancia = np.sqrt(
                    (centro_x - rastro["x"]) ** 2 +
                    (centro_y - rastro["y"]) ** 2
                )

                if distancia < menor_distancia:
                    menor_distancia = distancia
                    melhor_rastro = rastro

            if melhor_rastro is None:
                melhor_rastro = {
                    "x": centro_x,
                    "y": centro_y,
                    "historico": deque(maxlen=TAMANHO_HISTORICO),
                    "ultimo_quadro": contador_quadros
                }
                rastros.append(melhor_rastro)

            melhor_rastro["x"] = centro_x
            melhor_rastro["y"] = centro_y
            melhor_rastro["ultimo_quadro"] = contador_quadros
            melhor_rastro["historico"].append(identificacao)

            rastros_usados.append(melhor_rastro)

            contagem = Counter(melhor_rastro["historico"])
            identificacao_estavel, quantidade = contagem.most_common(1)[0]

            if quantidade >= MINIMO_CONFIRMACOES:
                texto = identificacao_estavel
            else:
                texto = "Analisando..."

            cor = (
                (0, 255, 0)
                if texto != "Desconhecido" and texto != "Analisando..."
                else (0, 165, 255)
            )

            cv2.rectangle(
                imagem,
                (x, y),
                (x + largura, y + altura),
                cor,
                2
            )

            cv2.putText(
                imagem,
                texto,
                (x, max(y - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                cor,
                2
            )

            cv2.putText(
                imagem,
                f"Similaridade: {maior_similaridade:.3f}",
                (x, y + altura + 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                cor,
                1
            )

    rastros = [
        rastro for rastro in rastros
        if contador_quadros - rastro["ultimo_quadro"] <= 10
    ]

    cv2.imshow(
        "Sentinel - Identificacao facial",
        imagem
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
