# Архитектура взаимодействия модулей в `projects/src/app.py`

Единая точка входа [`projects/src/app.py`](../src/app.py) подключает все 5 модулей из `modules/` без дублирования кода:

1. **`handle_auth(login, password)`** $\to$ `modules/auth-service/auth_service.py::login_user`  
   Возвращает `dict` с полями `user_id`, `role`, `display_name`, `status="AUTHENTICATED"`.
2. **`handle_import(file_path)`** $\to$ `modules/xlsx-import/xlsx_importer.py::XlsxImportService.import_file`  
   Возвращает `ImportResult.to_dict()`, откуда передаются `product_name` и `price_rub` первой записи.
3. **`handle_compare(crop, regions)`** $\to$ `modules/region-price-comparison/region_price_comparator.py::compare_regions`  
   Возвращает `dict` со сравнением (`max_price_region`, `max_price_rub`, `price_spread_rub`).
4. **`handle_revenue(region, crop, volume)`** $\to$ `modules/revenue-calculator/revenue_calculator.py::calculate_revenue`  
   Возвращает `dict` с `total_revenue_rub` и `status="CALCULATED"`.
5. **`handle_scenario(...)`** $\to$ `modules/scenario-management/scenario_service.py::ScenarioService.create_and_save_scenario`  
   Принимает цену из `xlsx-import` и сохраняет расчёт (`scenario_id`, `net_profit_rub`, `status="SAVED"`).
