import sqlite3
import csv

def init_db():
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS transacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            tipo TEXT,
            categoria TEXT,
            valor REAL,
            descricao TEXT,
            data TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS limites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            categoria TEXT,
            limite REAL
        )
    ''')
    conn.commit()
    conn.close()

def definir_limite(user_id, categoria, limite):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO limites (user_id, categoria, limite) VALUES (?, ?, ?)",
              (user_id, categoria, limite))
    conn.commit()
    conn.close()

def obter_limite(user_id, categoria):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute("SELECT limite FROM limites WHERE user_id = ? AND categoria = ?", (user_id, categoria))
    resultado = c.fetchone()
    conn.close()
    return resultado[0] if resultado else None

def gasto_total_categoria(user_id, categoria):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute("""
        SELECT SUM(valor) FROM transacoes
        WHERE user_id = ? AND categoria = ? AND tipo = 'despesa'
    """, (user_id, categoria))
    total = c.fetchone()[0]
    conn.close()
    return total if total else 0

def adicionar_transacao(user_id, tipo, categoria, valor, descricao, data):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute('''
        INSERT INTO transacoes (user_id, tipo, categoria, valor, descricao, data)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, tipo, categoria, valor, descricao, data))
    conn.commit()
    conn.close()

def obter_saldo(user_id):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute("""
        SELECT SUM(CASE WHEN tipo = 'receita' THEN valor ELSE -valor END)
        FROM transacoes WHERE user_id = ?
    """, (user_id,))
    saldo = c.fetchone()[0] or 0.0
    conn.close()
    return saldo

def listar_transacoes(user_id, limit=10):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute("""
        SELECT * FROM transacoes
        WHERE user_id = ?
        ORDER BY id DESC LIMIT ?
    """, (user_id, limit))
    transacoes = c.fetchall()
    conn.close()
    return transacoes

def limpar_transacoes(user_id):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute("DELETE FROM transacoes WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def gastos_por_categoria(user_id):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute("""
        SELECT categoria, SUM(valor) FROM transacoes
        WHERE tipo = 'despesa' AND user_id = ?
        GROUP BY categoria
        ORDER BY SUM(valor) DESC
    """, (user_id,))
    resultado = c.fetchall()
    conn.close()
    return resultado

def remover_transacao(user_id, transacao_id):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute("DELETE FROM transacoes WHERE id = ? AND user_id = ?", (transacao_id, user_id))
    conn.commit()
    conn.close()

def editar_transacao(user_id, transacao_id, novo_valor):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute("""
        UPDATE transacoes SET valor = ?
        WHERE id = ? AND user_id = ?
    """, (novo_valor, transacao_id, user_id))
    conn.commit()
    conn.close()

def estatisticas(user_id):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute("SELECT SUM(valor) FROM transacoes WHERE tipo = 'receita' AND user_id = ?", (user_id,))
    total_receitas = c.fetchone()[0] or 0.0
    c.execute("SELECT SUM(valor) FROM transacoes WHERE tipo = 'despesa' AND user_id = ?", (user_id,))
    total_despesas = c.fetchone()[0] or 0.0
    saldo = total_receitas - total_despesas
    conn.close()
    return total_receitas, total_despesas, saldo

def exportar_csv(user_id, nome_arquivo='transacoes_export.csv'):
    conn = sqlite3.connect('financas.db')
    c = conn.cursor()
    c.execute("SELECT * FROM transacoes WHERE user_id = ? ORDER BY id", (user_id,))
    dados = c.fetchall()
    conn.close()
    with open(nome_arquivo, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['id', 'user_id', 'tipo', 'categoria', 'valor', 'descricao', 'data'])
        writer.writerows(dados)
    return nome_arquivo