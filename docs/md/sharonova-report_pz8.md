# Индивидуальный отчёт по практическому заданию № 8

**Дисциплина:** Программная инженерия  

**Проект:** Информационно-аналитическое веб-приложение «АгроТрендикс» (AgroTrendix)  

**Тема:** Автоматизированное тестирование и непрерывная интеграция (CI)  

**Студентка:** Шаронова Александра Ивановна (группа Д-Э25-24, `@Jaso505`)  

**Учебное заведение:** ФГБОУ ВО РГАУ - МСХА имени К.А. Тимирязева  

**Институт / Кафедра:** Институт экономики и управления АПК / Кафедра статистики и кибернетики  

**Год:** Москва, 2026  

## **1. Индивидуальная задача**

В рамках ПЗ № 8 выполнены автоматизация тест-кейсов модуля `modules/scenario-management/scenario_service.py` (`ФТ-14`, `ФТ-18`, `UC-05`, `SD-05`), разработка командного интеграционного теста (`xlsx-import` $\to$ `scenario-management`), настройка трёх workflow GitHub Actions и обновление `../../CONTRIBUTING.md` на базе версии `main` (`472851d`, полный хеш уточняется при финальной публикации). Конфигурация `pytest.ini` (строгие маркеры `smoke`, `integration`) и `requirements-dev.txt` (`pytest==9.2.0`) подготовлены в пакете QA-инженера (`04_daudov`).

## **2. Связь ручных и автоматизированных проверок**

| Ручной TC / ФТ | Проверяемая ситуация | Автоматизированный тест | Маркер |
| :--- | :--- | :--- | :--- |
| `TC-SCN-01` / ФТ-14, ФТ-18 | Успешный расчёт и сохранение сценария | `test_create_and_save_scenario_success` | `smoke` |
| `TC-SCN-04` / ФТ-14 | Граничный минимальный объём `0.01` т | `test_create_scenario_boundary_min_volume` | — |
| `TC-SCN-03` (граница) / ФТ-14 | Граничная длина наименования (`3` символа) | `test_create_scenario_boundary_min_name_length` | — |
| `TC-SCN-02` / ФТ-14 | Пустое наименование сценария (A1) | `test_create_scenario_validation_errors[...]` | — |
| `TC-SCN-03` / ФТ-14 | Длина наименования `2` символа (A1) | `test_create_scenario_validation_errors[...]` | — |
| `TC-SCN-05` / ФТ-14 | Отрицательный объём `-100.0` | `test_create_scenario_validation_errors[...]` | — |
| `TC-SCN-06` / ФТ-18 | Сбой записи в БД (поток A2) | `test_create_scenario_db_failure` | — |
| `TC-E2E-01` / ФТ-20, ФТ-14 | Импорт XLSX $\to$ сохранение сценария | `test_import_to_scenario_integration` | `integration` |

## **3. Конфигурация CI (GitHub Actions)**

- **`../../.github/workflows/features.yml`:** запускается при `push` в `feature/**`, выполняет `python -m pytest -m "not smoke" -q` (Python `3.12` на `ubuntu-latest`).
- **`../../.github/workflows/pr.yml`:** запускается при `pull_request` в `main` (job `quality`), выполняет полный прогон `python -m pytest -q`.
- **`../../.github/workflows/smoke.yml`:** запускается при `push` в `main`, выполняет `python -m pytest -m smoke -q`.

## **4. Журнал проверок и результаты прогона**

| Событие / набор | Окружение / ссылка | Статус и результат |
| :--- | :--- | :--- |
| Локальный полный запуск | Windows 11, Python `3.13.14`, `pytest==9.2.0` | **Passed**: `8` собственных проверок (`7` в `test_scenario_management.py` + `1` в `test_integration_e2e.py`) в составе общего набора команды (`30 passed`; `5 smoke`, `25 not smoke`, `1 integration`) |
| `push` в `feature/**` | GitHub Actions (`ubuntu-latest`, Python `3.12`) | Запланировано после слияния ПЗ № 7 в `main` |
| `PR` в `main`: отказ и повторный запуск | Ветка `feature/ci-failure-demo` $\to$ `PR quality` | Запланировано после включения CI в GitHub |
| `push` в `main`: `smoke` | GitHub Actions (`Smoke main`) | Запланировано после слияния в `main` |

Размещены артефакты: `.github/workflows/{features,pr,smoke}.yml`, `../../CONTRIBUTING.md`, `tests/automated/test_scenario_management.py`, `tests/automated/test_integration_e2e.py`, `docs/md/sharonova/sharonova-report_pz8.md`, `../../doc/sharonova-report_pz8.docx`.
