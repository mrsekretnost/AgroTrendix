# -*- coding: utf-8 -*-
"""
Модуль: auth-service (Авторизация пользователей)
Разработчик: Грунина Дарья Игоревна (@iragrunina)
Связанные требования: ФТ-02 (ФТ-03), UC-03, SD-03
"""

import json
import os
from datetime import datetime

# База учетных записей (эмуляция таблицы пользователей)
USERS = {
    "farmer_ivan": {
        "user_id": 1,
        "password": "AgroPass2026",
        "role": "farmer",
        "display_name": "Иван Сергеевич (КФХ Нива)",
    },
    "analyst_olga": {
        "user_id": 2,
        "password": "TrendixAnalyst!",
        "role": "analyst",
        "display_name": "Ольга Смирнова (Аналитик)",
    },
    "admin": {
        "user_id": 3,
        "password": "AdminSecure999",
        "role": "administrator",
        "display_name": "Администратор системы",
    },
}


def login_user(login, password):
    """Авторизация пользователя по логину и паролю."""
    login = login.strip()
    password = password.strip()

    # Поток A2: обязательные поля пусты
    if login == "" or password == "":
        raise ValueError("Ошибка A2: обязательные поля пусты. Заполните логин и пароль.")

    # Поток A1: неверный логин или пароль
    if login not in USERS or USERS[login]["password"] != password:
        raise ValueError("Ошибка A1: неверный логин или пароль (ошибка аутентификации).")

    user = USERS[login]
    result = {
        "authorized_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user_id": user["user_id"],
        "login": login,
        "display_name": user["display_name"],
        "role": user["role"],
        "redirect_url": f"/dashboard/{user['role']}",
        "status": "AUTHENTICATED",
    }

    # Сохраняем результат последней авторизации
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, "last_auth.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return result


def run_test(title, login, password):
    print("=" * 64)
    print(f"ТЕСТ: {title}")
    print("-" * 64)
    try:
        res = login_user(login, password)
        print("[СТАТУС: УСПЕШНО]")
        for key, value in res.items():
            print(f"  {key}: {value}")
    except ValueError as err:
        print("[СТАТУС: ОТКЛОНЕНО]")
        print(f"  {err}")
    print("=" * 64 + "\n")


if __name__ == "__main__":
    print("АгроТрендикс — Модуль auth-service (SD-03)")
    print("Разработчик: Грунина Дарья (@iragrunina)\n")

    run_test("Проверка 1. Корректные данные (Основной поток — фермер)", "farmer_ivan", "AgroPass2026")
    run_test("Проверка 2. Неверный пароль (Поток A1 — ошибка аутентификации)", "farmer_ivan", "WrongPassword123")
    run_test("Проверка 3. Граничное значение (Вход с ролью administrator)", "admin", "AdminSecure999")
    run_test("Проверка 4. Поток A2 — обязательные поля пусты", "", "AgroPass2026")
    run_test("Проверка 5. Поток A1 — несуществующий пользователь в БД", "nonexistent_user", "SomePassword")
