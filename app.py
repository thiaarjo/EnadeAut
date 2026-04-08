import streamlit as st
import pandas as pd
import os
import database
from extractor import process_pdf_enade

st.set_page_config(page_title="Automação ENADE (Discursivas)", page_icon="📝", layout="wide")

st.title("Extrator de Questões Discursivas - ENADE")
st.write("Faça o upload do seu PDF do ENADE. A ferramenta vai extrair SOMENTE as questões discursivas (pulando as objetivas) e guardar no banco local de forma limpa.")

database.init_db()

# Upload File
col1, col2 = st.columns(2)

with col1:
    curso_selecionado = st.selectbox("Selecione o Curso", ["Psicologia", "Farmácia", "Enfermagem"])
with col2:
    ano_selecionado = st.text_input("Ano da Prova", value="2022")

uploaded_provas = st.file_uploader("1. Suba os Cadernos de Prova do INEP", type="pdf", accept_multiple_files=True)
uploaded_padroes = st.file_uploader("2. Suba os Padrões de Resposta (Extraídos do site INEP)", type="pdf", accept_multiple_files=True)

if uploaded_provas:
    if st.button("Processar PDFs"):
        with st.spinner('Analisando CADERNOS DE PROVA e PADRÕES...'):
            questoes_totais = 0
            
            for prova in uploaded_provas:
                temp_prova = f"temp_p_{prova.name}"
                with open(temp_prova, "wb") as f:
                    f.write(prova.getbuffer())
                
                try:
                    # Extrai enunciado das discursivas
                    questoes_extraidas = process_pdf_enade(temp_prova, curso_selecionado, ano_selecionado)
                    
                    # (LÓGICA FUTURA PARA CRUZAR COM PADRÃO DE RESPOSTAS VIRA AQUI)
                    # Por enquanto salva as questões normalmente e insere o gabarito no banco (vazio)
                    
                    for q in questoes_extraidas:
                        database.insert_questao(
                            curso=q['curso'],
                            ano_prova=q['ano_prova'],
                            texto_enunciado=q['enunciado'],
                            dict_alternativas={},
                            gabarito_oficial='', # Futuramente o Padrão do Extrator entra aqui
                            status='Pendente para IA'
                        )
                    questoes_totais += len(questoes_extraidas)
                    
                except Exception as e:
                    st.error(f"Erro ao processar {prova.name}: {str(e)}")
                
                finally:
                    if os.path.exists(temp_prova):
                        os.remove(temp_prova)
                        
            st.success(f"Processamento concluído! {questoes_totais} questões discursivas foram salvas no banco de dados.")

st.divider()

# Visualização do Banco de Dados
st.subheader("Banco de Dados Local (SQLite)")
if st.button("Atualizar Visão"):
    pass # recarrega por default

questoes = database.get_all_questoes()
if questoes:
    df = pd.DataFrame(questoes)
    st.dataframe(df, use_container_width=True)
else:
    st.info("Nenhuma questão no banco de dados ainda.")
