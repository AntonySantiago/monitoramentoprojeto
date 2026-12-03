
from banco import conectar

conexao = conectar()
conexao.execute("DELETE FROM rostos")
conexao.execute("DELETE FROM pessoas")
conexao.commit()
conexao.close()

print("Cadastros e dados faciais apagados com sucesso!")
