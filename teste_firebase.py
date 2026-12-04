from firebase_config import db

db.collection("teste").document("conexao").set({
    "status": "Conectado ao Sentinel"
})

print("Firebase conectado com sucesso!")