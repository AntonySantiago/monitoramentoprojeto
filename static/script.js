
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
const knownLogList = document.getElementById("known-log-list");
const unknownLogList = document.getElementById("unknown-log-list");
const identifiedPeople = document.getElementById("identified-people");
const identifiedCount = document.getElementById("identified-count");

let ultimaListaEventos = "";
let ultimaListaPessoas = "";
let ultimaListaLogs = "";

let requisicoesEmAndamento = {
    status: false,
    pessoas: false,
    logs: false
};

function classeClassificacao(classificacao) {
    const valor = (classificacao || "").toLowerCase();
    if (valor.includes("não confiável")) return "untrusted";
    if (valor.includes("confiável")) return "trusted";
    return "unknown";
}

async function buscarJSON(url, opcoes = {}) {
    const resposta = await fetch(url, {
        cache: "no-store",
        ...opcoes
    });

    const dados = await resposta.json().catch(() => ({}));

    if (!resposta.ok) {
        throw new Error(dados.mensagem || "Não foi possível comunicar com o servidor.");
    }

    return dados;
}

function renderizarEventos(eventos) {
    const assinatura = JSON.stringify(eventos);

    if (assinatura === ultimaListaEventos) return;

    ultimaListaEventos = assinatura;
    eventList.replaceChildren();

    if (!eventos || !eventos.length) {
        eventList.innerHTML = '<p class="empty">Nenhum evento registrado.</p>';
        return;
    }

    eventos.forEach(evento => {
        const item = document.createElement("div");
        item.className = "event";

        const horario = document.createElement("div");
        horario.className = "event-time";
        horario.textContent = evento.horario || "";

        const mensagem = document.createElement("div");
        mensagem.textContent = evento.mensagem || "";

        item.append(horario, mensagem);
        eventList.appendChild(item);
    });
}

function renderizarIdentificacoes(lista) {
    const pessoas = Array.isArray(lista) ? lista : [];

    identifiedCount.textContent = `${pessoas.length} identificada(s)`;
    identifiedPeople.replaceChildren();

    if (!pessoas.length) {
        identifiedPeople.innerHTML = '<span class="recognition-empty">Nenhuma identificação confirmada neste momento.</span>';
        return;
    }

    pessoas.forEach(pessoa => {
        const nomeCompleto = pessoa.nome || "Desconhecido";
        const partes = nomeCompleto.split(" - ");
        const nome = partes[0];
        const classificacao = partes[1] || (nome === "Desconhecido" ? "desconhecido" : "não informada");

        const chip = document.createElement("div");
        chip.className = `recognition-chip ${classeClassificacao(classificacao)}`;

        const dot = document.createElement("span");
        dot.className = "recognition-dot";

        const texto = document.createElement("div");

        const nomeEl = document.createElement("div");
        nomeEl.className = "recognition-name";
        nomeEl.textContent = nome;

        const meta = document.createElement("small");
        meta.className = "recognition-meta";
        meta.textContent = `${classificacao} · ID ${pessoa.id ?? "-"}`;

        texto.append(nomeEl, meta);
        chip.append(dot, texto);
        identifiedPeople.appendChild(chip);
    });
}

async function atualizarPainel() {
    if (requisicoesEmAndamento.status) return;

    requisicoesEmAndamento.status = true;

    try {
        const dados = await buscarJSON("/api/status");

        monitorStatus.textContent = dados.monitoramento ? "ATIVO" : "PAUSADO";
        monitorStatus.style.color = dados.monitoramento ? "#36ce8b" : "#e5a34b";

        monitorDescription.textContent = dados.monitoramento
            ? "Monitoramento em execução"
            : "Aguardando inicialização";

        cameraStatus.textContent = dados.camera || "Indisponível";
        espStatus.textContent = dados.esp32 || "Não conectada";
        peopleCount.textContent = dados.pessoas ?? 0;

        startButton.disabled = !!dados.monitoramento;
        pauseButton.disabled = !dados.monitoramento;

        renderizarEventos(dados.eventos || []);
        renderizarIdentificacoes(dados.identificacoes || []);

    } catch (erro) {
        console.error("Erro ao atualizar painel:", erro);
    } finally {
        requisicoesEmAndamento.status = false;
    }
}

async function atualizarPessoas() {
    if (requisicoesEmAndamento.pessoas) return;

    requisicoesEmAndamento.pessoas = true;

    try {
        const pessoas = await buscarJSON("/api/pessoas");
        const assinatura = JSON.stringify(pessoas);

        if (assinatura === ultimaListaPessoas) return;

        ultimaListaPessoas = assinatura;
        peopleList.replaceChildren();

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
            classificacao.className = `class-${classeClassificacao(pessoa.classificacao)}`;
            classificacao.textContent = pessoa.classificacao;

            const capturas = document.createElement("small");
            capturas.textContent = `${pessoa.capturas} amostras faciais cadastradas`;

            info.append(nome, classificacao, capturas);

            const excluir = document.createElement("button");
            excluir.className = "button pause delete-button";
            excluir.textContent = "Excluir cadastro";
            excluir.addEventListener("click", () => excluirPessoa(pessoa.id, pessoa.nome));

            item.append(info, excluir);
            peopleList.appendChild(item);
        });

    } catch (erro) {
        console.error(erro);
        peopleList.innerHTML = '<p class="empty">Não foi possível carregar os cadastros.</p>';
    } finally {
        requisicoesEmAndamento.pessoas = false;
    }
}

