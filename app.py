
from flask import Flask, render_template, jsonify
from datetime import datetime
from threading import Lock

app = Flask(__name__)

trava = Lock()

estado = {
    "monitoramento": False,
    "camera": "Não conectada",
    "esp32": "Não conectada",
    "pessoas": 0
}

eventos = []

def registrar_evento(mensagem):
    horario = datetime.now().strftime("%H:%M:%S")

    with trava:
        eventos.insert(0, {
            "horario": horario,
            "mensagem": mensagem
        })

        del eventos[50:]

@app.route("/")
def inicio():
    return render_template("index.html")

@app.route("/api/status")
def status():
    with trava:
        dados = estado.copy()
        dados["eventos"] = eventos.copy()

    return jsonify(dados)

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

    if precisa_registrar:
        registrar_evento("Monitoramento pausado")

    return jsonify({"sucesso": True})

if __name__ == "__main__":
    registrar_evento("Sistema iniciado")
    app.run(host="127.0.0.1", port=5000, debug=False)
