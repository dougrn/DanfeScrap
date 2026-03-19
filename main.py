# main.py
import sys
import os
from scraper import fetch_nfe_html
from xml_builder import montar_xml
from pdf_generator import gerar_danfe_pdf

def processar_nfe(chave_acesso, save_files=True):
    chave_acesso = chave_acesso.strip()
    
    # 1. Coleta HTML
    soup = fetch_nfe_html(chave_acesso)
    if not soup:
        return None, None
    
    # 2. Monta XML
    xml_conteudo = montar_xml(soup, chave_acesso)
    
    xml_filename = f"NFe_{chave_acesso}.xml"
    if save_files:
        with open(xml_filename, "w", encoding="utf-8") as f:
            f.write(xml_conteudo)
    
    # 3. Gera PDF
    pdf_filename = f"NFe_{chave_acesso}.pdf"
    if save_files:
        gerar_danfe_pdf(xml_conteudo, pdf_filename)
        return xml_conteudo, pdf_filename
    
    return xml_conteudo, None

if __name__ == "__main__":
    if len(sys.argv) > 1:
        xml, pdf = processar_nfe(sys.argv[1])
        if xml:
            print(f"[+] Processamento concluído: {pdf}")
    else:
        print("Uso: python main.py <chave_da_nfe>")