function criarRegistroLog(log) {
    const item = document.createElement("div");
    item.className = "person-log-item";

    const top = document.createElement("div");
    top.className = "person-log-top";

    const nome = document.createElement("strong");
    nome.textContent = log.nome || "Desconhecido";

    const classificacao = document.createElement("span");
    classificacao.className = `log-${classeClassificacao(log.classificacao)}`;
    classificacao.textContent = log.classificacao || "desconhecido";

    const horario = document.createElement("small");
    horario.textContent = log.horario || "";

    const evento = document.createElement("p");
    evento.textContent = log.evento || "";

    top.append(nome, classificacao);

    const excluir = document.createElement("button");
    excluir.className = "button pause delete-button";
    excluir.textContent = "Excluir registro";
    excluir.addEventListener("click", () => excluirLog(log.id));

    item.append(top, evento, horario, excluir);

    return item;
}

async function atualizarLogsPessoas() {
    if (requisicoesEmAndamento.logs) return;

    requisicoesEmAndamento.logs = true;

    try {
        const logs = await buscarJSON("/api/logs_pessoas");

        const assinatura = JSON.stringify(logs);

        if (assinatura === ultimaListaLogs) return;

        ultimaListaLogs = assinatura;

        knownLogList.replaceChildren();
        unknownLogList.replaceChildren();

        const conhecidos = logs.filter(log => {
            const classificacao = (log.classificacao || "").toLowerCase();
            const nome = (log.nome || "").toLowerCase();

            return classificacao !== "desconhecido" && nome !== "desconhecido";
        });

        const desconhecidos = logs.filter(log => {
            const classificacao = (log.classificacao || "").toLowerCase();
            const nome = (log.nome || "").toLowerCase();

            return classificacao === "desconhecido" || nome === "desconhecido";
        });

        if (conhecidos.length === 0) {
            knownLogList.innerHTML = '<p class="empty">Nenhuma pessoa conhecida detectada.</p>';
        } else {
            conhecidos.forEach(log => {
                knownLogList.appendChild(criarRegistroLog(log));
            });
        }

        if (desconhecidos.length === 0) {
            unknownLogList.innerHTML = '<p class="empty">Nenhuma pessoa desconhecida detectada.</p>';
        } else {
            desconhecidos.forEach(log => {
                unknownLogList.appendChild(criarRegistroLog(log));
            });
        }

    } catch (erro) {
        console.error(erro);
        knownLogList.innerHTML = '<p class="empty">Não foi possível carregar o histórico.</p>';
        unknownLogList.innerHTML = '<p class="empty">Não foi possível carregar o histórico.</p>';
    } finally {
        requisicoesEmAndamento.logs = false;
    }
}

async function excluirLog(id) {
    if (!confirm("Deseja excluir este registro do histórico?")) return;

    try {
        await buscarJSON(`/api/logs_pessoas/${id}`, { method: "DELETE" });

        ultimaListaLogs = "";
        await atualizarLogsPessoas();

    } catch (erro) {
        alert(erro.message);
    }
}

async function excluirPessoa(id, nome) {
    if (!confirm(`Deseja excluir o cadastro de ${nome}? Os dados faciais serão apagados, mas os registros históricos serão mantidos.`)) return;

    try {
        await buscarJSON(`/api/pessoas/${id}`, { method: "DELETE" });

        ultimaListaPessoas = "";
        await atualizarPessoas();
        await atualizarPainel();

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
        const dados = await buscarJSON("/api/cadastrar", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ nome, classificacao })
        });

        registerFeedback.textContent = dados.mensagem;
        registerForm.reset();

        ultimaListaPessoas = "";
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
        await buscarJSON(`/api/${comando}`, { method: "POST" });
        await atualizarPainel();

    } catch (erro) {
        alert(erro.message);
        await atualizarPainel();
    }
}

startButton.addEventListener("click", () => enviarComando("iniciar"));
pauseButton.addEventListener("click", () => enviarComando("pausar"));

function atualizarRelogio() {
    const clock = document.getElementById("clock");

    if (clock) {
        clock.textContent = new Date().toLocaleString("pt-BR");
    }
}

atualizarPainel();
atualizarPessoas();
atualizarLogsPessoas();
atualizarRelogio();

setInterval(atualizarPainel, 1500);
setInterval(atualizarPessoas, 10000);
setInterval(atualizarLogsPessoas, 8000);
setInterval(atualizarRelogio, 1000);
