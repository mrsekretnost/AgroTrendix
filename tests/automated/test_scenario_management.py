"""Автотесты модуля scenario-management (ФТ-14, ФТ-18, UC-05, SD-05). Автор: Шаронова А.И."""

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE_DIR = ROOT / "modules" / "scenario-management"

if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from scenario_service import ScenarioInput, ScenarioService  # noqa: E402


@pytest.fixture
def service():
    """Новый изолированный экземпляр ScenarioService в памяти с очисткой data/."""
    data_dir = MODULE_DIR / "data"
    existed = data_dir.exists()
    yield ScenarioService()
    if not existed and data_dir.exists():
        shutil.rmtree(data_dir, ignore_errors=True)


@pytest.mark.smoke
def test_create_and_save_scenario_success(service):
    """TC-SCN-01: успешный расчёт и сохранение сценария реализации."""
    data = ScenarioInput(
        scenario_name="Сбыт пшеницы 3 класса Элеватор-Юг",
        crop_name="Пшеница 3 класс",
        volume_tons=500.0,
        sale_price_per_ton=14500.0,
        storage_cost_per_ton=300.0,
        logistics_cost_per_ton=400.0,
        tax_rate_percent=6.0,
    )
    result = service.create_and_save_scenario(data)
    assert result["status"] == "SAVED"
    assert result["scenario_id"] == 1
    assert result["net_profit_rub"] == 6486000.0


def test_create_scenario_boundary_min_volume(service):
    """TC-SCN-04: граничный минимальный объём 0.01 т."""
    data = ScenarioInput(
        scenario_name="Минимальный объём сои",
        crop_name="Соя бобы",
        volume_tons=0.01,
        sale_price_per_ton=35000.0,
        tax_rate_percent=0.0,
    )
    result = service.create_and_save_scenario(data)
    assert result["status"] == "SAVED"
    assert result["net_profit_rub"] == 350.0


def test_create_scenario_boundary_min_name_length(service):
    """Граничная минимальная допустимая длина наименования (ровно 3 символа)."""
    data = ScenarioInput(
        scenario_name="АБВ",
        crop_name="Пшеница 3 класс",
        volume_tons=10.0,
        sale_price_per_ton=14500.0,
    )
    result = service.create_and_save_scenario(data)
    assert result["status"] == "SAVED"
    assert result["scenario_name"] == "АБВ"


@pytest.mark.parametrize(
    "scenario_name,volume,err_fragment",
    [
        ("", 500.0, "Ошибка A1"),      # TC-SCN-02 (пустое наименование)
        ("АБ", 500.0, "Ошибка A1"),    # TC-SCN-03 (длина < 3 символов)
        ("Тест", -100.0, "объем"),     # TC-SCN-05 (отрицательный объём)
    ],
)
def test_create_scenario_validation_errors(service, scenario_name, volume, err_fragment):
    """Негативные проверки валидации параметров сценария."""
    data = ScenarioInput(
        scenario_name=scenario_name,
        crop_name="Пшеница 3 класс",
        volume_tons=volume,
        sale_price_per_ton=14500.0,
    )
    with pytest.raises(ValueError, match=err_fragment):
        service.create_and_save_scenario(data)


def test_create_scenario_db_failure():
    """TC-SCN-06: альтернативный поток A2 (ошибка сохранения в БД)."""
    failing_service = ScenarioService(simulate_db_error=True)
    data = ScenarioInput(
        scenario_name="Сбой записи",
        crop_name="Пшеница 3 класс",
        volume_tons=100.0,
        sale_price_per_ton=14500.0,
    )
    with pytest.raises(RuntimeError, match="Ошибка A2"):
        failing_service.create_and_save_scenario(data)
