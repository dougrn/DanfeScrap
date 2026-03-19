# utils.py
import re
import xml.etree.ElementTree as ET
from xml.dom import minidom
from datetime import datetime

def prettify_xml(elem):
    """Retorna uma string XML formatada."""
    rough_string = ET.tostring(elem, 'utf-8')
    reparsed = minidom.parseString(rough_string)
    xml_str = reparsed.toprettyxml(indent="  ")
    # Garante o cabeçalho correto
    xml_str = re.sub(r'<\?xml.*\?>', '<?xml version="1.0" encoding="UTF-8"?>', xml_str)
    
    linhas_limpas = []
    for line in xml_str.split('\n'):
        if line.strip():
            linhas_limpas.append(line)
            
    return '\n'.join(linhas_limpas)

def extrair_dado(container, label_texto, exato=False):
    """ Extrai o texto do span vizinho a um label.
        Melhorado para lidar com tags aninhadas, labels em colunas separadas
        e estrutura de tabela (label na linha de cima, valor na de baixo).
    """
    if not container:
        return ""
    
    # Procura todos os labels
    labels = container.find_all('label')
    for label in labels:
        # Pega o texto completo do label com separador para evitar colar palavras
        texto_label = label.get_text(separator=' ', strip=True)
        
        match = False
        if re.search(label_texto, texto_label, re.I):
            match = True
        
        if match:
            # 1. Tenta o span vizinho direto
            span = label.find_next_sibling('span')
            if not span:
                # 2. Tenta procurar um span no próximo TD (mesma linha)
                td_atual = label.find_parent('td')
                if td_atual:
                    proximo_td = td_atual.find_next_sibling('td')
                    if proximo_td:
                        span = proximo_td.find('span')
                    
                    if not span:
                        # 3. Tenta procurar na linha de baixo (mesma tabela)
                        tr_atual = td_atual.find_parent('tr')
                        if tr_atual:
                            proxima_tr = tr_atual.find_next_sibling('tr')
                            if proxima_tr:
                                td_idx = tr_atual.find_all('td').index(td_atual)
                                tds_abaixo = proxima_tr.find_all('td')
                                if len(tds_abaixo) > td_idx:
                                    span = tds_abaixo[td_idx].find('span')
                            
                            if not span:
                                # 4. Tenta procurar na PRÓXIMA tabela (caso de tabelas separadas para label/valor)
                                container_atual = label.find_parent(['table', 'div', 'fieldset'])
                                if container_atual:
                                    proxima_tabela = container_atual.find_next_sibling(['table', 'div'])
                                    if proxima_tabela:
                                        td_idx = tr_atual.find_all('td').index(td_atual)
                                        # Procura a primeira linha da próxima tabela
                                        primeira_tr = proxima_tabela.find('tr')
                                        if primeira_tr:
                                            tds_prox = primeira_tr.find_all('td')
                                            if len(tds_prox) > td_idx:
                                                span = tds_prox[td_idx].find('span')
            
            if span:
                val = span.get_text(separator=' ', strip=True)
                # Limpa caracteres de escape e espaços extras
                val = val.replace('\\t', '').replace('\\n', '').replace('\\r', '').strip()
                return re.sub(r'\s+', ' ', val)
                
    return ""

def format_num(valor, float_zeros=False):
    """Formata strings numéricas brasileiras para o padrão XML (ponto decimal)."""
    if not valor:
        return ""
    v = valor.replace('.', '').replace(',', '.')
    if not float_zeros and '.' in v:
        try:
            if float(v).is_integer():
                return str(int(float(v)))
            return v.rstrip('0').rstrip('.') if '.' in v else v
        except:
            pass
    return v

def get_cod(texto):
    """Extrai o código numérico inicial de uma string (ex: '1 - Saída' -> '1')."""
    if not texto:
        return ""
    cod = texto.split('-')[0].strip()
    return "".join(c for c in cod if c.isdigit() or c.isalpha())

def format_data(valor):
    """Converte data 'DD/MM/YYYY HH:MM:SS-HH:MM' para padrão ISO NFe."""
    if not valor:
        return ""
    try:
        # Tenta extrair a data (primeiros 10 chars)
        d_str = valor[:10]
        resto = valor[10:].strip()
        d_fmt = datetime.strptime(d_str, "%d/%m/%Y").strftime("%Y-%m-%d")
        return f"{d_fmt}T{resto}" if resto else d_fmt
    except:
        return valor

def quebrar_endereco(end_str):
    """Separa logradouro, número e complemento de uma string de endereço."""
    if not end_str:
        return "", "SN", "NA"
    partes = [p.strip() for p in end_str.split(',')]
    xLgr = partes[0] if len(partes) > 0 else ""
    nro_cpl = partes[1] if len(partes) > 1 else ""
    
    nro = "SN"
    xcpl = "NA"
    
    if nro_cpl:
        m = re.search(r'(\d+)', nro_cpl)
        if m:
            nro = m.group(1)
            # O que sobrar depois do número é o complemento
            xcpl_raw = nro_cpl.replace(nro, '').strip()
            if xcpl_raw:
                xcpl = xcpl_raw
        elif "SN" in nro_cpl.upper():
            nro = "SN"
            xcpl_raw = nro_cpl.upper().replace("SN", '').strip()
            if xcpl_raw:
                xcpl = xcpl_raw
                
    # Caso especial para o formato do SEFAZ que as vezes traz "NA" no final do endereço
    if end_str.endswith("NA"):
        xcpl = "NA"
        
    return xLgr, nro, xcpl

def quebrar_municipio(mun_str):
    """Separa código do município e nome."""
    if not mun_str:
        return "", ""
    partes = mun_str.split('-')
    cod = re.sub(r'\D', '', partes[0].strip()) if partes else ""
    nome = partes[1].strip() if len(partes) > 1 else ""
    return cod, nome

def sub(parent, tag, text=None):
    """Auxiliar para criar SubElement apenas se houver valor."""
    if text is not None and str(text).strip() != "":
        el = ET.SubElement(parent, tag)
        el.text = str(text)
        return el
    return None
