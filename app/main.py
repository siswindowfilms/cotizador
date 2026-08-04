import os
from typing import List
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel

from app.engine.schemas import GlassItem, CalculationSettings, QuoteResponse
from app.engine.calculator import calculate_quote
from app.engine.excel_parser import parse_excel_or_csv
from app.engine.ocr_parser import parse_image_ocr


app = FastAPI(
    title="SIS Window Films - Cotizador Inteligente",
    description="API de Cotización y Optimización de Película de Vidrios para SIS Window Films",
    version="1.0.0"
)

# Montar directorio estático
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class QuoteRequest(BaseModel):
    items: List[GlassItem]
    settings: CalculationSettings


@app.get("/", response_class=HTMLResponse)
async def serve_index():
    index_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return HTMLResponse("<h2>SIS Window Films - Servidor Activo</h2>")


@app.post("/api/quote", response_model=QuoteResponse)
async def api_calculate_quote(payload: QuoteRequest):
    try:
        if not payload.items:
            raise HTTPException(status_code=400, detail="Debe ingresar al menos un vidrio o ventana.")
        
        result = calculate_quote(payload.items, payload.settings)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/upload/excel", response_model=List[GlassItem])
async def upload_excel(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        items = parse_excel_or_csv(contents, file.filename)
        return items
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error al procesar archivo Excel: {str(e)}")


@app.post("/api/upload/ocr", response_model=List[GlassItem])
async def upload_ocr_photo(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        items = parse_image_ocr(contents)
        return items
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error al procesar fotografía OCR: {str(e)}")
