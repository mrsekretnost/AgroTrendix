"""
Модуль: scenario-management — Создание и сохранение сценария реализации
Проект: AgroTrendix
Разработчик: Талибов Артём Юрьевич (@mr_sekretnost)
Версия Python: 3.12.x (только стандартная библиотека)

Связанные проектные материалы:
- ФТ-14 — Сохранение параметров сценария реализации.
- ФТ-18 — Присвоение сценарию идентификатора и статуса сохранения.
- UC-05 — «Создание сценария реализации».
- SD-05 — «Создание сценария реализации» (основной поток, A1, A2).
"""

import sys
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional
from datetime import datetime


@dataclass
class ScenarioInput:
    """Входные параметры партии и сценария реализации."""
    scenario_name: str
    crop_name: str
    volume_tons: float
    sale_price_per_ton: float
    storage_cost_per_ton: float = 0.0
    logistics_cost_per_ton: float = 0.0
    tax_rate_percent: float = 6.0  # ЕСХН 6%


class ScenarioService:
    """Сервис формирования и сохранения сценария реализации (SD-05)."""

    def __init__(self, simulate_db_error: bool = False):
        self._scenarios_storage: Dict[int, Dict[str, Any]] = {}
        self._next_id: int = 1
        self._simulate_db_error = simulate_db_error

    def validate_inputs(self, data: ScenarioInput) -> None:
        """Валидация входных данных."""
        # Альтернативный поток A1: наименование сценария не заполнено
        if not data.scenario_name or not data.scenario_name.strip():
            raise ValueError("Ошибка A1: укажите наименование сценария (поле не заполнено).")

        if len(data.scenario_name.strip()) < 3:
            raise ValueError("Ошибка A1: наименование сценария слишком короткое (минимум 3 символа).")

        if not data.crop_name or not data.crop_name.strip():
            raise ValueError("Ошибка валидации: не указано наименование сельскохозяйственной культуры.")

        if data.volume_tons <= 0:
            raise ValueError(f"Ошибка валидации: объем партии должен быть строго положительным. Получено: {data.volume_tons}")

        if data.sale_price_per_ton <= 0:
            raise ValueError(f"Ошибка валидации: цена реализации должна быть строго больше нуля. Получено: {data.sale_price_per_ton}")

        if data.storage_cost_per_ton < 0 or data.logistics_cost_per_ton < 0:
            raise ValueError("Ошибка валидации: затраты на хранение и перевозку не могут быть отрицательными.")

        if not (0.0 <= data.tax_rate_percent <= 50.0):
            raise ValueError("Ошибка валидации: ставка налога должна быть в диапазоне от 0% до 50%.")

    def create_and_save_scenario(self, data: ScenarioInput) -> Dict[str, Any]:
        """
        Основной поток SD-05: проверка, экономический расчет и сохранение.
        """
        # 1. Проверка валидности параметров
        self.validate_inputs(data)

        # 2. Экономический расчет показателей партии
        gross_revenue = round(data.volume_tons * data.sale_price_per_ton, 2)
        total_storage = round(data.volume_tons * data.storage_cost_per_ton, 2)
        total_logistics = round(data.volume_tons * data.logistics_cost_per_ton, 2)
        total_costs = round(total_storage + total_logistics, 2)
        
        operating_profit = round(gross_revenue - total_costs, 2)
        tax_amount = round(max(0.0, operating_profit) * (data.tax_rate_percent / 100.0), 2)
        net_profit = round(operating_profit - tax_amount, 2)
        profitability = round((net_profit / gross_revenue * 100.0), 2) if gross_revenue > 0 else 0.0

        # Альтернативный поток A2: ошибка сохранения в базе данных
        if self._simulate_db_error:
            raise RuntimeError("Ошибка A2: ошибка сохранения сценария в базе данных (сбой транзакции).")

        # 3. Сохранение сценария в профиле фермера
        scenario_record = {
            "scenario_id": self._next_id,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "scenario_name": data.scenario_name.strip(),
            "crop_name": data.crop_name.strip(),
            "volume_tons": data.volume_tons,
            "sale_price_per_ton": data.sale_price_per_ton,
            "gross_revenue_rub": gross_revenue,
            "total_costs_rub": total_costs,
            "tax_amount_rub": tax_amount,
            "net_profit_rub": net_profit,
            "profitability_percent": profitability,
            "status": "SAVED"
        }

        self._scenarios_storage[self._next_id] = scenario_record
        self._next_id += 1

        # Сохранение последнего результата в data/last_scenario.json
        data_dir = Path(__file__).resolve().parent / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        with open(data_dir / "last_scenario.json", "w", encoding="utf-8") as f:
            json.dump(scenario_record, f, ensure_ascii=False, indent=2)

        return scenario_record


