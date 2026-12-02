# Treasury

Treasury — full-stack веб-приложение для персонального учёта финансов. Оно объединяет доходы, расходы, категории, бюджеты и электронные чеки в одном интерфейсе, а также предоставляет административные функции и справочную информацию о курсах валют.

## Возможности

- учёт доходов и расходов по пользовательским категориям;
- ведение планового и фактического бюджета с поиском по периодам;
- загрузка, просмотр и удаление чеков в объектном хранилище;
- JWT-аутентификация с access- и refresh-токенами;
- разграничение доступа для пользователей и администраторов;
- административная статистика и управление ролями;
- получение курсов USD, EUR и CNY к RUB через Alpha Vantage.

## Статус требований

Полные формулировки требований, пользовательские сценарии, модели системы, признаки выполнения и ограничения приведены в [docs/01-requirements.md](docs/01-requirements.md). Таблица обновляется в следующих работах.

| ID | Краткая формулировка | Приоритет | Состояние | Проверка ЛР6 |
| --- | --- | --- | --- | --- |
| FR-1 | Регистрация, вход и выход | Обязательно в этом семестре | Уже есть | Проверено |
| FR-2 | Управление своими категориями | Обязательно в этом семестре | Уже есть | Проверено |
| FR-3 | Учёт доходов | Обязательно в этом семестре | Уже есть | Проверено |
| FR-4 | Учёт расходов | Обязательно в этом семестре | Уже есть | Проверено |
| FR-5 | Плановый и фактический бюджет | Обязательно в этом семестре | Уже есть | Проверено |
| FR-6 | Загрузка, просмотр и удаление своих чеков | Обязательно в этом семестре | Уже есть | Проверено |
| FR-7 | Курсы валют | Желательно | Нужно доработать | Не входит в обязательный выпуск |
| FR-8 | Управление пользователями и ролями | Обязательно в этом семестре | Уже есть | Проверено |
| FR-9 | Административная статистика | Обязательно в этом семестре | Уже есть | Проверено, включая CR-1 ЛР5 |
| FR-10 | Восстановление пароля по email | Потом | Нужно сделать | Вне объёма семестра |

Проверки с конкретными входными данными и ручными шагами приведены в [таблице тестирования обязательных требований](docs/04-testing.md). Итоговый протокол и найденные исправления — в [отчёте о проверке выпуска ЛР6](docs/04-release-verification.md).

Проект находится в активной разработке. Паспорт и границы проекта описаны в [docs/00-project.md](docs/00-project.md), требования к функционалу и ограничения — в [docs/01-requirements.md](docs/01-requirements.md).

Инженерные практики, контейнерный запуск и CI описаны в [паспорте проекта](docs/00-project.md).

## Технологии

**Frontend:** React 19.2.4, TypeScript 5.9.3, Vite 7.1.14, React Router, Axios, Vitest, Testing Library.

**Backend:** Python 3.12.15, FastAPI, Pydantic, SQLAlchemy 2, Alembic, PyJWT, pytest.

**Инфраструктура:** PostgreSQL 15, MinIO-совместимое S3-хранилище, Nginx, Docker Compose, GitHub Actions.

## Закреплённые версии инструментов

| Компонент | Версия |
| --- | --- |
| Python | 3.12.15 |
| Node.js | 20.20.2 |
| npm | 10.8.2 |
| TypeScript | 5.9.3 |
| Vite / Rolldown Vite | 7.1.14 |
| PostgreSQL | 15.19 |
| Nginx | 1.27.5 |
| Silo (MinIO-compatible) | RELEASE.2026-09-16T00-00-00Z |
| Docker Engine | 28.0.1 (проверенная версия) |
| Docker Compose | 2.33.1 (проверенная версия) |

## Структура репозитория

```text
.
├── docs/
│   ├── diagrams/
│   │   ├── *.puml
│   │   └── *.png
│   ├── 00-project.md
│   ├── 01-requirements.md
│   ├── 02-validation.md
│   └── 03-architecture.md
├── src/
│   ├── backend/
│   │   └── app/
│   └── frontend/
│       └── src/
├── tests/
│   ├── backend/
│   └── frontend/
├── CHANGELOG.md
├── README.md
└── docker-compose.yaml
```

## Быстрый запуск через Docker

### Требования

- Docker Engine 28.0.1 или совместимая версия;
- Docker Compose 2.33.1 или совместимая версия;
- свободные порты `8000`, `8080`, `9000` и `9001`.

### Запуск

Все команды выполняются из корня репозитория, где находится `docker-compose.yaml`. Перед первым запуском можно проверить файл без создания контейнеров:

```powershell
docker compose config --quiet
```

Доступны два режима.

**1. Автотесты задачи 1 ЛР4:**

```powershell
docker compose run --build --rm -T tests
```

Признак успеха — итоговая строка `38 passed`, самостоятельное завершение команды с кодом `0` и удаление одноразового контейнера. При ошибке pytest команда возвращает ненулевой код. Integration-тесты используют отдельный временный PostgreSQL через Testcontainers, поэтому Docker socket должен быть доступен Docker Compose; штатный том приложения тестами не используется.

GitHub Actions выполняет ту же команду без `continue-on-error`: ненулевой код контейнера автоматически переводит CI-шаг и backend job в состояние failed. Отдельная дополнительная проверка ЛР4 — Black для `tests/backend/integration/test_expense.py` — сохранена.

