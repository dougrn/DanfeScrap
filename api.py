from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from main import processar_nfe
import os

app = FastAPI(title="NFe Scraper API", version="1.0.0")

def remove_file(path: str):
    if os.path.exists(path):
        try:
            os.remove(path)
        except Exception as e:
            print(f"[*] Erro ao remover arquivo temporário {path}: {e}")

@app.get("/")
def read_root():
    return {"message": "NFe Scraper API is running. Access /docs for documentation."}

@app.get("/consulta/{chave}")
async def consultar_nfe(chave: str, background_tasks: BackgroundTasks):
    if len(chave) != 44:
        raise HTTPException(status_code=400, detail="Chave de acesso inválida")
    
    xml_content, pdf_path = processar_nfe(chave)
    if not xml_content:
        raise HTTPException(status_code=404, detail="Erro no processamento")
    
    # Agenda remoção se desejar que suma após consulta (opcional, aqui mantemos por ora se quiser baixar depois)
    return {
        "chave": chave,
        "xml_content": xml_content
    }

@app.get("/download/xml/{chave}")
async def download_xml(chave: str, background_tasks: BackgroundTasks):
    filename = f"NFe_{chave}.xml"
    if not os.path.exists(filename):
        xml, _ = processar_nfe(chave)
        if not xml: raise HTTPException(status_code=404, detail="Erro")
            
    background_tasks.add_task(remove_file, filename)
    return FileResponse(path=filename, filename=filename, media_type='application/xml')

@app.get("/download/pdf/{chave}")
async def download_pdf(chave: str, background_tasks: BackgroundTasks):
    filename = f"NFe_{chave}.pdf"
    if not os.path.exists(filename):
        # Tenta gerar
        from scraper import fetch_nfe_html
        from xml_builder import montar_xml
        from pdf_generator import gerar_danfe_pdf
        
        soup = fetch_nfe_html(chave)
        if soup:
            xml = montar_xml(soup, chave)
            if not gerar_danfe_pdf(xml, filename):
                raise HTTPException(status_code=500, detail="Erro ao gerar PDF")
        else:
            raise HTTPException(status_code=404, detail="NFe não encontrada")
            
    background_tasks.add_task(remove_file, filename)
    # Também tenta remover o XML se existir
    xml_file = f"NFe_{chave}.xml"
    if os.path.exists(xml_file):
        background_tasks.add_task(remove_file, xml_file)
        
    return FileResponse(path=filename, filename=filename, media_type='application/pdf')


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
