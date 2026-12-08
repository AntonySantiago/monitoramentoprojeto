
#include <Arduino.h>

const int PINO_PIR = 4;
const int PINO_SWITCH = 25;

const unsigned long TEMPO_AUSENCIA = 3000;
const unsigned long TEMPO_DEBOUNCE = 50;
const unsigned long TEMPO_ESTABILIZACAO = 10000;

bool presencaDetectada = false;
bool sentinelAtivo = false;
bool modoAutomatico = true;

bool leituraAnteriorSwitch = HIGH;
bool estadoEstavelSwitch = HIGH;

unsigned long ultimoDebounce = 0;
unsigned long ultimoMovimento = 0;
unsigned long inicioSistema = 0;

void enviarComando(const char* comando) {
    Serial.println(comando);
}

void ativarSentinel() {
    if (!sentinelAtivo) {
        sentinelAtivo = true;
        enviarComando("ATIVAR");
    }
}

void desativarSentinel() {
    if (sentinelAtivo) {
        sentinelAtivo = false;
        enviarComando("DESATIVAR");
    }
}

void setup() {
    Serial.begin(115200);

    pinMode(PINO_PIR, INPUT);
    pinMode(PINO_SWITCH, INPUT_PULLUP);

    inicioSistema = millis();

    enviarComando("SENTINEL_CONTROLADOR_INICIADO");
    enviarComando("MODO_AUTOMATICO");

    Serial.println("AGUARDANDO ESTABILIZACAO DO PIR");
}

void loop() {
    unsigned long agora = millis();

    int leituraSwitch = digitalRead(PINO_SWITCH);

    if (leituraSwitch != leituraAnteriorSwitch) {
        ultimoDebounce = agora;
        leituraAnteriorSwitch = leituraSwitch;
    }

    if (agora - ultimoDebounce >= TEMPO_DEBOUNCE) {
        if (leituraSwitch != estadoEstavelSwitch) {
            estadoEstavelSwitch = leituraSwitch;

            if (estadoEstavelSwitch == LOW) {
                modoAutomatico = !modoAutomatico;

                if (modoAutomatico) {
                    enviarComando("MODO_AUTOMATICO");

                    if (presencaDetectada) {
                        ativarSentinel();
                    }
                } else {
                    enviarComando("MODO_MANUAL_DESATIVADO");
                    desativarSentinel();
                }
            }
        }
    }

    if (agora - inicioSistema < TEMPO_ESTABILIZACAO) {
        delay(10);
        return;
    }

    int leituraPIR = digitalRead(PINO_PIR);

    if (leituraPIR == HIGH) {
        ultimoMovimento = agora;

        if (!presencaDetectada) {
            presencaDetectada = true;
            enviarComando("PRESENCA DETECTADA");
        }

        if (modoAutomatico) {
            ativarSentinel();
        }
    }

    if (presencaDetectada && leituraPIR == LOW) {
        if (agora - ultimoMovimento >= TEMPO_AUSENCIA) {
            presencaDetectada = false;
            enviarComando("SEM PRESENCA");

            if (modoAutomatico) {
                desativarSentinel();
            }
        }
    }

    delay(10);
}
