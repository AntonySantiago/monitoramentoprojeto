
from flask import Flask, render_template, jsonify, Response, request
from datetime import datetime
import time
from threading import Lock, Thread
from queue import Queue, Full
from collections import deque, Counter
from ultralytics import YOLO
from reconhecimento import extrair_caracteristicas, comparar_rostos
from banco import (
    criar_tabelas,
    listar_rostos,
    listar_pessoas,
    cadastrar_pessoa,
    registrar_log_pessoa,
    listar_logs_pessoas,
    excluir_log_pessoa,
    excluir_pessoa
)
import cv2
import torch
import numpy as np
import os

# Comunicacao USB Serial com a ESP32
try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None

from firebase_service import (
    salvar_pessoa as firebase_salvar_pessoa,
    salvar_log as firebase_salvar_log,
    excluir_pessoa as firebase_excluir_pessoa,
    excluir_log as firebase_excluir_log
)

app = Flask(__name__)

torch.set_num_threads(3)

try:
    torch.set_num_interop_threads(1)
except RuntimeError:
    pass

cv2.setNumThreads(1)

trava = Lock()
trava_frame = Lock()
trava_detector = Lock()
trava_modelo = Lock()
trava_cadastros = Lock()

fila_firebase = Queue(maxsize=1000)

ultimo_frame = None

estado = {
    "monitoramento": False,
    "camera": "Aguardando conexão",
    "esp32": "Não conectada",
    "pessoas": 0,
    "rostos": 0,
    "rastreamentos": [],
    "identificacoes": [],
    "presenca": False,
    "modo_operacao": "Desconhecido"
}

eventos = []

LIMITE_SIMILARIDADE = 0.363
TAMANHO_HISTORICO = 7
MINIMO_CONFIRMACOES = 4
DISTANCIA_MAXIMA = 120


def trabalhador_firebase():
    while True:
        tarefa = fila_firebase.get()

        try:
            funcao, argumentos = tarefa
            resultado = funcao(*argumentos)

            if resultado is False:
                print("[FIREBASE] A operação não foi confirmada.")

        except Exception as erro:
            print(f"[FIREBASE] Erro na sincronização: {erro}")

        finally:
            fila_firebase.task_done()


def enviar_firebase(funcao, *argumentos):
    try:
        fila_firebase.put_nowait((funcao, argumentos))
        return True

    except Full:
        print("[FIREBASE] Fila cheia. Operação não enviada.")
        return False


Thread(
    target=trabalhador_firebase,
    daemon=True,
    name="FirebaseWorker"
).start()


def registrar_evento(mensagem):
    horario = datetime.now().strftime("%H:%M:%S")

    with trava:
        eventos.insert(0, {
            "horario": horario,
            "mensagem": mensagem
        })
        del eventos[50:]


def carregar_cadastros():
    criar_tabelas()
    registros = listar_rostos()
    novos_cadastros = {}

    for registro in registros:
        pessoa_id = registro["id"]

        if pessoa_id not in novos_cadastros:
            novos_cadastros[pessoa_id] = {
                "id": pessoa_id,
                "nome": registro["nome"],
                "classificacao": registro["classificacao"],
                "capturas": []
            }

        vetor = np.frombuffer(
            registro["embedding"],
            dtype=np.float32
        ).copy()

        novos_cadastros[pessoa_id]["capturas"].append(vetor)

    return novos_cadastros


def atualizar_cache_cadastros():
    global cadastros

    novos_cadastros = carregar_cadastros()

    with trava_cadastros:
        cadastros = novos_cadastros

    return len(novos_cadastros)


print("Preparando banco de dados...")
criar_tabelas()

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

print("Carregando cadastros faciais...")
cadastros = carregar_cadastros()
print(f"{len(cadastros)} pessoa(s) cadastrada(s)!")


@app.route("/")
def inicio():
    return render_template("index.html")


@app.route("/api/status")
def status():
    with trava:
        dados = estado.copy()
        dados["eventos"] = eventos.copy()

    return jsonify(dados)


@app.route("/api/atualizar_cadastros", methods=["POST"])
def atualizar_cadastros():
    quantidade = atualizar_cache_cadastros()

    registrar_evento(
        f"Cadastros faciais atualizados: {quantidade} pessoa(s)"
    )

    return jsonify({
        "sucesso": True,
        "pessoas": quantidade
    })


