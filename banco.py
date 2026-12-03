
import sqlite3
import os
import numpy as np

PASTA_BANCO = "banco"
CAMINHO_BANCO = os.path.join(PASTA_BANCO, "sentinel.db")

def conectar():
    os.makedirs(PASTA_BANCO, exist_ok=True)
    conexao = sqlite3.connect(CAMINHO_BANCO)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao

def criar_tabelas():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pessoas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            classificacao TEXT NOT NULL DEFAULT 'desconhecido',
            criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rostos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pessoa_id INTEGER NOT NULL,
            embedding BLOB NOT NULL,
            criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (pessoa_id) REFERENCES pessoas(id)
            ON DELETE CASCADE
        )
    """)

    conexao.commit()
    conexao.close()

def cadastrar_pessoa(nome, classificacao, caracteristicas):
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(
        "INSERT INTO pessoas (nome, classificacao) VALUES (?, ?)",
        (nome, classificacao)
    )

    pessoa_id = cursor.lastrowid

    for vetor in caracteristicas:
        vetor = np.asarray(vetor, dtype=np.float32)

        cursor.execute(
            "INSERT INTO rostos (pessoa_id, embedding) VALUES (?, ?)",
            (pessoa_id, vetor.tobytes())
        )

    conexao.commit()
    conexao.close()

    return pessoa_id

def listar_pessoas():
    conexao = conectar()
    pessoas = conexao.execute(
        "SELECT id, nome, classificacao, criado_em FROM pessoas ORDER BY nome"
    ).fetchall()
    conexao.close()
    return pessoas

def listar_rostos():
    conexao = conectar()

    rostos = conexao.execute("""
        SELECT
            pessoas.id,
            pessoas.nome,
            pessoas.classificacao,
            rostos.embedding
        FROM pessoas
        INNER JOIN rostos ON pessoas.id = rostos.pessoa_id
    """).fetchall()

    conexao.close()
    return rostos

if __name__ == "__main__":
    criar_tabelas()
    print("Banco de dados Sentinel preparado!")
