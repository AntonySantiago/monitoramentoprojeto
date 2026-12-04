
const monitorStatus = document.getElementById("monitor-status");
const monitorDescription = document.getElementById("monitor-description");
const cameraStatus = document.getElementById("camera-status");
const espStatus = document.getElementById("esp-status");
const peopleCount = document.getElementById("people-count");
const eventList = document.getElementById("event-list");
const startButton = document.getElementById("start-button");
const pauseButton = document.getElementById("pause-button");
const registerForm = document.getElementById("register-form");
const registerButton = document.getElementById("register-button");
const registerFeedback = document.getElementById("register-feedback");
const peopleList = document.getElementById("people-list");
const personLogList = document.getElementById("person-log-list");

async function atualizarPainel() {
    try {
        const resposta = await fetch("/api/status");
        if (!resposta.ok) throw new Error("Erro ao consultar o servidor.");
        const dados = await resposta.json();
        monitorStatus.textContent = dados.monitoramento ? "ATIVO" : "PAUSADO";
        monitorStatus.style.color = dados.monitoramento ? "#36ce8b" : "#e5a34b";
        monitorDescription.textContent = dados.monitoramento ? "Monitoramento em execução" : "Aguardando inicialização";
        cameraStatus.textContent = dados.camera;
        espStatus.textContent = dados.esp32;
        peopleCount.textContent = dados.pessoas;
        startButton.disabled = dados.monitoramento;
        pauseButton.disabled = !dados.monitoramento;
        eventList.innerHTML = "";

        if (!dados.eventos.length) {
            eventList.innerHTML = '<p class="empty">Nenhum evento registrado.</p>';
        } else {
            dados.eventos.forEach(evento => {
                const item = document.createElement("div");
                item.className = "event";
                const horario = document.createElement("div");
                horario.className = "event-time";
                horario.textContent = evento.horario;
                const mensagem = document.createElement("div");
                mensagem.textContent = evento.mensagem;
                item.append(horario, mensagem);
                eventList.appendChild(item);
            });
        }
    } catch (erro) {
        console.error("Erro ao atualizar painel:", erro);
    }
}

async function atualizarPessoas() {
    try {
        const resposta = await fetch("/api/pessoas");
        if (!resposta.ok) throw new Error("Erro ao carregar pessoas.");
        const pessoas = await resposta.json();
        peopleList.innerHTML = "";

        if (!pessoas.length) {
            peopleList.innerHTML = '<p class="empty">Nenhuma pessoa cadastrada.</p>';
            return;
        }

        pessoas.forEach(pessoa => {
            const item = document.createElement("div");
            item.className = "person-item";
            const info = document.createElement("div");
            info.className = "person-info";
            const nome = document.createElement("strong");
            nome.textContent = pessoa.nome;
            const classificacao = document.createElement("span");
            classificacao.textContent = pessoa.classificacao;
            const capturas = document.createElement("small");
            capturas.textContent = `${pessoa.capturas} capturas faciais`;
            info.append(nome, classificacao, capturas);

            const excluir = document.createElement("button");
            excluir.className = "button pause delete-button";
            excluir.textContent = "Excluir cadastro";
            excluir.addEventListener("click", () => excluirPessoa(pessoa.id, pessoa.nome));

            item.append(info, excluir);
            peopleList.appendChild(item);
        });
    } catch (erro) {
        peopleList.innerHTML = '<p class="empty">Não foi possível carregar os cadastros.</p>';
        console.error(erro);
    }
}