**2. Штатный запуск приложения:**

```powershell
docker compose up --build app
```

Compose собирает образы из текущих исходников, ожидает готовности PostgreSQL и S3-хранилища, применяет миграции и запускает backend и frontend. Признак успеха — сервисы `postgres`, `minio`, `backend` и `app` получают состояние `healthy`, в журнале `app` появляется `Configuration complete; ready for start up`, а адрес <http://localhost:8080/welcome> открывает приветственную страницу. Команда остаётся в foreground до нажатия `Ctrl+C`.

Compose содержит безопасные для локальной демонстрации значения по умолчанию, поэтому `.env` не обязателен. Для недемонстрационного окружения создайте его из `.env.example` и обязательно замените `DB_PASSWORD`, `JWT_SECRET_KEY` и `MINIO_PASSWORD`; для курсов валют добавьте `ALPHA_VANTAGE_API_KEY`.

После запуска также доступны:

- Swagger UI: <http://localhost:8000/docs>;
- проверка API: <http://localhost:8000/health>;
- консоль объектного хранилища: <http://localhost:9001>.

Сервис `app` выполняет штатную команду Nginx и раздаёт собранный frontend. Его локальные зависимости описаны в том же Compose-файле: `backend` выполняет миграции Alembic и запускает Uvicorn, а PostgreSQL и S3-совместимое хранилище работают отдельными сервисами. Backend запускается только после успешных проверок готовности базы данных и хранилища; `app` ожидает готовности backend. Остановить приложение можно командой `docker compose down`. Команда `docker compose down -v` дополнительно удаляет локальные данные PostgreSQL и объектного хранилища.

> Миграция создаёт демонстрационную учётную запись `admin@treasury.com` с паролем `pass1234`. Она предназначена только для локальной разработки и должна быть заменена перед публичным развёртыванием.

### Контейнерные автотесты

Из чистой копии репозитория автотесты задачи 1 ЛР4 запускаются одной командой через тот же `docker-compose.yaml`; локальный Python не требуется:

```powershell
docker compose run --build --rm -T tests
```

Одноразовый сервис `tests` выполняет команду ЛР4 `python -m pytest -c src/backend/pytest.ini -q tests/backend/unit tests/backend/integration`. Pytest выводит итоговую сводку и возвращает код `0` только при успешном прохождении всех тестов. Integration-тесты создают отдельный временный PostgreSQL-контейнер через Testcontainers, пересоздают в нём схему и удаляют его после прогона; том штатной базы приложения к `tests` не подключается.

При необходимости отдельный backend-файл можно запустить через тот же сервис:

```powershell
docker compose run --build --rm -T tests python -m pytest -c src/backend/pytest.ini tests/backend/integration/test_category.py -v
```

Тестовый контейнер удаляется параметром `--rm`; ошибка теста или запуска возвращает ненулевой код.

## Локальная разработка

### Frontend

```powershell
Set-Location src/frontend
npm ci
$env:VITE_BASE_API_URL = "http://localhost:8000/api"
npm run dev
```

### Backend

Создайте `src/backend/app/.env` на основе корневого `.env.example`, указав доступные локально PostgreSQL и MinIO. Затем:

```powershell
Set-Location src/backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.prod.txt
Set-Location app
alembic -c alembic.ini upgrade head
uvicorn main:app --reload
```

## Проверки

Матрица для выборочной проверки любого обязательного требования на защите приведена в разделе [«Матрица проверки обязательных требований на защите»](docs/01-requirements.md#матрица-проверки-обязательных-требований-на-защите).

Frontend:

```powershell
Set-Location src/frontend
npm run lint
npm run test:run
npm run build
```

Backend:

```powershell
python -m pip install -r src/backend/requirements.ci.txt
python -m black --config src/backend/.black --check src/backend/app tests/backend
python -m flake8 --config src/backend/.flake8 src/backend/app
python -m pytest -c src/backend/pytest.ini tests/backend/unit tests/backend/integration
```

Интеграционные тесты используют Testcontainers, поэтому для них должен быть запущен Docker.

Только тесты контракта операции `POST /api/expenses` из лабораторной работы 3:

```powershell
python -m pytest -c src/backend/pytest.ini tests/backend/integration/test_expense.py -v
```

Результат проверки на машине другого человека.
25.10.2026; ОС Windows
Успешно выполнен запуск, авторизация, создание нового элемента, удаление элемента.

## Конфигурация

Основные переменные перечислены в [.env.example](.env.example): параметры PostgreSQL, JWT, объектного хранилища, Alpha Vantage, CORS и публичного URL. Секреты не должны попадать в Git.

## Воспроизводимость окружения

- версии Python и Node.js закреплены в [.tool-versions](.tool-versions), Dockerfile и CI;
- версия npm закреплена полями `packageManager` и `engines` в `src/frontend/package.json`;
- frontend-зависимости записаны без диапазонов версий и зафиксированы `package-lock.json`;
- backend-зависимости зафиксированы оператором `==` в `requirements.prod.txt` и `requirements.ci.txt`;
- базовые Docker-образы закреплены одновременно точным тегом и digest.

## Лицензия

Проект распространяется на условиях проприетарной лицензии. См. файл [LICENSE](LICENSE).
