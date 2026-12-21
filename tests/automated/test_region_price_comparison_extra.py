"""Дополнительные автотесты модуля region-price-comparison (ФТ-11, UC-04). Автор: Грунина Д.И."""

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE_DIR = ROOT / "modules" / "region-price-comparison"

if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from region_price_comparator import compare_regions  # noqa: E402


@pytest.fixture(autouse=True)
def cleanup_comparison_data_extra():
    data_dir = MODULE_DIR / "data"
    existed = data_dir.exists()
    yield
    if not existed and data_dir.exists():
        shutil.rmtree(data_dir, ignore_errors=True)


@pytest.mark.smoke
def test_compare_all_four_regions_corn():
    """TC-GRN-01: выборка сразу по всем 4 регионам справочника для кукурузы."""
    result = compare_regions(
        "Кукуруза",
        ["Краснодарский край", "Ростовская область", "Ставропольский край", "Воронежская область"],
    )
    assert result["regions_count"] == 4
    assert result["max_price_region"] == "Краснодарский край"
    assert result["average_price_rub"] == 12500.0


def test_compare_regions_strips_whitespace():
    """TC-GRN-02: очистка лишних пробелов вокруг названий регионов."""
    result = compare_regions(
        "Пшеница 3 класс",
        ["  Краснодарский край  ", "  Ростовская область "],
    )
    assert result["regions_count"] == 2
    assert result["average_price_rub"] == 14450.0


@pytest.mark.parametrize(
    "crop,regions,err_fragment",
    [
        ("Пшеница 3 класс", ["", "   "], "Ошибка A1"),                              # TC-GRN-03
        ("Ячмень кормовой", ["Краснодарский край", "Магаданская область"], "Ошибка A2"),  # TC-GRN-04
        ("   ", ["Краснодарский край", "Ростовская область"], "укажите наименование"),  # TC-GRN-05
    ],
)
def test_compare_regions_extra_negative_cases(crop, regions, err_fragment):
    """Негативные проверки нормализации пробелов и потоков A1/A2."""
    with pytest.raises(ValueError, match=err_fragment):
        compare_regions(crop, regions)
