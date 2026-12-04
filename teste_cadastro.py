
import cv2
import time
import numpy as np

from reconhecimento import (
    detectar_rostos,
    extrair_caracteristicas,
    comparar_rostos
)

from banco import (
    criar_tabelas,
    cadastrar_pessoa,
    adicionar_capturas,
    listar_pessoas,
    listar_rostos
)

DURACAO = 15
MAXIMO_TOTAL = 12
MINIMO_INICIAL = 3
INTERVALO_CAPTURA = 0.7
LIMITE_DUPLICADA = 0.985

def capturar_rostos(maximo, capturas_existentes):
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not camera.isOpened():
        print("Não foi possível abrir a câmera!")
        return None

    capturas = []
    inicio = time.time()
    ultima_captura = 0

    print("\nCaptura automática iniciada!")
    print("Olhe naturalmente para a câmera.")
    print("Não é obrigatório virar o rosto.")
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
                    and len(capturas) < maximo
                ):
                    regiao = imagem[
                        max(0, y):min(imagem.shape[0], y + altura),
                        max(0, x):min(imagem.shape[1], x + largura)
                    ]

                    if regiao.size > 0:
                        cinza = cv2.cvtColor(
                            regiao,
                            cv2.COLOR_BGR2GRAY
                        )

                        nitidez = cv2.Laplacian(
                            cinza,
                            cv2.CV_64F
                        ).var()

                        if nitidez >= 45:
                            caracteristicas = extrair_caracteristicas(
                                imagem,
                                rosto
                            )

                            duplicada = False

                            for anterior in capturas_existentes + capturas:
                                similaridade = comparar_rostos(
                                    caracteristicas,
                                    anterior
                                )

                                if similaridade >= LIMITE_DUPLICADA:
                                    duplicada = True
                                    break

                            if not duplicada:
                                capturas.append(caracteristicas)
                                ultima_captura = time.time()

                                print(
                                    f"Nova captura: "
                                    f"{len(capturas)}/{maximo}"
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
            f"Novas capturas: {len(capturas)}/{maximo}",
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

        cv2.imshow("Cadastro Sentinel", imagem)

        tecla = cv2.waitKey(1) & 0xFF

        if tecla == ord("q"):
            print("Sessão cancelada.")
            capturas = []
            break

        if len(capturas) >= maximo:
            break

        if tempo_decorrido >= DURACAO:
            break

    camera.release()
    cv2.destroyAllWindows()

    return capturas

def obter_capturas_pessoa(pessoa_id):
    capturas = []

    for rosto in listar_rostos():
        if rosto["id"] == pessoa_id:
            vetor = np.frombuffer(
                rosto["embedding"],
                dtype=np.float32
            )
            capturas.append(vetor)

    return capturas

def complementar_cadastro(pessoa_id, nome, total_atual):
    while total_atual < MAXIMO_TOTAL:
        print(f"\nPessoa: {nome}")
        print(f"Capturas atuais: {total_atual}/{MAXIMO_TOTAL}")
        print(f"Vagas restantes: {MAXIMO_TOTAL - total_atual}")

        resposta = input(
            "Deseja adicionar mais capturas agora? (s/n): "
        ).strip().lower()

        if resposta != "s":
            break

        existentes = obter_capturas_pessoa(pessoa_id)
        vagas = MAXIMO_TOTAL - total_atual

        novas = capturar_rostos(vagas, existentes)

        if novas is None or len(novas) == 0:
            print("Nenhuma nova captura foi obtida.")
            break

        quantidade = adicionar_capturas(pessoa_id, novas)
        total_atual += quantidade

        print(f"\n{quantidade} capturas adicionadas!")
        print(f"Total armazenado: {total_atual}/{MAXIMO_TOTAL}")

    if total_atual >= MAXIMO_TOTAL:
        print("\nLimite de 12 capturas atingido!")

criar_tabelas()

print("\n===== SENTINEL - CADASTRO FACIAL =====")
print("1 - Cadastrar nova pessoa")
print("2 - Complementar cadastro existente")

opcao = input("\nEscolha: ").strip()

if opcao == "1":
    nome = input("\nNome da pessoa: ").strip()

    if not nome:
        print("Nome inválido!")
        exit()

    pessoas = listar_pessoas()

    if any(p["nome"].strip().lower() == nome.lower() for p in pessoas):
        print("Essa pessoa já está cadastrada!")
        print("Use a opção 2 para adicionar capturas.")
        exit()

    print("\nClassificação:")
    print("1 - Confiável")
    print("2 - Desconhecido")
    print("3 - Não confiável")

    escolha = input("Escolha: ").strip()

    classificacoes = {
        "1": "confiável",
        "2": "desconhecido",
        "3": "não confiável"
    }

    if escolha not in classificacoes:
        print("Classificação inválida!")
        exit()

    capturas = capturar_rostos(MAXIMO_TOTAL, [])

    if capturas is None or len(capturas) < MINIMO_INICIAL:
        print("\nCadastro não realizado.")
        print("São necessárias pelo menos 3 capturas.")
        exit()

    pessoa_id = cadastrar_pessoa(
        nome,
        classificacoes[escolha],
        capturas
    )

    print("\nCadastro inicial concluído!")
    print(f"Pessoa: {nome}")
    print(f"ID: {pessoa_id}")
    print(f"Capturas: {len(capturas)}/{MAXIMO_TOTAL}")

    complementar_cadastro(
        pessoa_id,
        nome,
        len(capturas)
    )

elif opcao == "2":
    pessoas = listar_pessoas()

    if not pessoas:
        print("Não existem pessoas cadastradas!")
        exit()

    print("\n===== PESSOAS CADASTRADAS =====")

    for pessoa in pessoas:
        print(
            f"ID: {pessoa['id']} | "
            f"Nome: {pessoa['nome']} | "
            f"Capturas: {pessoa['quantidade_capturas']}/{MAXIMO_TOTAL}"
        )

    try:
        pessoa_id = int(input("\nDigite o ID da pessoa: "))
    except ValueError:
        print("ID inválido!")
        exit()

    pessoa = next(
        (p for p in pessoas if p["id"] == pessoa_id),
        None
    )

    if pessoa is None:
        print("Pessoa não encontrada!")
        exit()

    total_atual = pessoa["quantidade_capturas"]

    if total_atual >= MAXIMO_TOTAL:
        print("Essa pessoa já possui 12 capturas!")
        exit()

    complementar_cadastro(
        pessoa_id,
        pessoa["nome"],
        total_atual
    )

else:
    print("Opção inválida!")

print("\nProcesso finalizado!")
