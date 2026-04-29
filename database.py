import sqlite3
import json
import os
from datetime import datetime

# ==============================================================
# 🧠 CONEXÃO COM O SERVIDOR (O SEGREDO DA COLABORAÇÃO)
# ==============================================================
PASTA_SERVIDOR = r"S:\SISTEMAS\DADOS"

try:
    os.makedirs(PASTA_SERVIDOR, exist_ok=True)
except Exception as e:
    print(f"Aviso: Não foi possível acessar a rede. Erro: {e}")

DB_PATH = os.path.join(PASTA_SERVIDOR, "banco_faturas.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS memoria_rateio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            descricao TEXT UNIQUE NOT NULL,
            regra_json TEXT NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessoes_fatura (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_sessao TEXT UNIQUE NOT NULL,
            banco TEXT,
            dados_json TEXT NOT NULL,
            data_atualizacao TEXT
        )
    ''')
    conn.commit()
    conn.close()

def salvar_regra_db(descricao, regra_list):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("REPLACE INTO memoria_rateio (descricao, regra_json) VALUES (?, ?)", 
                       (descricao, json.dumps(regra_list, ensure_ascii=False)))
        conn.commit()
        return True
    except Exception as e:
        print(f"Erro BD: {e}")
        return False
    finally:
        conn.close()

def carregar_regras_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT descricao, regra_json FROM memoria_rateio ORDER BY descricao ASC")
    rows = cursor.fetchall()
    conn.close()
    
    memoria = {}
    for desc, regra_json in rows:
        memoria[desc] = json.loads(regra_json)
    return memoria

def deletar_regra_db(descricao):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM memoria_rateio WHERE descricao = ?", (descricao,))
        conn.commit()
        return True
    except Exception as e:
        print(f"Erro ao apagar regra BD: {e}")
        return False
    finally:
        conn.close()

def salvar_sessao_db(nome_sessao, banco, itens_list):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    data_atual = datetime.now().strftime("%d/%m/%Y %H:%M")
    try:
        cursor.execute('''
            REPLACE INTO sessoes_fatura (nome_sessao, banco, dados_json, data_atualizacao) 
            VALUES (?, ?, ?, ?)
        ''', (nome_sessao, banco, json.dumps(itens_list, ensure_ascii=False), data_atual))
        conn.commit()
        return True
    except Exception as e:
        print(f"Erro BD: {e}")
        return False
    finally:
        conn.close()

def listar_sessoes_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome_sessao, banco, data_atualizacao FROM sessoes_fatura ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    
    sessoes = []
    for r in rows:
        sessoes.append({"id": r[0], "nome": r[1], "banco": r[2], "data": r[3]})
    return sessoes

def carregar_sessao_db(id_sessao):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT banco, dados_json FROM sessoes_fatura WHERE id = ?", (id_sessao,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return {"banco": row[0], "itens": json.loads(row[1])}
    return None

def deletar_sessao_db(id_sessao):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sessoes_fatura WHERE id = ?", (id_sessao,))
    conn.commit()
    conn.close()