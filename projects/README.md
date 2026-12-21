# Прикладной модуль проекта «АгроТрендикс» (`projects/`)

Раздел содержит единую точку входа [`projects/src/app.py`](src/app.py), объединяющую все 5 программных модулей из каталога `modules/` (`auth-service`, `xlsx-import`, `region-price-comparison`, `revenue-calculator`, `scenario-management`).

## Требования
- Python `3.12+` (используется только стандартная библиотека).

## Запуск общего приложения (из корня репозитория)
```powershell
python -m projects.src.app
```
При запуске выполняется сквозной сценарий:
1. Авторизация пользователя (`auth-service`).
2. Пакетный импорт таблицы котировок из `modules/xlsx-import/examples/rosstat_2016_example.xlsx` (`xlsx-import`).
3. Межрегиональное сравнение цен (`region-price-comparison`).
4. Расчёт прогнозируемой выручки (`revenue-calculator`).
5. Создание и сохранение сценария реализации (`scenario-management`).
6. Контрольная проверка перехвата некорректного ввода (`ValueError` при отрицательном объёме).
