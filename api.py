from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import database
from extractor import process_pdf_enade
import os
import tempfile

app = FastAPI(title="ENADE Extractor Pro")

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")


class QuestaoGenerada(BaseModel):
    nova_questao_gerada: str


@app.on_event("startup")
def startup_event():
    database.init_db()


@app.get("/")
def serve_index():
    return FileResponse("static/index.html")


@app.get("/api/stats")
def get_stats():
    """Retorna contagem de questões por status para os cards."""
    questoes = database.get_all_questoes()
    total = len(questoes)
    pendentes = sum(1 for q in questoes if q.get('status') == 'Pendente para IA' and q.get('gabarito_oficial'))
    sem_gabarito = sum(1 for q in questoes if q.get('status') == 'Pendente para IA' and not q.get('gabarito_oficial'))
    processadas = sum(1 for q in questoes if q.get('status') == 'Processada')
    invalidas = sum(1 for q in questoes if q.get('status', '').startswith('Invalid'))
    return {"total": total, "pendentes": pendentes, "sem_gabarito": sem_gabarito, "processadas": processadas, "invalidas": invalidas}


@app.get("/api/questoes")
def get_questoes():
    """Retorna todas as questões para a tabela."""
    questoes = database.get_all_questoes()
    return {"questoes": questoes}


@app.get("/api/questoes/pendentes")
def get_pendentes(limite: int = 5):
    """Retorna questões pendentes para o n8n."""
    try:
        questoes = database.get_questoes_pendentes(limite)
        return {"pendentes": questoes}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/questoes/{questao_id}/processar")
def processar_questao(questao_id: int, payload: QuestaoGenerada):
    """Endpoint para o n8n devolver a questão gerada pela IA."""
    try:
        success = database.update_questao_processada(questao_id, payload.nova_questao_gerada)
        if success:
            return {"status": "success", "message": f"Questão {questao_id} atualizada."}
        else:
            raise HTTPException(status_code=404, detail="Questão não encontrada.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/processar")
async def processar_pdfs(
    curso: str = Form(...),
    ano: str = Form(...),
    provas: Optional[List[UploadFile]] = File(default=None),
    padroes: Optional[List[UploadFile]] = File(default=None)
):
    """
    Endpoint principal flexível:
    - Só Provas → salva questões sem gabarito (aguardando upload futuro)
    - Só Gabarito → atualiza questões já existentes no banco
    - Ambos → extrai e cruza tudo de uma vez
    """
    from extractor import process_pdf_enade, extract_gabarito_map
    logs = []
    total_questoes = 0

    # Normalizar listas: None -> [], e filtrar arquivos vazios
    provas = [f for f in (provas or []) if f.filename and f.filename != ""]
    padroes = [f for f in (padroes or []) if f.filename and f.filename != ""]

    has_provas = len(provas) > 0
    has_padroes = len(padroes) > 0

    if not has_provas and not has_padroes:
        raise HTTPException(status_code=400, detail="Nenhum arquivo enviado.")

    # 1. Processar os Gabaritos (se existirem)
    gabarito_map_geral = {}
    if has_padroes:
        for padrao in padroes:
            if padrao.filename == "" or padrao.size == 0:
                continue
            tmp_padrao = None
            try:
                content = await padrao.read()
                tmp_padrao = os.path.join(tempfile.gettempdir(), f"gabarito_{padrao.filename}")
                with open(tmp_padrao, "wb") as f:
                    f.write(content)
                    
                logs.append({"text": f"Lendo Gabarito Oficial: {padrao.filename}", "level": "info"})
                gabarito_map_geral.update(extract_gabarito_map(tmp_padrao))
                
            except Exception as e:
                logs.append({"text": f"Erro ao ler gabarito {padrao.filename}: {str(e)}", "level": "warning"})
            finally:
                if tmp_padrao and os.path.exists(tmp_padrao):
                    os.remove(tmp_padrao)

        if gabarito_map_geral:
            logs.append({"text": f"Mapeamento de gabarito concluído: {len(gabarito_map_geral)} respostas registradas.", "level": "success"})
        else:
            logs.append({"text": "Nenhum gabarito válido extraído do arquivo.", "level": "warning"})

    # 2. Se NÃO tem provas mas TEM gabarito → atualizar questões existentes no banco
    if not has_provas and has_padroes and gabarito_map_geral:
        updated = database.update_gabaritos(curso, ano, gabarito_map_geral)
        logs.append({"text": f"Gabarito aplicado retroativamente: {updated} questões atualizadas no banco.", "level": "success"})
        return {"total_questoes": 0, "logs": logs}

    # 3. Processar os Cadernos de Prova (se existirem)
    if has_provas:
        for prova in provas:
            tmp_path = None
            try:
                content = await prova.read()
                tmp_path = os.path.join(tempfile.gettempdir(), f"enade_{prova.filename}")
                with open(tmp_path, "wb") as f:
                    f.write(content)

                logs.append({"text": f"Mapeando Prova: {prova.filename} (Filtrando imagens e discursivas...)", "level": "info"})

                questoes = process_pdf_enade(tmp_path, curso, ano, gabarito_map_geral if gabarito_map_geral else None)
                logs.append({"text": f"{len(questoes)} questões extraídas de {prova.filename}", "level": "success"})

                for q in questoes:
                    database.insert_questao(
                        curso=q['curso'],
                        ano_prova=q['ano_prova'],
                        numero_questao=q['numero_questao'],
                        texto_enunciado=q['enunciado'],
                        dict_alternativas=q.get('alternativas', {}),
                        gabarito_oficial=q.get('gabarito_oficial', ''),
                        status='Pendente para IA'
                    )
                total_questoes += len(questoes)

            except Exception as e:
                logs.append({"text": f"Erro em {prova.filename}: {str(e)}", "level": "error"})
            finally:
                if tmp_path and os.path.exists(tmp_path):
                    os.remove(tmp_path)

    # 4. Se enviou ambos e o gabarito veio junto, aplicar retroativamente sobre o que acabou de inserir
    #    (caso o extrator não tenha cruzado corretamente)
    if has_provas and has_padroes and gabarito_map_geral:
        updated = database.update_gabaritos(curso, ano, gabarito_map_geral)
        if updated > 0:
            logs.append({"text": f"Gabarito complementar aplicado a {updated} questões.", "level": "info"})

    return {"total_questoes": total_questoes, "logs": logs}


# Para rodar:
# uvicorn api:app --reload --port 8000
