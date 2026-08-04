import io
import pandas as pd
from typing import List
from app.engine.schemas import GlassItem


def parse_excel_or_csv(file_bytes: bytes, filename: str) -> List[GlassItem]:
    """
    Lee un archivo Excel (.xlsx, .xls) o CSV y extrae la lista de vidrios/ventanas.
    """
    file_lower = filename.lower()
    if file_lower.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(file_bytes))
    else:
        df = pd.read_excel(io.BytesIO(file_bytes))

    items: List[GlassItem] = []
    
    # Normalizar nombres de columnas a minúsculas
    cols = {str(c).strip().lower(): c for c in df.columns}

    # Buscar columnas de ancho, alto, cantidad y etiqueta
    width_col = next((cols[c] for c in cols if any(k in c for k in ["ancho", "width", "w", "base"])), None)
    height_col = next((cols[c] for c in cols if any(k in c for k in ["alto", "height", "h", "altura"])), None)
    qty_col = next((cols[c] for c in cols if any(k in c for k in ["cant", "pzas", "piezas", "qty", "cantidad"])), None)
    label_col = next((cols[c] for c in cols if any(k in c for k in ["nombre", "ventana", "item", "label", "descripcion", "desc"])), None)

    if not width_col or not height_col:
        # Fallback a las dos primeras columnas numéricas
        num_cols = df.select_dtypes(include=['number']).columns
        if len(num_cols) >= 2:
            width_col = num_cols[0]
            height_col = num_cols[1]
        else:
            raise ValueError("No se pudieron identificar las columnas de 'Ancho' y 'Alto' en el archivo Excel.")

    for idx, row in df.iterrows():
        try:
            w_val = float(row[width_col])
            h_val = float(row[height_col])
            if pd.isna(w_val) or pd.isna(h_val) or w_val <= 0 or h_val <= 0:
                continue

            # Auto-detección si las medidas están en metros (ej. 1.2 x 1.5) -> Convertir a cm
            if w_val < 10.0 and h_val < 10.0:
                w_val *= 100.0
                h_val *= 100.0

            qty_val = 1
            if qty_col and not pd.isna(row[qty_col]):
                try:
                    qty_val = int(row[qty_col])
                    if qty_val <= 0:
                        qty_val = 1
                except Exception:
                    qty_val = 1

            label_val = f"Ventana {idx + 1}"
            if label_col and not pd.isna(row[label_col]):
                label_val = str(row[label_col]).strip()

            items.append(
                GlassItem(
                    id=str(idx + 1),
                    label=label_val,
                    width_cm=round(w_val, 2),
                    height_cm=round(h_val, 2),
                    quantity=qty_val,
                    orientation="auto",
                    allow_splicing=True
                )
            )
        except Exception:
            continue

    if not items:
        raise ValueError("No se encontraron registros válidos de vidrios en el archivo.")

    return items