@app.route("/api/pessoas")
def api_pessoas():
    pessoas = listar_pessoas()

    return jsonify([
        {
            "id": pessoa["id"],
            "nome": pessoa["nome"],
            "classificacao": pessoa["classificacao"],
            "capturas": pessoa["quantidade_capturas"]
        }
        for pessoa in pessoas
    ])


@app.route("/api/logs_pessoas")
def api_logs_pessoas():
    logs = listar_logs_pessoas()

    return jsonify([
        {
            "id": log["id"],
            "pessoa_id": log["pessoa_id"],
            "nome": log["nome"],
            "classificacao": log["classificacao"],
            "evento": log["evento"],
            "horario": log["horario"]
        }
        for log in logs
    ])


@app.route("/api/logs_pessoas/<int:log_id>", methods=["DELETE"])
def api_excluir_log(log_id):
    excluido = excluir_log_pessoa(log_id)

    if not excluido:
        return jsonify({
            "sucesso": False,
            "mensagem": "Registro não encontrado."
        }), 404

    firebase_enfileirado = enviar_firebase(
        firebase_excluir_log,
        log_id
    )

    registrar_evento("Um registro do histórico foi excluído.")

    return jsonify({
        "sucesso": True,
        "mensagem": "Registro excluído com sucesso.",
        "firebase_enfileirado": firebase_enfileirado
    })


@app.route("/api/pessoas/<int:pessoa_id>", methods=["DELETE"])
def api_excluir_pessoa(pessoa_id):
    pessoa = next(
        (p for p in listar_pessoas() if p["id"] == pessoa_id),
        None
    )

    if pessoa is None:
        return jsonify({
            "sucesso": False,
            "mensagem": "Pessoa não encontrada."
        }), 404

    excluida = excluir_pessoa(pessoa_id)

    if not excluida:
        return jsonify({
            "sucesso": False,
            "mensagem": "Não foi possível excluir a pessoa."
        }), 500

    firebase_enfileirado = enviar_firebase(
        firebase_excluir_pessoa,
        pessoa_id
    )

    quantidade = atualizar_cache_cadastros()

    registrar_evento(
        f"Cadastro excluído: {pessoa['nome']}"
    )

    return jsonify({
        "sucesso": True,
        "mensagem": "Cadastro excluído com sucesso.",
        "pessoas": quantidade,
        "firebase_enfileirado": firebase_enfileirado
    })


