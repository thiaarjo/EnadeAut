import extractor

gabarito_path = "2022_GB_psicologia.pdf"
prova_path = "2022_PV_psicologia.pdf"

print("="*40)
print(f"=== TESTANDO GABARITO: {gabarito_path} ===")
gab_map = extractor.extract_gabarito_map(gabarito_path)
print(f"Total respostas extraídas: {len(gab_map)}")
print(f"Amostra gabarito: {list(gab_map.items())[:5]}")

print("\n" + "="*40)
print(f"=== TESTANDO PROVA: {prova_path} ===")
questoes = extractor.process_pdf_enade(prova_path, "Psicologia", "2022", gab_map)

print(f"Total de questões finais aceitas (sem imagem/discursiva): {len(questoes)}")

for i, q in enumerate(questoes[:3]): # Mostra as 3 primeiras aceitas
    print(f"\n--- Questão Aberta {i+1} ---")
    print(q['enunciado'][:200] + "...")
    print("\nAlternativas Encontradas:")
    for letra, txt in q['alternativas'].items():
        print(f"[{letra}] {txt[:50]}...")
    print(f"\nGabarito Oficial: {q.get('gabarito_oficial')}")
