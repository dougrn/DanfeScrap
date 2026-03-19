import os
import xml.etree.ElementTree as ET
from brazilfiscalreport.danfe import Danfe

def standardize_xml(xml_content):
    """Reordena e limpa o XML para garantir compatibilidade com o gerador de DANFE."""
    try:
        ns = {"nfe": "http://www.portalfiscal.inf.br/nfe"}
        # Força o namespace padrão sem prefixo na saída
        ET.register_namespace("", ns["nfe"])
        root = ET.fromstring(xml_content)
        
        infNFe = root.find(".//nfe:infNFe", ns)
        if infNFe is None: return xml_content
            
        # Lista de tags permitidas (Whitelist) em ordem
        whitelist = [
            "ide", "emit", "dest", "retirada", "entrega", "autXML", 
            "det", "total", "transp", "cobr", "pag", "infAdic", 
            "exporta", "compra", "cana", "infRespTec"
        ]
        
        # Pega todos os filhos e limpa
        filhos = list(infNFe)
        for f in filhos: infNFe.remove(f)
            
        # Adiciona apenas os que estão na whitelist (na ordem correta)
        for tag in whitelist:
            for f in filhos:
                tag_name = f.tag.split('}')[-1]
                if tag_name == tag:
                    # Limpa filhos do elemento (ex: remove IBSCBS de imposto)
                    if tag == "det":
                        # Limpa imposto
                        imp = f.find("nfe:imposto", ns)
                        if imp is not None:
                            # Mantém apenas tags de impostos conhecidas
                            std_imp = ["ICMS", "IPI", "II", "ISSQN", "PIS", "COFINS", "PISST", "COFINSST", "IPI", "vTotTrib"]
                            for ci in list(imp):
                                if ci.tag.split('}')[-1] not in std_imp:
                                    imp.remove(ci)
                        # Remove nItem duplicado (tag redundante do usuário)
                        ni_tag = f.find("nfe:nItem", ns)
                        if ni_tag is not None: f.remove(ni_tag)
                    
                    if tag == "total":
                        # Mantém apenas ICMSTot, ISSQNTot, retTrib
                        std_tot = ["ICMSTot", "ISSQNTot", "retTrib"]
                        for ct in list(f):
                            if ct.tag.split('}')[-1] not in std_tot:
                                f.remove(ct)
                    
                    infNFe.append(f)
                    break # Passa para a próxima tag da whitelist
                    
        # Limpa elementos vazios (que podem causar erro de NoneType em algumas bibliotecas)
        def remove_empty_elements(el):
            for child in list(el):
                remove_empty_elements(child)
                if not list(child) and (child.text is None or child.text.strip() == ""):
                    el.remove(child)
        
        remove_empty_elements(root)
        
        # Procura o elemento NFe (muitas bibliotecas preferem o NFe como root em vez do nfeProc)
        nfe_el = root.find(".//nfe:NFe", ns)
        if nfe_el is None: nfe_el = root # fallback
            
        return ET.tostring(nfe_el, encoding="utf-8").decode("utf-8")


    except Exception as e:
        print(f"[*] Alerta: Falha ao padronizar XML para DANFE: {e}")
        return xml_content

def gerar_danfe_pdf(xml_path_ou_content, output_pdf_path):
    """Gera um PDF da DANFE a partir de um arquivo XML ou string XML."""
    try:
        if os.path.exists(xml_path_ou_content):
            with open(xml_path_ou_content, 'r', encoding='utf-8') as f:
                xml_data = f.read()
        else:
            xml_data = xml_path_ou_content
            
        # Padroniza apenas para a DANFE
        xml_standard = standardize_xml(xml_data)
        
        # DEBUG: Salva o XML padronizado para ver o que está falhando
        with open("debug_standard.xml", "w", encoding="utf-8") as f:
            f.write(xml_standard)
        
        danfe = Danfe(xml=xml_standard)
        danfe.output(output_pdf_path)
        return True
    except Exception as e:
        print(f"[-] Erro ao gerar DANFE PDF: {e}")
        return False

