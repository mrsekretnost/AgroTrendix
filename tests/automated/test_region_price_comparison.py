"""Автотесты модуля region-price-comparison (ФТ-11, UC-04, SD-04). Автор: Волкова А.П."""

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
def cleanup_comparison_data():
    """Очищает временный каталог data/ после теста."""
    data_dir = MODULE_DIR / "data"
    existed = data_dir.exists()
    yield
    if not existed and data_dir.exists():
        shutil.rmtree(data_dir, ignore_errors=True)


@pytest.mark.smoke
def test_compare_regions_three_regions():
    """TC-CMP-01: сравнение цен по 3 регионам для пшеницы 3 класса."""
    result = compare_regions(
        "Пшеница 3 класс",
        ["Краснодарский край", "Воронежская область", "Ставропольский край"],
    )
    assert result["regions_count"] == 3
    assert result["max_price_region"] == "Краснодарский край"
    assert result["max_price_rub"] == 14800.0
    assert result["price_spread_rub"] == 1100.0


def test_compare_regions_boundary_two_regions():
    """TC-CMP-04: граничное минимальное количество регионов (ровно 2)."""
    result = compare_regions("Подсолнечник", ["Краснодарский край", "Воронежская область"])
    assert result["regions_count"] == 2
    assert result["price_spread_rub"] == 1300.0


@pytest.mark.parametrize(
    "crop,regions,err_fragment",
    [
        ("Пшеница 3 класс", ["Краснодарский край"], "Ошибка A1"),                     # TC-CMP-02
        ("Пшеница 3 класс", ["Краснодарский край", "Краснодарский край"], "Ошибка A1"),  # TC-CMP-03
        ("", ["Краснодарский край", "Воронежская область"], "укажите наименование"),     # TC-CMP-05
        ("Авокадо тропическое", ["Краснодарский край", "Воронежская область"], "Ошибка A2"),  # TC-CMP-06
    ],
)
def test_compare_regions_rejects_invalid_inputs(crop, regions, err_fragment):
    """Негативные проверки для альтернативных потоков A1 и A2."""
    with pytest.raises(ValueError, match=err_fragment):
        compare_regions(crop, regions)