async function atualizarLogsPessoas() {
    try {
        const resposta = await fetch("/api/logs_pessoas");
        if (!resposta.ok) throw new Error("Erro ao carregar histórico de pessoas.");
        const logs = await resposta.json();
        personLogList.innerHTML = "";

        if (!logs.length) {
            personLogList.innerHTML = '<p class="empty">Nenhuma pessoa detectada ainda.</p>';
            return;
        }

        logs.forEach(log => {
            const item = document.createElement("div");
            item.className = "person-log-item";
            const top = document.createElement("div");
            top.className = "person-log-top";
            const nome = document.createElement("strong");
            nome.textContent = log.nome;
            const classificacao = document.createElement("span");
            classificacao.className = log.classificacao === "confiável" ? "log-trusted" : log.classificacao === "não confiável" ? "log-untrusted" : "log-unknown";
            classificacao.textContent = log.classificacao;
            const horario = document.createElement("small");
            horario.textContent = log.horario;
            const evento = document.createElement("p");
            evento.textContent = log.evento;
            top.append(nome, classificacao);

            const excluir = document.createElement("button");
            excluir.className = "button pause delete-button";
            excluir.textContent = "Excluir registro";
            excluir.addEventListener("click", () => excluirLog(log.id));

            item.append(top, evento, horario, excluir);
            personLogList.appendChild(item);
        });
    } catch (erro) {
        personLogList.innerHTML = '<p class="empty">Não foi possível carregar o histórico.</p>';
        console.error(erro);
    }
}

async function excluirLog(id) {
    if (!confirm("Deseja excluir este registro do histórico?")) return;
    try {
        const resposta = await fetch(`/api/logs_pessoas/${id}`, { method: "DELETE" });
        const dados = await resposta.json();
        if (!resposta.ok) throw new Error(dados.mensagem || "Não foi possível excluir o registro.");
        await atualizarLogsPessoas();
    } catch (erro) {
        alert(erro.message);
    }
}

async function excluirPessoa(id, nome) {
    if (!confirm(`Deseja excluir o cadastro de ${nome}? Os dados faciais serão apagados, mas os registros históricos serão mantidos.`)) return;
    try {
        const resposta = await fetch(`/api/pessoas/${id}`, { method: "DELETE" });
        const dados = await resposta.json();
        if (!resposta.ok) throw new Error(dados.mensagem || "Não foi possível excluir o cadastro.");
        await atualizarPessoas();
        await atualizarLogsPessoas();
    } catch (erro) {
        alert(erro.message);
    }
}

registerForm.addEventListener("submit", async evento => {
    evento.preventDefault();
    const nome = document.getElementById("new-person-name").value.trim();
    const classificacao = document.getElementById("new-person-class").value;

    if (nome.length < 2) {
        registerFeedback.textContent = "Digite um nome válido.";
        return;
    }

    registerButton.disabled = true;
    registerButton.textContent = "Capturando rosto...";
    registerFeedback.textContent = "Olhe para a câmera. O Sentinel está coletando as amostras faciais.";

    try {
        const resposta = await fetch("/api/cadastrar", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ nome, classificacao })
        });
        const dados = await resposta.json();
        if (!resposta.ok) throw new Error(dados.mensagem || "Não foi possível cadastrar.");
        registerFeedback.textContent = dados.mensagem;
        registerForm.reset();
        await atualizarPessoas();
        await atualizarPainel();
    } catch (erro) {
        registerFeedback.textContent = erro.message;
    } finally {
        registerButton.disabled = false;
        registerButton.textContent = "Cadastrar pessoa";
    }
});

async function enviarComando(comando) {
    startButton.disabled = true;
    pauseButton.disabled = true;
    try {
        const resposta = await fetch(`/api/${comando}`, { method: "POST" });
        if (!resposta.ok) throw new Error("Não foi possível executar o comando.");
        await atualizarPainel();
    } catch (erro) {
        alert("Erro ao comunicar com o servidor Python.");
        console.error(erro);
        await atualizarPainel();
    }
}

startButton.addEventListener("click", () => enviarComando("iniciar"));
pauseButton.addEventListener("click", () => enviarComando("pausar"));

function atualizarRelogio() {
    document.getElementById("clock").textContent = new Date().toLocaleString("pt-BR");
}

atualizarPainel();
atualizarPessoas();
atualizarLogsPessoas();
atualizarRelogio();

setInterval(atualizarPainel, 2000);
setInterval(atualizarPessoas, 5000);
setInterval(atualizarLogsPessoas, 3000);
setInterval(atualizarRelogio, 1000);
