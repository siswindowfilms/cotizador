import math
from typing import List, Dict, Tuple
from app.engine.schemas import (
    GlassItem,
    CalculationSettings,
    StripPlacement,
    RollResult,
    CombinedAssignment,
    CombinedResult,
    QuoteResponse
)


def calculate_net_glass_surface(items: List[GlassItem]) -> float:
    """Calcula la superficie neta total de vidrios en metros cuadrados."""
    total_cm2 = sum(item.width_cm * item.height_cm * item.quantity for item in items)
    return round(total_cm2 / 10000.0, 3)


def generate_strips_for_item(
    item: GlassItem,
    roll_width_cm: float,
    cut_tolerance_cm: float,
    overlap_cm: float
) -> List[StripPlacement]:
    """
    Genera las tiras individuales de película requeridas para un vidrio,
    considerando orientación, empalmes (traslapes) y cantidad.
    """
    strips = []
    
    # Determinar orientación a evaluar
    # En un rollo, una dimensión va 'a lo ancho' (dentro de roll_width_cm) 
    # y la otra dimensión va 'a lo largo' (se corta con tolerancia extra).
    
    def evaluate_orientation(dim_across_roll: float, dim_cut_length: float) -> Tuple[List[Tuple[float, float]], bool]:
        """
        Retorna (lista_de_tiras (ancho_tira, largo_tira), requiere_empalme)
        donde 'ancho_tira' debe quepar en el rollo y 'largo_tira' recibe la tolerancia.
        """
        if dim_across_roll <= roll_width_cm:
            # Cabe en una sola tira sin empalme
            return [(dim_across_roll, dim_cut_length)], False
        
        if not item.allow_splicing:
            # Si excede y no se permiten empalmes, igual genera una tira completa que excedería
            return [(dim_across_roll, dim_cut_length)], False

        # Requiere empalme (tiras múltiples)
        # La 1ra tira aprovecha roll_width_cm
        # Las tiras siguientes aprovechan (roll_width_cm - overlap_cm)
        strips_list = []
        rem_width = dim_across_roll
        
        # Primera tira
        strips_list.append((roll_width_cm, dim_cut_length))
        rem_width -= roll_width_cm
        
        effective_subsequent = roll_width_cm - overlap_cm
        if effective_subsequent <= 0:
            effective_subsequent = roll_width_cm  # fallback de seguridad

        while rem_width > 0:
            current_strip_w = min(roll_width_cm, rem_width + overlap_cm)
            strips_list.append((current_strip_w, dim_cut_length))
            rem_width -= effective_subsequent
            
        return strips_list, True

    # Definir opciones según la orientación indicada
    orientations_to_test = []
    if item.orientation == "fixed_horizontal":
        # Ancho del vidrio va a lo ancho del rollo
        orientations_to_test = [(item.width_cm, item.height_cm)]
    elif item.orientation == "fixed_vertical":
        # Alto del vidrio va a lo ancho del rollo
        orientations_to_test = [(item.height_cm, item.width_cm)]
    else:
        # Modo 'auto': probar ambas orientaciones y elegir la de menor consumo/tiras
        orientations_to_test = [
            (item.width_cm, item.height_cm),
            (item.height_cm, item.width_cm)
        ]

    best_strips_list = None
    best_is_spliced = False
    min_cut_length_sum = float('inf')

    for dim_across, dim_cut in orientations_to_test:
        test_strips, is_spliced = evaluate_orientation(dim_across, dim_cut)
        # Calcular el largo total cortado equivalente para comparar cuál opción rinde más
        cut_len_sum = sum(s[1] for s in test_strips)
        if cut_len_sum < min_cut_length_sum:
            min_cut_length_sum = cut_len_sum
            best_strips_list = test_strips
            best_is_spliced = is_spliced

    # Generar objetos StripPlacement por cada unidad del ítem (quantity)
    for q in range(item.quantity):
        total_st = len(best_strips_list)
        for idx, (s_w, s_h) in enumerate(best_strips_list):
            strips.append(
                StripPlacement(
                    glass_label=f"{item.label} (#{q+1})" if item.quantity > 1 else item.label,
                    strip_index=idx + 1,
                    total_strips=total_st,
                    strip_width_cm=round(s_w, 2),
                    strip_height_cm=round(s_h, 2),
                    cut_length_cm=round(s_h + cut_tolerance_cm, 2),  # Tolerancia aplicada al largo a cortar
                    roll_width_m=round(roll_width_cm / 100.0, 2),
                    is_spliced=best_is_spliced
                )
            )

    return strips


