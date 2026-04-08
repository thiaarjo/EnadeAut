import fitz
import sys

def analyze_gabarito(pdf_path):
    print(f"Lendo: {pdf_path}")
    doc = fitz.open(pdf_path)
    output = []
    
    for i in range(len(doc)):
        page = doc[i]
        text = page.get_text()
        output.append(f"\n--- PAGINA {i} ---")
        lines = text.split('\n')
        for j, line in enumerate(lines):
            # Print everything to understand the structure
            output.append(f"{j}: {line.strip()}")
                
    with open("gabarito_analysis.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(output))

if __name__ == "__main__":
    analyze_gabarito("2022_GABARITO_psicologia.pdf")