@app.route("/api/cadastrar", methods=["POST"])
def api_cadastrar():
    dados = request.get_json(silent=True) or {}

    nome = str(dados.get("nome", "")).strip()
    classificacao = str(
        dados.get("classificacao", "desconhecido")
    ).strip().lower()

    if len(nome) < 2:
        return jsonify({
            "sucesso": False,
            "mensagem": "Informe um nome com pelo menos 2 caracteres."
        }), 400

    classificacoes_validas = [
        "confiável",
        "desconhecido",
        "não confiável"
    ]

    if classificacao not in classificacoes_validas:
        return jsonify({
            "sucesso": False,
            "mensagem": "Classificação inválida."
        }), 400

    if any(
        p["nome"].strip().casefold() == nome.casefold()
        for p in listar_pessoas()
    ):
        return jsonify({
            "sucesso": False,
            "mensagem": "Já existe uma pessoa cadastrada com esse nome."
        }), 409

    with trava_frame:
        quadro_disponivel = ultimo_frame is not None

    if not quadro_disponivel:
        return jsonify({
            "sucesso": False,
            "mensagem": "A câmera ainda não está disponível. Aguarde a imagem aparecer e tente novamente."
        }), 503

    capturas = []
    inicio_captura = time.monotonic()
    ultima_captura = 0

    while (
        len(capturas) < 12
        and time.monotonic() - inicio_captura < 12
    ):
        with trava_frame:
            imagem = (
                ultimo_frame.copy()
                if ultimo_frame is not None
                else None
            )

        if imagem is None:
            time.sleep(0.2)
            continue

        agora = time.monotonic()

        if agora - ultima_captura < 0.65:
            time.sleep(0.1)
            continue

        with trava_detector:
            detector_rosto.setInputSize(
                (imagem.shape[1], imagem.shape[0])
            )
            _, rostos_detectados = detector_rosto.detect(imagem)

        if rostos_detectados is None or len(rostos_detectados) == 0:
            time.sleep(0.15)
            continue

        rosto = max(
            rostos_detectados,
            key=lambda r: float(r[2] * r[3])
        )

        x, y, largura, altura = map(int, rosto[:4])
        confianca = float(rosto[14])

        if largura < 80 or altura < 80 or confianca < 0.80:
            time.sleep(0.15)
            continue

        x1 = max(0, x)
        y1 = max(0, y)
        x2 = min(imagem.shape[1], x + largura)
        y2 = min(imagem.shape[0], y + altura)

        recorte = imagem[y1:y2, x1:x2]

        if (
            recorte.size == 0
            or cv2.Laplacian(
                recorte,
                cv2.CV_64F
            ).var() < 45
        ):
            time.sleep(0.15)
            continue

        with trava_modelo:
            caracteristicas = extrair_caracteristicas(
                imagem,
                rosto
            )

        repetida = False

        for captura in capturas:
            with trava_modelo:
                similaridade = comparar_rostos(
                    caracteristicas,
                    captura
                )

            if similaridade >= 0.985:
                repetida = True
                break

        if not repetida:
            capturas.append(caracteristicas)
            ultima_captura = agora

        time.sleep(0.1)

    if len(capturas) < 3:
        return jsonify({
            "sucesso": False,
            "mensagem": (
                f"Consegui capturar apenas {len(capturas)} amostra(s). "
                "Tente novamente com o rosto bem iluminado e de frente para a câmera."
            )
        }), 400

    pessoa_id = cadastrar_pessoa(
        nome,
        classificacao,
        capturas
    )

    firebase_enfileirado = enviar_firebase(
        firebase_salvar_pessoa,
        pessoa_id,
        nome,
        classificacao
    )

    atualizar_cache_cadastros()

    registrar_evento(
        f"Nova pessoa cadastrada: {nome} ({classificacao})"
    )

    return jsonify({
        "sucesso": True,
        "mensagem": f"{nome} cadastrado(a) com {len(capturas)} capturas!",
        "id": pessoa_id,
        "capturas": len(capturas),
        "firebase": firebase_enfileirado,
        "firebase_enfileirado": firebase_enfileirado
    })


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
        estado["identificacoes"] = []

    if precisa_registrar:
        registrar_evento("Monitoramento pausado")

    return jsonify({"sucesso": True})


# ============================================================
# COMUNICACAO USB SERIAL COM A ESP32
# ============================================================


def processar_comando_esp32(comando):
    comando = comando.strip().upper()

    if comando == "ATIVAR":
        with trava:
            mudou = not estado["monitoramento"]
            estado["monitoramento"] = True

        if mudou:
            registrar_evento("Monitoramento iniciado pela ESP32")

    elif comando == "DESATIVAR":
        with trava:
            mudou = estado["monitoramento"]
            estado["monitoramento"] = False
            estado["pessoas"] = 0
            estado["rostos"] = 0
            estado["rastreamentos"] = []
            estado["identificacoes"] = []

        if mudou:
            registrar_evento("Monitoramento pausado pela ESP32")

    elif comando == "PRESENCA DETECTADA":
        with trava:
            mudou = not estado["presenca"]
            estado["presenca"] = True

        if mudou:
            registrar_evento("Sensor PIR: presença detectada")

    elif comando == "SEM PRESENCA":
        with trava:
            mudou = estado["presenca"]
            estado["presenca"] = False

        if mudou:
            registrar_evento("Sensor PIR: sem presença")

    elif comando == "MODO_AUTOMATICO":
        with trava:
            estado["modo_operacao"] = "Automático"

        registrar_evento("ESP32: modo automático ativado")

    elif comando == "MODO_MANUAL_DESATIVADO":
        with trava:
            estado["modo_operacao"] = "Manual"

        registrar_evento("ESP32: modo manual ativado")

    elif comando == "SENTINEL_CONTROLADOR_INICIADO":
        registrar_evento("Controlador ESP32 iniciado")

    else:
        print(f"[ESP32] Comando não reconhecido: {comando}")



def porta_parece_esp32(porta):
    """Identifica a ESP32 conectada na porta COM4."""
    return porta.device.upper() == "COM4"


