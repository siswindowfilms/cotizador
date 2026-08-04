from typing import List, Optional, Dict
from pydantic import BaseModel, Field


class GlassItem(BaseModel):
    id: str
    label: str = "Ventana"
    width_cm: float = Field(gt=0, description="Ancho del vidrio en centímetros")
    height_cm: float = Field(gt=0, description="Alto del vidrio en centímetros")
    quantity: int = Field(default=1, ge=1, description="Cantidad de piezas iguales")
    orientation: str = Field(
        default="auto",
        description="Orientación de película: 'auto', 'fixed_horizontal' (ancho a rollo), 'fixed_vertical' (alto a rollo)"
    )
    allow_splicing: bool = Field(default=True, description="Permitir empalmes si excede el ancho del rollo")


class CalculationSettings(BaseModel):
    roll_widths_m: List[float] = Field(
        default=[0.91, 1.22, 1.52, 1.83],
        description="Lista de anchos de rollo disponibles en metros"
    )
    cut_tolerance_cm: float = Field(
        default=2.5,
        ge=0,
        description="Tolerancia extra de corte en cm (solo agregada al largo cortado del rollo)"
    )
    overlap_cm: float = Field(
        default=2.0,
        ge=0,
        description="Traslape para empalmes en cm (se resta del ancho útil de tiras adicionales)"
    )
    combine_rolls: bool = Field(
        default=False,
        description="Calcular la combinación óptima de anchos de rollo variados"
    )


class StripPlacement(BaseModel):
    glass_label: str
    strip_index: int
    total_strips: int
    strip_width_cm: float
    strip_height_cm: float
    cut_length_cm: float  # includes tolerance
    roll_width_m: float
    is_spliced: bool


class RollResult(BaseModel):
    roll_width_m: float
    linear_meters: float
    total_film_m2: float
    waste_m2: float
    waste_percentage: float
    strips: List[StripPlacement] = []


class CombinedAssignment(BaseModel):
    glass_id: str
    glass_label: str
    assigned_roll_width_m: float
    linear_meters: float
    film_m2: float
    waste_m2: float


class CombinedResult(BaseModel):
    total_linear_meters: float
    total_film_m2: float
    waste_m2: float
    waste_percentage: float
    breakdown_by_roll: Dict[float, float]  # roll_width_m -> linear_meters
    assignments: List[CombinedAssignment] = []


class QuoteResponse(BaseModel):
    total_net_surface_m2: float
    comparisons: List[RollResult]
    combined_option: Optional[CombinedResult] = None
    settings_used: CalculationSettings
