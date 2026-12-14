# -*- coding: utf-8 -*-
"""
Модуль: revenue-calculator (Расчет потенциальной выручки)
Разработчик: Волкова Александра Алексеевна (@svaonuaa)
Связанные требования: ФТ-13 (ФТ-04..06), UC-02, SD-02
"""

import json
import os
from datetime import datetime

# База цен по регионам и культурам (руб./т)
PRICES = {
    "Краснодарский край": {
        "Пшеница 3 класс": 14800.0,
        "Кукуруза на зерно": 12900.0,
        "Подсолнечник": 28500.0,
    },
    "Ростовская область": {
        "Пшеница 3 класс": 14200.0,
        "Ячмень фуражный": 11200.0,
    },
    "Белгородская область": {
        "Соя бобы": 34200.0,
        "Сахарная свёкла": 4100.0,
    },
}


def calculate_revenue(region, crop, volume):
    """Расчет потенциальной выручки: проверка полей, поиск цены, умножение."""
    region = region.strip()
    crop = crop.strip()

    # Проверка на пустые поля (поток A1)
    if region == "" or crop == "":
        raise ValueError("Ошибка A1: поля не заполнены. Укажите регион и культуру.")

    # Проверка объема (поток A1)
    if not isinstance(volume, (int, float)) or volume <= 0:
        raise ValueError(f"Ошибка A1: введите положительное число объема партии. Получено: {volume}")

    # Поиск цены в справочнике (поток A2)
    if region not in PRICES or crop not in PRICES[region]:
        raise ValueError(f"Ошибка A2: данные по региону '{region}' и культуре '{crop}' отсутствуют.")

    price = PRICES[region][crop]
    total_revenue = round(volume * price, 2)

    result = {
        "calculated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "region": region,
        "crop": crop,
        "volume_tons": volume,
        "price_per_ton_rub": price,
        "total_revenue_rub": total_revenue,
        "status": "CALCULATED",
    }

    # Сохраняем последний расчет в папку data
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, "last_revenue.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return result


def run_test(title, region, crop, volume):
    print("=" * 64)
    print(f"ТЕСТ: {title}")
    print("-" * 64)
    try:
        res = calculate_revenue(region, crop, volume)
        print("[СТАТУС: УСПЕШНО]")
        for key, value in res.items():
            print(f"  {key}: {value}")
    except ValueError as err:
        print("[СТАТУС: ОТКЛОНЕНО]")
        print(f"  {err}")
    print("=" * 64 + "\n")


if __name__ == "__main__":
    print("АгроТрендикс — Модуль revenue-calculator (SD-02)")
    print("Разработчик: Волкова Александра (@svaonuaa)\n")

    run_test("Проверка 1. Корректные данные (Основной поток)", "Краснодарский край", "Пшеница 3 класс", 1000.0)
    run_test("Проверка 2. Некорректные данные (отрицательный объем)", "Краснодарский край", "Пшеница 3 класс", -250.0)
    run_test("Проверка 3. Граничное значение (минимальный объем 0.01 т)", "Белгородская область", "Соя бобы", 0.01)
    run_test("Проверка 4. Поток A1 — незаполненные обязательные поля", "", "Пшеница 3 класс", 500.0)
    run_test("Проверка 5. Поток A2 — ценовые данные в регионе отсутствуют", "Магаданская область", "Ананасы", 100.0)
