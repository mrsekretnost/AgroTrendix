"""Единая точка входа приложения «АгроТрендикс» (ПЗ № 6)."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
MODULES_DIR = ROOT_DIR / "modules"

APP_TITLE = "АгроТрендикс — Главное меню"


def _add_module_path(folder_name: str) -> None:
    module_path = str(MODULES_DIR / folder_name)
    if module_path not in sys.path:
        sys.path.insert(0, module_path)


# --- Точка подключения 1: auth-service (Грунина Д.И.) ---
def handle_auth(login: str, password: str) -> dict:
    raise NotImplementedError("Модуль auth-service ещё не подключён.")


# --- Точка подключения 2: xlsx-import (Шаронова А.И.) ---
def handle_import(file_path: str) -> dict:
    raise NotImplementedError("Модуль xlsx-import ещё не подключён.")


# --- Точка подключения 3: region-price-comparison (Даудов Д.Г.) ---
def handle_compare(crop: str, regions: list[str]) -> dict:
    raise NotImplementedError("Модуль region-price-comparison ещё не подключён.")


# --- Точка подключения 4: revenue-calculator (Волкова А.А.) ---
def handle_revenue(region: str, crop: str, volume: float) -> dict:
    raise NotImplementedError("Модуль revenue-calculator ещё не подключён.")


# --- Точка подключения 5: scenario-management и сквозной сценарий (Талибов А.Ю.) ---
def handle_scenario(
    scenario_name: str,
    crop_name: str,
    volume_tons: float,
    sale_price_per_ton: float,
    storage_cost_per_ton: float = 200.0,
    logistics_cost_per_ton: float = 300.0,
) -> dict:
    _add_module_path("scenario-management")
    from scenario_service import ScenarioInput, ScenarioService

    service = ScenarioService()
    return service.create_and_save_scenario(
        ScenarioInput(
            scenario_name=scenario_name,
            crop_name=crop_name,
            volume_tons=volume_tons,
            sale_price_per_ton=sale_price_per_ton,
            storage_cost_per_ton=storage_cost_per_ton,
            logistics_cost_per_ton=logistics_cost_per_ton,
        )
    )


def run_smoke_demo() -> None:
    print(f"=== {APP_TITLE} ===")
    auth = handle_auth("farmer_ivan", "AgroPass2026")
    print(f"[1/5] Авторизация: {auth['display_name']} ({auth['role']})")

    xlsx_path = MODULES_DIR / "xlsx-import" / "examples" / "rosstat_2016_example.xlsx"
    imp = handle_import(str(xlsx_path))
    first_rec = imp["records"][0]
    print(f"[2/5] Импорт XLSX: {imp['records_count']} записей, первая цена = {first_rec['price_rub']} руб./т")

    cmp_res = handle_compare("Пшеница 3 класс", ["Краснодарский край", "Воронежская область"])
    print(f"[3/5] Сравнение цен: лидер {cmp_res['max_price_region']} ({cmp_res['max_price_rub']} руб./т)")

    rev = handle_revenue("Краснодарский край", "Пшеница 3 класс", 500.0)
    print(f"[4/5] Расчёт выручки (500 т): {rev['total_revenue_rub']} руб.")

    scn = handle_scenario(
        scenario_name="Сбыт пшеницы (интеграция)",
        crop_name=str(first_rec["product_name"]),
        volume_tons=500.0,
        sale_price_per_ton=float(first_rec["price_rub"]),
    )
    print(f"[5/5] Сценарий #{scn['scenario_id']} ({scn['status']}): чистая прибыль = {scn['net_profit_rub']} руб.")

    try:
        handle_revenue("Краснодарский край", "Пшеница 3 класс", -10.0)
    except ValueError as err:
        print(f"[Проверка ошибки] Перехвачено корректно: {err}")


if __name__ == "__main__":
    run_smoke_demo()
