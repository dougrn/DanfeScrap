# scraper.py
import re
import requests
from bs4 import BeautifulSoup
from config import SEFAZ_GO_URL, HEADERS

def fetch_nfe_html(chave_acesso):
    """Busca os dados da NFe no SEFAZ GO e extrai o HTML embutido."""
    url = SEFAZ_GO_URL.format(chave=chave_acesso)
    try:
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
    except Exception as e:
        print(f"[-] Erro de conexão: {e}")
        return None

    # Busca o bloco JS que contém o HTML completo da nota
    match = re.search(r"new XmlNFE\(\s*'[^']*'\s*,\s*'[^']*'\s*,\s*'(.*?)'\s*\);", response.text, re.DOTALL)
    if not match:
        print("[-] Não foi possível encontrar os dados da NFe no HTML.")
        return None
        
    html_raw = match.group(1)
    # Limpa escapes do JS
    html_limpo = html_raw.replace('\\/', '/').replace('\\"', '"').replace('\\n', '\n')
    
    return BeautifulSoup(html_limpo, 'html.parser')