def comunicacao_esp32():
    """Procura a ESP32 e recebe seus comandos sem bloquear o Flask."""
    if serial is None:
        print("[ESP32] pyserial não instalado. Execute: pip install pyserial")
        with trava:
            estado["esp32"] = "Biblioteca pyserial ausente"
        return

    while True:
        conexao = None
        porta_conectada = None

        try:
            portas = serial.tools.list_ports.comports()
            porta_esp32 = next(
                (porta for porta in portas if porta_parece_esp32(porta)),
                None
            )

            if porta_esp32 is None:
                with trava:
                    estado["esp32"] = "Não conectada"
                time.sleep(2)
                continue

            porta_conectada = porta_esp32.device
            print(f"[ESP32] Tentando conectar em {porta_conectada}...")

            conexao = serial.Serial(
                port=porta_conectada,
                baudrate=115200,
                timeout=1,
                write_timeout=1
            )

            time.sleep(2)
            conexao.reset_input_buffer()

            with trava:
                estado["esp32"] = "Conectada"

            registrar_evento(f"ESP32 conectada na porta {porta_conectada}")
            print(f"[ESP32] Conectada em {porta_conectada}")

            while conexao.is_open:
                linha = conexao.readline()

                if not linha:
                    continue

                mensagem = linha.decode("utf-8", errors="ignore").strip()

                if mensagem:
                    print(f"[ESP32] {mensagem}")

                    processar_comando_esp32(mensagem)

                    with trava:
                        print(
                            "[DEBUG] Estado do monitoramento:",
                            estado["monitoramento"]
                        )

        except (serial.SerialException, OSError) as erro:
            print(f"[ESP32] Erro na comunicação: {erro}")

        except Exception as erro:
            print(f"[ESP32] Erro inesperado: {erro}")

        finally:
            if conexao is not None:
                try:
                    if conexao.is_open:
                        conexao.close()
                except Exception:
                    pass

            with trava:
                estava_conectada = estado["esp32"] == "Conectada"
                estado["esp32"] = "Não conectada"

            if estava_conectada:
                registrar_evento("ESP32 desconectada")
                print("[ESP32] Desconectada")

        time.sleep(2)

def reconhecer_rosto(caracteristicas):
    melhor_pessoa = None
    maior_similaridade = -1

    with trava_cadastros:
        cadastros_atual = cadastros.copy()

    for pessoa_id, pessoa in cadastros_atual.items():
        for captura in pessoa["capturas"]:
            with trava_modelo:
                similaridade = comparar_rostos(
                    caracteristicas,
                    captura
                )

            if similaridade > maior_similaridade:
                maior_similaridade = similaridade
                melhor_pessoa = pessoa

    if (
        melhor_pessoa is not None
        and maior_similaridade >= LIMITE_SIMILARIDADE
    ):
        identificacao = (
            f"{melhor_pessoa['nome']} - "
            f"{melhor_pessoa['classificacao']}"
        )

        return identificacao, maior_similaridade, melhor_pessoa

    return "Desconhecido", maior_similaridade, None


