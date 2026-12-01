
const monitorStatus = document.getElementById("monitor-status");
const monitorDescription = document.getElementById("monitor-description");
const cameraStatus = document.getElementById("camera-status");
const espStatus = document.getElementById("esp-status");
const peopleCount = document.getElementById("people-count");
const eventList = document.getElementById("event-list");
const startButton = document.getElementById("start-button");
const pauseButton = document.getElementById("pause-button");

async function atualizarPainel() {
    try {
        const resposta = await fetch("/api/status");

        if (!resposta.ok) {
            throw new Error("Erro ao consultar o servidor.");
        }

        const dados = await resposta.json();

        monitorStatus.textContent = dados.monitoramento ? "ATIVO" : "PAUSADO";

        monitorStatus.style.color = dados.monitoramento
            ? "#36ce8b"
            : "#e5a34b";

        monitorDescription.textContent = dados.monitoramento
            ? "Monitoramento em execução"
            : "Aguardando inicialização";

        cameraStatus.textContent = dados.camera;
        espStatus.textContent = dados.esp32;
        peopleCount.textContent = dados.pessoas;

        startButton.disabled = dados.monitoramento;
        pauseButton.disabled = !dados.monitoramento;

        eventList.innerHTML = "";

        if (dados.eventos.length === 0) {
            eventList.innerHTML = '<p class="empty">Nenhum evento registrado.</p>';
            return;
        }

        dados.eventos.forEach(evento => {
            const item = document.createElement("div");
            item.className = "event";

            const horario = document.createElement("div");
            horario.className = "event-time";
            horario.textContent = evento.horario;

            const mensagem = document.createElement("div");
            mensagem.textContent = evento.mensagem;

            item.appendChild(horario);
            item.appendChild(mensagem);

            eventList.appendChild(item);
        });

    } catch (erro) {
        console.error("Erro ao atualizar painel:", erro);
    }
}

async function enviarComando(comando) {
    startButton.disabled = true;
    pauseButton.disabled = true;

    try {
        const resposta = await fetch(`/api/${comando}`, {
            method: "POST"
        });

        if (!resposta.ok) {
            throw new Error("Não foi possível executar o comando.");
        }

        await atualizarPainel();

    } catch (erro) {
        alert("Erro ao comunicar com o servidor Python.");
        console.error(erro);
        await atualizarPainel();
    }
}

startButton.addEventListener("click", () => {
    enviarComando("iniciar");
});

pauseButton.addEventListener("click", () => {
    enviarComando("pausar");
});

function atualizarRelogio() {
    document.getElementById("clock").textContent =
        new Date().toLocaleString("pt-BR");
}

atualizarPainel();
atualizarRelogio();

setInterval(atualizarPainel, 2000);
setInterval(atualizarRelogio, 1000);
