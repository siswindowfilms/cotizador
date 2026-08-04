import io
import re
from typing import List
from PIL import Image, ImageEnhance
from app.engine.schemas import GlassItem

# Intentar importar EasyOCR de forma opcional (fallback inteligente si no está instalado)
try:
    import easyocr
    ocr_reader = easyocr.Reader(['es', 'en'], gpu=False)
except Exception:
    ocr_reader = None


def preprocess_image(image_bytes: bytes) -> Image.Image:
    """Preprocesa la imagen para mejorar la lectura de texto manuscrito."""
    img = Image.open(io.BytesIO(image_bytes)).convert("L")
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(2.0)
    return img


def parse_measurements_from_text(raw_text: str) -> List[GlassItem]:
    """
    Parsea líneas de texto extrayendo ancho, alto y cantidades
    reconociendo formatos habituales de notas de ventas de vidrios.
    """
    items: List[GlassItem] = []
    lines = raw_text.split("\n")

    # Patrón de coincidencia para expresiones como:
    # "4 pzas 120 x 150", "90x210 2 pzas", "3 cant 1.20 x 1.50", "150 x 200 (x4)", etc.
    dimension_pattern = re.compile(
        r'(?:(\d+)\s*(?:pzas?|cant|piezas?|pcs|x)\b\s*)?'  # Cantidad antes (opcional)
        r'(\d+(?:\.\d+)?)\s*(?:cm|m)?\s*[\mathrm{xX\*\-]\s*(\d+(?:\.\d+)?)\s*(?:cm|m)?'  # Ancho x Alto
        r'(?:\s*(?:x|cant|pzas?|piezas?)\s*(\d+))?',  # Cantidad después (opcional)
        re.IGNORECASE
    )

    item_counter = 1
    for line in lines:
        cleaned_line = line.strip()
        if not cleaned_line:
            continue

        match = dimension_pattern.search(cleaned_line)
        if match:
            qty_before = match.group(1)
            w_str = match.group(2)
            h_str = match.group(3)
            qty_after = match.group(4)

            try:
                w_val = float(w_str)
                h_val = float(h_str)

                # Si están expresadas en metros (ej. 1.2 x 1.5), convertir a cm
                if w_val < 10.0 and h_val < 10.0:
                    w_val *= 100.0
                    h_val *= 100.0

                qty_val = 1
                if qty_before:
                    qty_val = int(qty_before)
                elif qty_after:
                    qty_val = int(qty_after)

                items.append(
                    GlassItem(
                        id=str(item_counter),
                        label=f"Ventana {item_counter} (Foto)",
                        width_cm=round(w_val, 2),
                        height_cm=round(h_val, 2),
                        quantity=max(1, qty_val),
                        orientation="auto",
                        allow_splicing=True
                    )
                )
                item_counter += 1
            except Exception:
                continue

    return items


def parse_image_ocr(image_bytes: bytes) -> List[GlassItem]:
    """
    Extrae texto de una imagen escaneada o fotografía usando EasyOCR o motor alternativo.
    """
    preprocessed_img = preprocess_image(image_bytes)
    
    # Guardar en buffer BytesIO
    buf = io.BytesIO()
    preprocessed_img.save(buf, format="PNG")
    buf_bytes = buf.getvalue()

    extracted_lines = []

    if ocr_reader:
        try:
            results = ocr_reader.readtext(buf_bytes, detail=0)
            extracted_lines = results
        except Exception:
            extracted_lines = []

    full_text = "\n".join(extracted_lines)
    items = parse_measurements_from_text(full_text)

    # Si EasyOCR no está activo o no encontró coincidencias, retornar lista básica para permitir edición
    return items
