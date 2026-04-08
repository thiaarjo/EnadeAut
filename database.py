import sqlite3
import json
import os

DB_PATH = 'enade_database.sqlite'

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            curso TEXT,
            ano_prova TEXT,
            numero_questao TEXT,
            texto_enunciado TEXT,
            alternativa_a TEXT,
            alternativa_b TEXT,
            alternativa_c TEXT,
            alternativa_d TEXT,
            alternativa_e TEXT,
            gabarito_oficial TEXT,
            status TEXT DEFAULT 'Pendente para IA',
            nova_questao_gerada TEXT,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def insert_questao(curso, ano_prova, numero_questao, texto_enunciado, dict_alternativas, gabarito_oficial='', status='Pendente para IA'):
    conn = get_connection()
    cursor = conn.cursor()
    
    a = dict_alternativas.get('A', '')
    b = dict_alternativas.get('B', '')
    c_alt = dict_alternativas.get('C', '')
    d = dict_alternativas.get('D', '')
    e = dict_alternativas.get('E', '')
    
    cursor.execute('''
        INSERT INTO questoes (
            curso, ano_prova, numero_questao, texto_enunciado, 
            alternativa_a, alternativa_b, alternativa_c, alternativa_d, alternativa_e, 
            gabarito_oficial, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (curso, ano_prova, numero_questao, texto_enunciado, a, b, c_alt, d, e, gabarito_oficial, status))

    
    conn.commit()
    inserted_id = cursor.lastrowid
    conn.close()
    return inserted_id

def update_gabaritos(curso, ano_prova, gabarito_map):
    """Atualiza o gabarito_oficial de questões já existentes no banco que ainda não têm gabarito."""
    conn = get_connection()
    cursor = conn.cursor()
    updated = 0
    for q_num, letra in gabarito_map.items():
        if letra == 'ANULADA':
            continue
        cursor.execute('''
            UPDATE questoes
            SET gabarito_oficial = ?
            WHERE curso = ? AND ano_prova = ? AND numero_questao = ? AND (gabarito_oficial IS NULL OR gabarito_oficial = '')
        ''', (letra, curso, ano_prova, q_num))
        updated += cursor.rowcount
    conn.commit()
    conn.close()
    return updated

def get_questoes_pendentes(limite=5):
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, curso, ano_prova, numero_questao, texto_enunciado, 
               alternativa_a, alternativa_b, alternativa_c, alternativa_d, alternativa_e,
               gabarito_oficial
        FROM questoes 
        WHERE status = 'Pendente para IA' AND gabarito_oficial IS NOT NULL AND gabarito_oficial != ''
        LIMIT ?
    ''', (limite,))
    
    colunas = [column[0] for column in cursor.description]
    resultados = []
    for row in cursor.fetchall():
        resultados.append(dict(zip(colunas, row)))
        
    conn.close()
    return resultados

def update_questao_processada(questao_id, nova_questao_gerada):
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE questoes 
        SET status = 'Processada', nova_questao_gerada = ?
        WHERE id = ?
    ''', (nova_questao_gerada, questao_id))
    
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success

def get_all_questoes():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM questoes ORDER BY id DESC')
    
    colunas = [column[0] for column in cursor.description]
    resultados = []
    for row in cursor.fetchall():
        resultados.append(dict(zip(colunas, row)))
        
    conn.close()
    return resultados

if __name__ == '__main__':
    init_db()
    print("Database inializado com sucesso.")
