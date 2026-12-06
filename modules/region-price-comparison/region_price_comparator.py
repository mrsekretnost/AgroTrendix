# -*- coding: utf-8 -*-
"""
Модуль: region-price-comparison (Сравнение цен по регионам)
Разработчик: Даудов Абдурахман Ибрагимович (@unnq0)
Связанные требования: ФТ-11, UC-04, SD-04
"""

import json
import os
from datetime import datetime

# Справочник средних цен по регионам (руб./т)
PRICES_BY_REGION = {
    "Краснодарский край": {
        "Пшеница 3 класс": 14800.0,
        "Кукуруза": 12900.0,
        "Подсолнечник": 28500.0,
    },
    "Ростовская область": {
        "Пшеница 3 класс": 14100.0,
        "Кукуруза": 12400.0,
        "Подсолнечник": 27900.0,
    },
    "Ставропольский край": {
        "Пшеница 3 класс": 14350.0,
        "Кукуруза": 12600.0,
        "Подсолнечник": 28100.0,
    },
    "Воронежская область": {
        "Пшеница 3 класс": 13700.0,
        "Кукуруза": 12100.0,
        "Подсолнечник": 27200.0,
    },
}


def compare_regions(crop, regions):
    """Сравнение цен на выбранную культуру по списку регионов."""
    crop = crop.strip()
    if crop == "":
        raise ValueError("Ошибка: укажите наименование сельскохозяйственной культуры.")

    # Убираем дубликаты и пустые строки
    unique_regions = []
    for r in regions:
        r_clean = r.strip()
        if r_clean != "" and r_clean not in unique_regions:
            unique_regions.append(r_clean)

    # Поток A1: выбрано менее двух регионов
    if len(unique_regions) < 2:
        raise ValueError(f"Ошибка A1: выберите минимум два региона для сравнения. Передано: {len(unique_regions)}")

    # Собираем цены по регионам
    found = []
    for reg in unique_regions:
        if reg in PRICES_BY_REGION and crop in PRICES_BY_REGION[reg]:
            found.append({
                "region": reg,
                "price_rub_per_ton": PRICES_BY_REGION[reg][crop],
            })

    # Поток A2: данные отсутствуют
    if len(found) < 2:
        raise ValueError(f"Ошибка A2: нет данных для сравнения по культуре '{crop}' в выбранных регионах.")

    # Сортируем по цене от большей к меньшей
    found.sort(key=lambda item: item["price_rub_per_ton"], reverse=True)

    max_item = found[0]
    min_item = found[-1]
    spread = round(max_item["price_rub_per_ton"] - min_item["price_rub_per_ton"], 2)
    avg_price = round(sum(item["price_rub_per_ton"] for item in found) / len(found), 2)

    result = {
        "comparison_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "crop": crop,
        "regions_count": len(found),
        "max_price_region": max_item["region"],
        "max_price_rub": max_item["price_rub_per_ton"],
        "min_price_region": min_item["region"],
        "min_price_rub": min_item["price_rub_per_ton"],
        "price_spread_rub": spread,
        "average_price_rub": avg_price,
        "comparison_table": found,
        "status": "COMPARED",
    }

    # Сохраняем результат в папку data
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, "last_comparison.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return result


def run_test(title, crop, regions):
    print("=" * 64)
    print(f"ТЕСТ: {title}")
    print("-" * 64)
    try:
        res = compare_regions(crop, regions)
        print("[СТАТУС: УСПЕШНО]")
        for key, value in res.items():
            if key == "comparison_table":
                print("  comparison_table:")
                for row in value:
                    print(f"    - {row['region']}: {row['price_rub_per_ton']} руб./т")
            else:
                print(f"  {key}: {value}")
    except ValueError as err:
        print("[СТАТУС: ОТКЛОНЕНО]")
        print(f"  {err}")
    print("=" * 64 + "\n")


if __name__ == "__main__":
    print("АгроТрендикс — Модуль region-price-comparison (SD-04)")
    print("Разработчик: Даудов Абдурахман (@unnq0)\n")

    run_test("Проверка 1. Корректные данные (Основной поток — 3 региона)", "Пшеница 3 класс", ["Краснодарский край", "Ростовская область", "Ставропольский край"])
    run_test("Проверка 2. Некорректные данные (пустая культура)", "", ["Краснодарский край", "Ростовская область"])
    run_test("Проверка 3. Граничное значение (ровно два региона)", "Подсолнечник", ["Краснодарский край", "Воронежская область"])
    run_test("Проверка 4. Поток A1 — выбрано менее двух регионов", "Кукуруза", ["Краснодарский край"])
    run_test("Проверка 5. Поток A2 — данные для сравнения отсутствуют", "Авокадо тропическое", ["Краснодарский край", "Ростовская область"])
