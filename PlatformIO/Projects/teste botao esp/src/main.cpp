
#include <Arduino.h>

const int PINO_PIR = 4;
const int PINO_SWITCH = 25;

const unsigned long TEMPO_AUSENCIA = 15000;
const unsigned long TEMPO_DEBOUNCE = 50;

bool sentinelAtivo = false;
bool modoAutomatico = true;

bool estadoAnteriorSwitch = HIGH;
bool ultimaLeituraSwitch = HIGH;

unsigned long tempoAusencia = 0;
unsigned long ultimoDebounce = 0;

void enviarComando(bool ativar) {
  sentinelAtivo = ativar;

  if (ativar) {
    Serial.println("ATIVAR");
  } else {
    Serial.println("DESATIVAR");
  }
}

void setup() {
  Serial.begin(115200);

  pinMode(PINO_PIR, INPUT);
  pinMode(PINO_SWITCH, INPUT_PULLUP);

  Serial.println("SENTINEL_CONTROLADOR_INICIADO");
  Serial.println("MODO_AUTOMATICO");
}

void loop() {
  unsigned long agora = millis();

  int presenca = digitalRead(PINO_PIR);
  int leituraSwitch = digitalRead(PINO_SWITCH);

  // Controle do switch
  if (leituraSwitch != ultimaLeituraSwitch) {
    ultimoDebounce = agora;
    ultimaLeituraSwitch = leituraSwitch;
  }

  if ((agora - ultimoDebounce) > TEMPO_DEBOUNCE) {
    if (leituraSwitch == LOW && estadoAnteriorSwitch == HIGH) {
      modoAutomatico = !modoAutomatico;

      if (!modoAutomatico) {
        enviarComando(false);
        Serial.println("MODO_MANUAL_DESATIVADO");
      } else {
        Serial.println("MODO_AUTOMATICO");
        tempoAusencia = 0;
      }
    }

    estadoAnteriorSwitch = leituraSwitch;
  }

  // Controle automático pelo PIR
  if (modoAutomatico) {

    if (presenca == HIGH) {
      tempoAusencia = 0;

      if (!sentinelAtivo) {
        enviarComando(true);
      }

    } else {

      if (sentinelAtivo) {

        if (tempoAusencia == 0) {
          tempoAusencia = agora;
        }

        if (agora - tempoAusencia >= TEMPO_AUSENCIA) {
          enviarComando(false);
          tempoAusencia = 0;
        }
      }
    }
  }

  delay(10);
}
