from datetime import datetime
from firebase_config import db


def salvar_pessoa(pessoa_id, nome, classificacao):
    try:
        db.collection("pessoas").document(str(pessoa_id)).set({
            "pessoa_id": int(pessoa_id),
            "nome": nome,
            "classificacao": classificacao,
            "atualizado_em": datetime.now()
        }, merge=True)
        return True
    except Exception as erro:
        print(f"[FIREBASE] Erro ao salvar pessoa: {erro}")
        return False


def salvar_log(log_id, nome, classificacao, evento, pessoa_id=None):
    try:
        db.collection("historico").document(str(log_id)).set({
            "log_id": int(log_id),
            "pessoa_id": pessoa_id,
            "nome": nome,
            "classificacao": classificacao,
            "evento": evento,
            "horario": datetime.now()
        }, merge=True)
        return True
    except Exception as erro:
        print(f"[FIREBASE] Erro ao salvar histórico: {erro}")
        return False


def excluir_pessoa(pessoa_id):
    try:
        db.collection("pessoas").document(str(pessoa_id)).delete()
        return True
    except Exception as erro:
        print(f"[FIREBASE] Erro ao excluir pessoa: {erro}")
        return False


def excluir_log(log_id):
    try:
        db.collection("historico").document(str(log_id)).delete()
        return True
    except Exception as erro:
        print(f"[FIREBASE] Erro ao excluir histórico: {erro}")
        return False
