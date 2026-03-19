# config.py

SEFAZ_GO_URL = "http://nfe.sefaz.go.gov.br/nfeweb/sites/nfe/consulta-completa-interna?chaveAcesso={chave}"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

# Caminho para o executável do wkhtmltopdf (se ainda for necessário para algum fallback,
# mas usaremos brazilfiscalreport para o DANFE)
WKHTMLTOPDF_PATH = r'C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe'

# Namespaces XML
NFE_NAMESPACE = "http://www.portalfiscal.inf.br/nfe"
