# Архитектура контейнеризации и доставки (`AgroTrendix`, ПЗ № 9)

## 1. Контейнерные образы
- **Рабочий образ (`Dockerfile`):** базируется на `python:3.12-slim`, запускает `python -m projects.src.app` от непривилегированного пользователя `appuser` (`uid 10001`), открывает порт `8000` и проверяет состояние через `HEALTHCHECK` (`GET http://127.0.0.1:8000/health`).
- **Тестовый образ (`Dockerfile.test`):** устанавливает `requirements-dev.txt` (`pytest==9.2.0`) и выполняет полный набор автотестов ПЗ № 8–9 (`python -m pytest -q`).
- **Исключения (`.dockerignore`):** в контекст сборки не передаются `.git`, `.github`, `.venv`, `__pycache__`, `.env`, документация и ручные тесты.

## 2. Хранение данных и отсутствие внешней БД
Ядро модулей (`modules/`) и HTTP-сервис `projects/src/app.py` не используют внешнюю СУБД, поэтому многосервисный Compose с PostgreSQL на текущем этапе не требуется. Для проверки сохранности данных между контейнерами используется именованный том (`docker volume create pz9-demo-data`).

## 3. Доставка и повторный запуск по `digest`
После успешного прогона `verify-image` на `push` в `main` workflow `.github/workflows/docker-delivery.yml` сохраняет проверенный образ в артефакт и публикует его в GHCR:
`ghcr.io/mrsekretnost/agrotrendix:sha-<commit>`

Для воспроизводимого запуска другим участником:
```powershell
docker pull ghcr.io/mrsekretnost/agrotrendix@sha256:<ACTUAL_DIGEST>
docker run -d --name agrotrendix-delivered -p 127.0.0.1:8001:8000 ghcr.io/mrsekretnost/agrotrendix@sha256:<ACTUAL_DIGEST>
curl.exe -i http://127.0.0.1:8001/health
```