def gerar_imagem():
    global ultimo_frame

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not camera.isOpened():
        with trava_frame:
            ultimo_frame = None

        with trava:
            estado["camera"] = "Não conectada"

        return

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    detector_rosto.setInputSize((640, 480))

    rastros_rosto = {}
    proximo_id_rosto = 1
    contador_quadros = 0

    with trava:
        estado["camera"] = "Conectada"

    try:
        while True:
            sucesso, imagem = camera.read()

            if not sucesso:
                break

            with trava_frame:
                ultimo_frame = imagem.copy()

            contador_quadros += 1

            with trava:
                monitorando = estado["monitoramento"]

            if monitorando:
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

                with trava_detector:
                    detector_rosto.setInputSize(
                        (imagem.shape[1], imagem.shape[0])
                    )
                    _, rostos_detectados = detector_rosto.detect(imagem)

                quantidade_rostos = 0
                identificacoes = []
                rastros_usados = []

                if rostos_detectados is not None:
                    for rosto in rostos_detectados:
                        x, y, largura, altura = map(int, rosto[:4])

                        quantidade_rostos += 1

                        if largura < 60 or altura < 60:
                            continue

                        with trava_modelo:
                            caracteristicas = extrair_caracteristicas(
                                imagem,
                                rosto
                            )

                        identificacao, similaridade, pessoa_match = (
                            reconhecer_rosto(caracteristicas)
                        )

                        centro_x = x + largura // 2
                        centro_y = y + altura // 2

                        melhor_rastro = None
                        menor_distancia = DISTANCIA_MAXIMA

                        for rastro_id, rastro in rastros_rosto.items():
                            if rastro_id in rastros_usados:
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
                                "id": proximo_id_rosto,
                                "x": centro_x,
                                "y": centro_y,
                                "historico": deque(
                                    maxlen=TAMANHO_HISTORICO
                                ),
                                "ultimo_quadro": contador_quadros,
                                "identificacao": None
                            }

                            rastros_rosto[proximo_id_rosto] = melhor_rastro
                            proximo_id_rosto += 1

                        rastro_id = melhor_rastro["id"]

                        melhor_rastro["x"] = centro_x
                        melhor_rastro["y"] = centro_y
                        melhor_rastro["ultimo_quadro"] = contador_quadros

                        melhor_rastro["historico"].append(identificacao)

                        rastros_usados.append(rastro_id)

                        contagem = Counter(
                            melhor_rastro["historico"]
                        )

                        identificacao_estavel, quantidade = (
                            contagem.most_common(1)[0]
                        )

                        if quantidade >= MINIMO_CONFIRMACOES:
                            texto = identificacao_estavel
                        else:
                            texto = "Analisando..."

                        identificacao_anterior = (
                            melhor_rastro["identificacao"]
                        )

                        if (
                            texto != "Analisando..."
                            and texto != identificacao_anterior
                        ):
                            if texto == "Desconhecido":
                                log_id = registrar_log_pessoa(
                                    None,
                                    "Desconhecido",
                                    "desconhecido",
                                    "Pessoa sem cadastro detectada"
                                )

                                enviar_firebase(
                                    firebase_salvar_log,
                                    log_id,
                                    "Desconhecido",
                                    "desconhecido",
                                    "Pessoa sem cadastro detectada",
                                    None
                                )

                                registrar_evento(
                                    "Pessoa desconhecida detectada"
                                )

                            elif (
                                pessoa_match is not None
                                and texto == identificacao
                            ):
                                log_id = registrar_log_pessoa(
                                    pessoa_match["id"],
                                    pessoa_match["nome"],
                                    pessoa_match["classificacao"],
                                    "Pessoa cadastrada detectada"
                                )

                                enviar_firebase(
                                    firebase_salvar_log,
                                    log_id,
                                    pessoa_match["nome"],
                                    pessoa_match["classificacao"],
                                    "Pessoa cadastrada detectada",
                                    pessoa_match["id"]
                                )

                                registrar_evento(
                                    f"Rosto identificado: {texto}"
                                )

                            melhor_rastro["identificacao"] = texto

                        if texto != "Analisando...":
                            identificacoes.append({
                                "id": rastro_id,
                                "nome": texto,
                                "similaridade": round(
                                    similaridade,
                                    3
                                )
                            })

                        if texto == "Desconhecido":
                            cor = (0, 165, 255)
                        elif texto == "Analisando...":
                            cor = (0, 255, 255)
                        elif "não confiável" in texto:
                            cor = (0, 0, 255)
                        else:
                            cor = (0, 255, 0)

                        cv2.rectangle(
                            imagem_exibicao,
                            (x, y),
                            (x + largura, y + altura),
                            cor,
                            2
                        )

                        cv2.putText(
                            imagem_exibicao,
                            texto,
                            (x, max(y - 10, 20)),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            cor,
                            2
                        )

                        cv2.putText(
                            imagem_exibicao,
                            f"Similaridade: {similaridade:.3f}",
                            (x, y + altura + 18),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.4,
                            cor,
                            1
                        )

                rastros_rosto = {
                    rastro_id: rastro
                    for rastro_id, rastro in rastros_rosto.items()
                    if contador_quadros - rastro["ultimo_quadro"] <= 10
                }

                with trava:
                    estado["pessoas"] = quantidade_pessoas
                    estado["rostos"] = quantidade_rostos
                    estado["rastreamentos"] = ids
                    estado["identificacoes"] = identificacoes

                imagem = imagem_exibicao

            else:
                rastros_rosto.clear()

                with trava:
                    estado["pessoas"] = 0
                    estado["rostos"] = 0
                    estado["rastreamentos"] = []
                    estado["identificacoes"] = []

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

        with trava_frame:
            ultimo_frame = None

        with trava:
            estado["camera"] = "Não conectada"
            estado["pessoas"] = 0
            estado["rostos"] = 0
            estado["rastreamentos"] = []
            estado["identificacoes"] = []


@app.route("/video_feed")
def video_feed():
    return Response(
        gerar_imagem(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


if __name__ == "__main__":
    registrar_evento("Sistema Sentinel iniciado")

    Thread(
        target=comunicacao_esp32,
        daemon=True,
        name="ESP32Worker"
    ).start()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        threaded=True
    )