def execute_check(test_name: str, check_func):
    """Вспомогательная функция вывода теста для демонстрации и скриншотов."""
    print("=" * 68)
    print(f"ТЕСТ: {test_name}")
    print("-" * 68)
    try:
        res = check_func()
        print("[СТАТУС: УСПЕШНО]")
        if isinstance(res, dict):
            for k, v in res.items():
                print(f"  {k}: {v}")
    except (ValueError, RuntimeError) as e:
        print("[СТАТУС: ОТКЛОНЕНО]")
        print(f"  Сообщение об ошибке: {e}")
    print("=" * 68 + "\n")


def run_checks_for_report():
    """Запуск 5 сценариев для формирования отчета и фиксации результатов."""
    print("АгроТрендикс — Модуль scenario-management (SD-05)")
    print("Разработчик: Талибов Артём (@mr_sekretnost)\n")

    # Проверка 1: Корректные данные (Основной поток)
    def test_success():
        svc = ScenarioService()
        inp = ScenarioInput(
            scenario_name="Сбыт пшеницы 3 класса Элеватор-Юг",
            crop_name="Пшеница 3 класс",
            volume_tons=500.0,
            sale_price_per_ton=14500.0,
            storage_cost_per_ton=250.0,
            logistics_cost_per_ton=450.0,
            tax_rate_percent=6.0
        )
        return svc.create_and_save_scenario(inp)

    # Проверка 2: Некорректный тип / значение (отрицательный объем)
    def test_invalid_data():
        svc = ScenarioService()
        inp = ScenarioInput(
            scenario_name="Партия с ошибкой объема",
            crop_name="Ячмень",
            volume_tons=-100.0,
            sale_price_per_ton=11000.0
        )
        return svc.create_and_save_scenario(inp)

    # Проверка 3: Граничные значения (минимальная партия 0.01 т)
    def test_boundary():
        svc = ScenarioService()
        inp = ScenarioInput(
            scenario_name="Пробная микро-партия сои",
            crop_name="Соя",
            volume_tons=0.01,
            sale_price_per_ton=35000.0,
            storage_cost_per_ton=0.0,
            logistics_cost_per_ton=0.0
        )
        return svc.create_and_save_scenario(inp)

    # Проверка 4: Альтернативный поток A1 (наименование сценария не заполнено)
    def test_flow_a1():
        svc = ScenarioService()
        inp = ScenarioInput(
            scenario_name="",
            crop_name="Кукуруза",
            volume_tons=250.0,
            sale_price_per_ton=12800.0
        )
        return svc.create_and_save_scenario(inp)

    # Проверка 5: Альтернативный поток A2 (ошибка сохранения в базе данных)
    def test_flow_a2():
        svc = ScenarioService(simulate_db_error=True)
        inp = ScenarioInput(
            scenario_name="Сценарий с имитацией отказа СУБД",
            crop_name="Подсолнечник",
            volume_tons=300.0,
            sale_price_per_ton=28000.0
        )
        return svc.create_and_save_scenario(inp)

    execute_check("Проверка 1. Корректные данные (Основной поток)", test_success)
    execute_check("Проверка 2. Некорректные данные (отрицательный объем)", test_invalid_data)
    execute_check("Проверка 3. Граничное значение (микро-партия 0.01 т)", test_boundary)
    execute_check("Проверка 4. Поток A1 — наименование сценария не заполнено", test_flow_a1)
    execute_check("Проверка 5. Поток A2 — ошибка сохранения в базе данных", test_flow_a2)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        run_checks_for_report()
    else:
        run_checks_for_report()
