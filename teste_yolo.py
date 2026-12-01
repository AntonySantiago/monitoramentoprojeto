
from ultralytics import YOLO

print("Carregando modelo de inteligência artificial...")

modelo = YOLO("yolo11n.pt")

print("Modelo carregado com sucesso!")
print("Classes que o modelo consegue reconhecer:")

for classe in modelo.names:
    if modelo.names[classe] == "person":
        print(f"Classe encontrada: {modelo.names[classe]}")

print("Teste concluído!")
