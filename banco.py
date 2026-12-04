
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

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS logs_pessoas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pessoa_id INTEGER,
            nome TEXT NOT NULL,
            classificacao TEXT NOT NULL DEFAULT 'desconhecido',
            evento TEXT NOT NULL,
            horario TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (pessoa_id) REFERENCES pessoas(id)
            ON DELETE SET NULL
        )
    """)

    conexao.commit()
    conexao.close()

def cadastrar_pessoa(nome, classificacao, caracteristicas):
    conexao = conectar()
    cursor = conexao.cursor()

    try:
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
        return pessoa_id
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()

def adicionar_capturas(pessoa_id, caracteristicas):
    conexao = conectar()
    cursor = conexao.cursor()

    try:
        pessoa = cursor.execute(
            "SELECT id FROM pessoas WHERE id = ?",
            (pessoa_id,)
        ).fetchone()

        if pessoa is None:
            raise ValueError("Pessoa não encontrada!")

        for vetor in caracteristicas:
            vetor = np.asarray(vetor, dtype=np.float32)
            cursor.execute(
                "INSERT INTO rostos (pessoa_id, embedding) VALUES (?, ?)",
                (pessoa_id, vetor.tobytes())
            )

        conexao.commit()
        return len(caracteristicas)
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()

def listar_pessoas():
    conexao = conectar()

    pessoas = conexao.execute("""
        SELECT
            pessoas.id,
            pessoas.nome,
            pessoas.classificacao,
            pessoas.criado_em,
            COUNT(rostos.id) AS quantidade_capturas,
            COUNT(rostos.id) AS capturas
        FROM pessoas
        LEFT JOIN rostos ON pessoas.id = rostos.pessoa_id
        GROUP BY pessoas.id
        ORDER BY pessoas.nome
    """).fetchall()

    conexao.close()
    return pessoas

def buscar_pessoa(pessoa_id):
    conexao = conectar()

    pessoa = conexao.execute(
        "SELECT * FROM pessoas WHERE id = ?",
        (pessoa_id,)
    ).fetchone()

    conexao.close()
    return pessoa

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

def contar_capturas(pessoa_id):
    conexao = conectar()

    resultado = conexao.execute(
        "SELECT COUNT(*) AS total FROM rostos WHERE pessoa_id = ?",
        (pessoa_id,)
    ).fetchone()

    conexao.close()
    return resultado["total"]

def registrar_log_pessoa(*args, pessoa_id=None, nome=None, classificacao=None, evento=None):
    if len(args) == 4:
        pessoa_id, nome, classificacao, evento = args
    elif len(args) == 3:
        nome, classificacao, evento = args
    elif len(args) != 0:
        raise TypeError("Argumentos inválidos para registrar_log_pessoa.")

    if nome is None:
        nome = "Desconhecido"

    if classificacao is None:
        classificacao = "desconhecido"

    if evento is None:
        evento = "Pessoa detectada"

    conexao = conectar()

    try:
        cursor = conexao.execute("""
            INSERT INTO logs_pessoas
            (pessoa_id, nome, classificacao, evento)
            VALUES (?, ?, ?, ?)
        """, (pessoa_id, nome, classificacao, evento))

        log_id = cursor.lastrowid
        conexao.commit()
        return log_id
    finally:
        conexao.close()

def listar_logs_pessoas(limite=100):
    conexao = conectar()

    logs = conexao.execute("""
        SELECT
            id,
            pessoa_id,
            nome,
            classificacao,
            evento,
            horario
        FROM logs_pessoas
        ORDER BY id DESC
        LIMIT ?
    """, (limite,)).fetchall()

    conexao.close()
    return logs

def excluir_log_pessoa(log_id):
    conexao = conectar()

    try:
        cursor = conexao.execute(
            "DELETE FROM logs_pessoas WHERE id = ?",
            (log_id,)
        )

        conexao.commit()
        return cursor.rowcount > 0
    finally:
        conexao.close()

def excluir_pessoa(pessoa_id):
    conexao = conectar()

    try:
        cursor = conexao.execute(
            "DELETE FROM pessoas WHERE id = ?",
            (pessoa_id,)
        )

        conexao.commit()
        return cursor.rowcount > 0
    finally:
        conexao.close()

if __name__ == "__main__":
    criar_tabelas()
    print("Banco de dados Sentinel preparado!")
