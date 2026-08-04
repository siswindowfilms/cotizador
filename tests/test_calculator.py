import pytest
from app.engine.schemas import GlassItem, CalculationSettings
from app.engine.calculator import (
    calculate_net_glass_surface,
    generate_strips_for_item,
    calculate_quote
)


def test_net_glass_surface():
    items = [
        GlassItem(id="1", label="V1", width_cm=100, height_cm=100, quantity=2),  # 2 m2
        GlassItem(id="2", label="V2", width_cm=150, height_cm=200, quantity=1),  # 3 m2
    ]
    assert calculate_net_glass_surface(items) == 5.0


def test_tolerance_added_only_to_cut_length():
    item = GlassItem(id="1", label="V1", width_cm=100, height_cm=150, quantity=1, orientation="fixed_horizontal")
    # Roll width 1.52m (152cm). Glass width 100cm <= 152cm. Cut length is height 150cm.
    # Tolerance 2.5cm added ONLY to cut length (150 + 2.5 = 152.5 cm).
    strips = generate_strips_for_item(
        item=item,
        roll_width_cm=152.0,
        cut_tolerance_cm=2.5,
        overlap_cm=2.0
    )
    assert len(strips) == 1
    assert strips[0].strip_width_cm == 100.0
    assert strips[0].cut_length_cm == 152.5  # 150 + 2.5


def test_splicing_with_overlap():
    # Glass width 200cm exceeds roll width 152cm
    item = GlassItem(id="1", label="V1", width_cm=200, height_cm=100, quantity=1, orientation="fixed_horizontal", allow_splicing=True)
    strips = generate_strips_for_item(
        item=item,
        roll_width_cm=152.0,
        cut_tolerance_cm=2.0,
        overlap_cm=2.0
    )
    # Strip 1 takes 152cm
    # Remainder: 200 - 152 = 48cm. Strip 2 needs 48 + overlap 2cm = 50cm <= 152cm.
    assert len(strips) == 2
    assert strips[0].strip_width_cm == 152.0
    assert strips[0].is_spliced is True
    assert strips[1].strip_width_cm == 50.0


def test_quote_comparison():
    items = [
        GlassItem(id="1", label="Ventana A", width_cm=120, height_cm=120, quantity=4)
    ]
    settings = CalculationSettings(
        roll_widths_m=[0.91, 1.22, 1.52],
        cut_tolerance_cm=2.0,
        overlap_cm=2.0,
        combine_rolls=True
    )
    result = calculate_quote(items, settings)
    assert result.total_net_surface_m2 == pytest.approx(5.76, 0.01)
    assert len(result.comparisons) == 3
