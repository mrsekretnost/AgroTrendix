"""Командный интеграционный тест: xlsx-import -> scenario-management (TC-E2E-01)."""

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
XLSX_DIR = ROOT / "modules" / "xlsx-import"
SCENARIO_DIR = ROOT / "modules" / "scenario-management"

for p in (XLSX_DIR, SCENARIO_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from scenario_service import ScenarioInput, ScenarioService  # noqa: E402
from xlsx_importer import XlsxImportService  # noqa: E402


@pytest.fixture
def clean_import_data():
    xlsx_data = XLSX_DIR / "data"
    scen_data = SCENARIO_DIR / "data"
    existed_x = xlsx_data.exists()
    existed_s = scen_data.exists()
    yield
    if not existed_x and xlsx_data.exists():
        shutil.rmtree(xlsx_data, ignore_errors=True)
    if not existed_s and scen_data.exists():
        shutil.rmtree(scen_data, ignore_errors=True)


@pytest.mark.integration
def test_import_to_scenario_integration(clean_import_data):
    """TC-E2E-01: импорт котировки из XLSX и сохранение сценария на её основе."""
    import_result = XlsxImportService().import_file(
        XLSX_DIR / "examples" / "rosstat_2016_example.xlsx"
    )
    assert import_result.status == "success"
    assert import_result.records_count == 799

    first_record = import_result.records[0]
    price_per_ton = float(first_record["price_rub"])
    crop_name = str(first_record["product_name"])

    service = ScenarioService()
    saved = service.create_and_save_scenario(
        ScenarioInput(
            scenario_name=f"E2E {crop_name}",
            crop_name=crop_name,
            volume_tons=500.0,
            sale_price_per_ton=price_per_ton,
            storage_cost_per_ton=200.0,
            logistics_cost_per_ton=300.0,
            tax_rate_percent=6.0,
        )
    )
    assert saved["status"] == "SAVED"
    assert saved["scenario_id"] == 1
    assert saved["sale_price_per_ton"] == price_per_ton
    assert saved["net_profit_rub"] > 0
