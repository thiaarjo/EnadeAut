import fitz # PyMuPDF
import re

def extract_gabarito_map(gabarito_path):
    """
    Lê o PDF de Gabarito e cria um dicionário { "numero_questao": "LETRA" }
    """
    gabarito_map = {}
    doc = fitz.open(gabarito_path)
    texto_completo = ""
    for page in doc:
        texto_completo += page.get_text("text") + "\n"
        
    # O Padrão do Inep no gabarito é:
    # QUESTÃO 1
    # B
    # QUESTÃO 24
    # ANULADA
    # Então capturamos a QUESTÃO \d+ e o que vem na linha seguinte.
    matches = re.finditer(r'QUESTÃO\s+(\d+)[\s\n\r]+([A-E]|ANULADA)', texto_completo)
    for m in matches:
        q_num = m.group(1).lstrip('0') # Normalizar "01" para "1"
        resposta = m.group(2).strip()
        gabarito_map[q_num] = resposta
        
    doc.close()
    return gabarito_map

def process_pdf_enade(pdf_path, curso, ano_prova, gabarito_map=None):
    """
    Extrator Inteligente de Questões Objetivas.
    Ignora discursivas, filtra questões que contenham imagens e processa apenas questões em puro texto validado pelo gabarito.
    """
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    
    questoes_validas = []
    texto_completo = ""
    
    # Extrair e limpar todo o texto marcando páginas com imagem
    for i in range(1, total_pages - 1):
        page = doc[i]
        
        # O pulo do gato cibernético: checar se a página tem blocos do tipo 1 (imagens vetoriais/raster)
        blocks_dict = page.get_text("dict").get("blocks", [])
        tem_imagem = any(b.get("type") == 1 for b in blocks_dict)
        marca_imagem = "[PAGINA_COM_IMAGEM]\n" if tem_imagem else ""
        
        text = page.get_text("text")
        
        # Limpar marcas d'agua
        lines = text.split('\n')
        # Inserimos a marca da imagem, se houver, no ínicio da extração desta página
        texto_completo += marca_imagem
        
        for line in lines:
            if "VALIDINEP" not in line and "IDINEP" not in line and line.strip():
                texto_completo += line.strip() + " \n "
                
    # Separar todo o documento em blocos baseados no começo de cada questão
    blocos = re.split(r'(?=QUESTÃO \d+)', texto_completo)
    
    for bloco in blocos:
        if not bloco.strip():
            continue
            
        # Regra 1: Fora Discursivas!
        if "DISCURSIVA" in bloco:
            continue
            
        # Regra 2: Fora Imagens! (bloco herda o veneno se dividir página com foto)
        if "[PAGINA_COM_IMAGEM]" in bloco:
            continue
            
        # Extrair título (QUESTÃO XX) e o número da questão para casar com o gabarito
        match_titulo = re.match(r'(QUESTÃO (\d+))(.*)', bloco, re.DOTALL)
        if not match_titulo:
            continue
        
        titulo = match_titulo.group(1).strip()
        q_num = match_titulo.group(2).lstrip('0')
        corpo = match_titulo.group(3).strip()
        
        # Regra 3: Gabarito Integrado (se disponível)
        gabarito = ""
        if gabarito_map:
            gabarito = gabarito_map.get(q_num, "")
            # Apenas pular questões ANULADAS
            if gabarito == 'ANULADA':
                continue
        
        # Filtrar lixo de rodapé de página
        corpo = re.sub(r"\*A\d+\*", "", corpo)
        
        # Separar o enunciado das alternativas impondo que A, B, C, D e E existam em sequência
        # Isso evita que o enunciado seja cortado se alguma frase começar com "A ".
        padrao_letras = r'\n\s*A\s+(.*?)\n\s*B\s+(.*?)\n\s*C\s+(.*?)\n\s*D\s+(.*?)\n\s*E\s+(.*)'
        match_alternativas = re.search(padrao_letras, corpo, re.DOTALL)
        
        if not match_alternativas:
            continue
            
        inicio_alternativas = match_alternativas.start()
        enunciado = corpo[:inicio_alternativas].strip()
        
        alternativas = {
            'A': match_alternativas.group(1).strip(),
            'B': match_alternativas.group(2).strip(),
            'C': match_alternativas.group(3).strip(),
            'D': match_alternativas.group(4).strip(),
            'E': match_alternativas.group(5).strip(),
        }
                
        questoes_validas.append({
            "curso": curso,
            "ano_prova": ano_prova,
            "numero_questao": q_num,
            "enunciado": f"{titulo}\n\n{enunciado}",
            "alternativas": alternativas,
            "gabarito_oficial": gabarito
        })
    
    doc.close()
    return questoes_validas


