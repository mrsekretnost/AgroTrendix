"""Единая точка входа приложения «АгроТрендикс» (ПЗ № 6)."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
MODULES_DIR = ROOT_DIR / "modules"

APP_TITLE = "АгроТрендикс — Платформа мониторинга цен"


def _add_module_path(folder_name: str) -> None:
    module_path = str(MODULES_DIR / folder_name)
    if module_path not in sys.path:
        sys.path.insert(0, module_path)


# --- Точка подключения 1: auth-service (Грунина Д.И.) ---
def handle_auth(login: str, password: str) -> dict:
    raise NotImplementedError("Модуль auth-service ещё не подключён.")


# --- Точка подключения 2: xlsx-import (Шаронова А.И.) ---
def handle_import(file_path: str) -> dict:
    _add_module_path("xlsx-import")
    from xlsx_importer import XlsxImportService

    return XlsxImportService().import_file(file_path).to_dict()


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
) -> dict:
    raise NotImplementedError("Модуль scenario-management ещё не подключён.")


def run_smoke_demo() -> None:
    print(f"=== {APP_TITLE} ===")
    print("Каркас приложения готов к подключению модулей участников.")


if __name__ == "__main__":
    run_smoke_demo()
