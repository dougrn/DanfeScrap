# DanfeScrap

Ferramenta para extração de dados de Notas Fiscais Eletrônicas (NF-e) e geração de XML/PDF.

## Recursos

- **Extração de Dados**: Raspagem de dados diretamente do portal da SEFAZ.
- **Geração de XML**: Reconstrói o arquivo XML da NF-e a partir dos dados extraídos.
- **Geração de PDF**: Gera o DANFE em formato PDF.
- **API FastAPI**: Endpoint para consulta e download automatizado.

## Tecnologias

- Python 3.x
- FastAPI
- BeautifulSoup4
- fpdf2
- Requests

## Instalação

1. Clone o repositório:
   ```bash
   git clone https://github.com/dougrn/DanfeScrap.git
   cd DanfeScrap
   ```

2. Crie um ambiente virtual:
   ```bash
   python -m venv venv
   source venv/bin/activate  # No Windows: venv\Scripts\activate
   ```

3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

## Uso

Para rodar a API:

```bash
uvicorn api:app --reload
```

Acesse `http://localhost:8000/docs` para ver a documentação interativa.

## Licença

Este projeto está sob a licença MIT.