def pack_strips_onto_roll(strips: List[StripPlacement], roll_width_cm: float) -> float:
    """
    Empaca las tiras sobre el rollo de ancho 'roll_width_cm' y calcula los metros lineales necesarios.
    Utiliza empaquetado 2D por estantes (First-Fit Decreasing Height / Shelf Packing).
    """
    if not strips:
        return 0.0

    # Ordenar tiras de mayor a menor largo de corte
    sorted_strips = sorted(strips, key=lambda s: s.cut_length_cm, reverse=True)

    # Estantes en el rollo: cada estante tiene (largo_max_del_estante, ancho_usado_en_estante)
    shelves: List[Dict[str, float]] = []

    for strip in sorted_strips:
        strip_w = strip.strip_width_cm
        strip_l = strip.cut_length_cm

        placed = False
        for shelf in shelves:
            if shelf["remaining_width"] >= strip_w:
                shelf["remaining_width"] -= strip_w
                placed = True
                break

        if not placed:
            # Crear nuevo estante
            shelves.append({
                "length": strip_l,
                "remaining_width": roll_width_cm - strip_w
            })

    # Metros lineales = suma de los largos de todos los estantes creados (convertido a metros)
    total_linear_cm = sum(s["length"] for s in shelves)
    return round(total_linear_cm / 100.0, 2)


def calculate_quote(items: List[GlassItem], settings: CalculationSettings) -> QuoteResponse:
    """
    Calcula la cotización completa para SIS Window Films, generando:
    - m² superficie neta de vidrios
    - Comparativa por cada ancho de rollo solicitado
    - Opción combinada si fue solicitada
    """
    net_surface_m2 = calculate_net_glass_surface(items)
    comparisons: List[RollResult] = []

    for r_width_m in settings.roll_widths_m:
        roll_width_cm = r_width_m * 100.0
        all_strips: List[StripPlacement] = []

        for item in items:
            item_strips = generate_strips_for_item(
                item=item,
                roll_width_cm=roll_width_cm,
                cut_tolerance_cm=settings.cut_tolerance_cm,
                overlap_cm=settings.overlap_cm
            )
            all_strips.extend(item_strips)

        linear_m = pack_strips_onto_roll(all_strips, roll_width_cm)
        total_film_m2 = round(linear_m * r_width_m, 2)
        waste_m2 = round(max(0.0, total_film_m2 - net_surface_m2), 2)
        waste_pct = round((waste_m2 / total_film_m2 * 100.0) if total_film_m2 > 0 else 0.0, 1)

        comparisons.append(
            RollResult(
                roll_width_m=r_width_m,
                linear_meters=linear_m,
                total_film_m2=total_film_m2,
                waste_m2=waste_m2,
                waste_percentage=waste_pct,
                strips=all_strips
            )
        )

    combined_option = None
    if settings.combine_rolls and len(settings.roll_widths_m) > 1:
        # Algoritmo de combinación: Asigna a cada ítem de vidrio el ancho de rollo individual más eficiente
        assignments: List[CombinedAssignment] = []
        breakdown: Dict[float, float] = {w: 0.0 for w in settings.roll_widths_m}

        total_comb_film_m2 = 0.0
        total_comb_waste_m2 = 0.0

        for item in items:
            best_roll = None
            min_item_film_m2 = float('inf')
            best_linear_m = 0.0
            best_strips = []

            for r_width_m in settings.roll_widths_m:
                roll_width_cm = r_width_m * 100.0
                strips = generate_strips_for_item(
                    item=item,
                    roll_width_cm=roll_width_cm,
                    cut_tolerance_cm=settings.cut_tolerance_cm,
                    overlap_cm=settings.overlap_cm
                )
                linear_m = pack_strips_onto_roll(strips, roll_width_cm)
                film_m2 = linear_m * r_width_m
                if film_m2 < min_item_film_m2:
                    min_item_film_m2 = film_m2
                    best_roll = r_width_m
                    best_linear_m = linear_m
                    best_strips = strips

            item_net_m2 = (item.width_cm * item.height_cm * item.quantity) / 10000.0
            item_waste_m2 = max(0.0, min_item_film_m2 - item_net_m2)

            assignments.append(
                CombinedAssignment(
                    glass_id=item.id,
                    glass_label=item.label,
                    assigned_roll_width_m=best_roll,
                    linear_meters=best_linear_m,
                    film_m2=round(min_item_film_m2, 2),
                    waste_m2=round(item_waste_m2, 2)
                )
            )
            breakdown[best_roll] += best_linear_m
            total_comb_film_m2 += min_item_film_m2

        for w in breakdown:
            breakdown[w] = round(breakdown[w], 2)

        total_comb_linear = round(sum(breakdown.values()), 2)
        total_comb_film_m2 = round(total_comb_film_m2, 2)
        total_comb_waste_m2 = round(max(0.0, total_comb_film_m2 - net_surface_m2), 2)
        comb_waste_pct = round((total_comb_waste_m2 / total_comb_film_m2 * 100.0) if total_comb_film_m2 > 0 else 0.0, 1)

        combined_option = CombinedResult(
            total_linear_meters=total_comb_linear,
            total_film_m2=total_comb_film_m2,
            waste_m2=total_comb_waste_m2,
            waste_percentage=comb_waste_pct,
            breakdown_by_roll=breakdown,
            assignments=assignments
        )

    return QuoteResponse(
        total_net_surface_m2=net_surface_m2,
        comparisons=comparisons,
        combined_option=combined_option,
        settings_used=settings
    )
