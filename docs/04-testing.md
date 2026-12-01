# Проверки обязательных функциональных требований

Документ связывает обязательные требования с конкретными проверками. Формулировки и признаки выполнения взяты из [спецификации](01-requirements.md#1-функциональные-требования), пользовательские действия — из связанных US раздела 3.

## Подготовка окружения

Запуск приложения из корня чистой копии репозитория:

```powershell
docker compose up --build
```

Адрес приложения: <http://localhost:8080>. Для административных проверок используется демонстрационная учётная запись `admin@treasury.com` / `pass1234`.

Полный автоматический прогон:

```powershell
docker compose --profile tests run --build --rm tests
```

Только один backend-файл:

```powershell
docker compose --profile tests run --build --rm backend-tests python -m pytest -c src/backend/pytest.ini <путь-к-файлу> -v
```

Остановить приложение после ручной проверки:

```powershell
docker compose down
```

## Таблица проверок

| ID | FR и исход | Исходные данные | Проверка: тест или ручные шаги | Ожидаемый результат по спецификации | Результат |
| --- | --- | --- | --- | --- | --- |
| T-FR1-1 | **FR-1**, успешные регистрация и вход | `new.user@example.com` / `StrongPass123` | Авто: [`test_register_login_and_reject_wrong_password`](../tests/backend/integration/test_user.py). Ручная: 1) открыть `/register`; 2) заполнить email, пароль и подтверждение; 3) нажать «Создать личный кабинет»; 4) войти на `/login`. | Регистрация — `201`; вход — `200`; выданы access- и refresh-токены с ролью `user`; открыт `/main`. | Пройдено |
| T-FR1-2 | **FR-1**, неверный пароль и выход | Зарегистрированный пользователь; неверный пароль `wrong123` | Авто: тот же backend-тест и [`LoginPage.test.tsx`](../tests/frontend/pages/LoginPage/LoginPage.test.tsx). Ручная: 1) попробовать войти с `wrong123`; 2) войти с правильным паролем; 3) нажать кнопку выхода. | Неверный пароль отклонён с `422`, показано «Неверные данные»; после выхода оба токена удалены и открыт `/welcome`. | Пройдено |
| T-FR2-1 | **FR-2**, полный жизненный цикл своей категории | Пользователь `user`; категория расходов `Rent`, новое имя `Housing` | Авто: [`test_edit_and_delete_own_category_with_related_expense`](../tests/backend/integration/test_category.py). Запуск: путь `tests/backend/integration/test_category.py`. Ручная: на `/categories` создать категорию, переименовать и удалить её. | Категория появляется, переименовывается и удаляется; связанный расход получает новое имя, а при удалении категории также удаляется. | Пройдено |
| T-FR2-2 | **FR-2**, запрет изменения чужой категории | Пользователь A владеет категорией `Private category`; пользователь B знает её UUID | Авто: [`test_cannot_edit_or_delete_another_users_category`](../tests/backend/integration/test_category.py). | `PATCH` и `DELETE` от пользователя B возвращают `404`; имя и запись категории A не изменяются. | Пройдено |
| T-FR3-1 | **FR-3**, CRUD, поиск и изоляция доходов | Категория `Salary`; суммы `120000.00` и `125000.00`; текущие год и месяц; второй пользователь с доходом `999.00` | Авто: [`test_income_crud_search_and_user_isolation`](../tests/backend/integration/test_income.py). Ручная: на `/incomes` добавить доход, изменить сумму, найти по категории и периоду, затем удалить; открыть список вторым пользователем. | Поиск возвращает `125000.00`; после удаления доход отсутствует; доход другого пользователя не отображается и не изменяется. | Пройдено |
| T-FR4-1 | **FR-4**, успешные добавление и поиск расхода | Категория `Fuel`; сумма `1200.05`; текущий год; период `Все` | Авто: [`test_create_expense`](../tests/backend/integration/test_expense.py) и [`test_search_expenses`](../tests/backend/integration/test_expense.py). Ручная: на `/expences` добавить расход и выполнить поиск по категории, году и периоду. | Создание возвращает `201`; расход принадлежит текущему пользователю; поиск возвращает `1200.05`. | Пройдено |
| T-FR4-2 | **FR-4**, изменение, удаление и изоляция | Свой расход `Fuel=1200.05`; новое значение `1250.25`; чужой расход `Private expense=999.00` | Авто: [`test_edit_delete_and_user_isolation`](../tests/backend/integration/test_expense.py). | Свой расход изменяется и удаляется; в списке нет чужого расхода; запись другого пользователя остаётся в БД. | Пройдено |
| T-FR4-3 | **FR-4**, недопустимая категория | Категория отсутствует либо имеет тип `incomes` | Авто: [`test_create_expense_returns_422_when_category_does_not_exist`](../tests/backend/integration/test_expense.py) и [`test_create_expense_rejects_income_category`](../tests/backend/integration/test_expense.py). | API возвращает `422`; расход не создаётся. | Пройдено |
| T-FR5-1 | **FR-5**, плановый и фактический бюджет | Доход `120000.00`; расход `35000.00`; план `50000.00`; текущий месяц и год | Авто: [`test_plan_actual_and_search_by_type_and_year`](../tests/backend/integration/test_budget.py). Ручная: создать доход и расход; открыть `/budgets`; сохранить план; выполнить поиск реального и теоретического бюджетов по году. | План равен `50000.00`; факт равен `120000.00 − 35000.00 = 85000.00`; поиск возвращает оба значения для нужного месяца. | Пройдено |
| T-FR5-2 | **FR-5**, отображение всех месяцев поиска | Ответ поиска содержит `Январь`, текущий год, `85000.00` | Авто: [`BudgetsPage.test.tsx`](../tests/frontend/pages/BudgetsPage/BudgetsPage.test.tsx). | Первый и последующие месяцы ответа отображаются; первый элемент не отбрасывается интерфейсом. | Пройдено |
| T-FR6-1 | **FR-6**, загрузка, список, ссылка и удаление своего чека | `receipt.jpg`, MIME `image/jpeg`, содержимое `receipt-content` | Авто: [`test_upload_list_download_and_delete_own_receipt`](../tests/backend/integration/test_receipt.py) и [`test_get_presigned_url`](../tests/backend/unit/test_minio.py). Ручная: на `/receipts` выбрать JPEG, загрузить, скачать по ссылке и удалить. | Загрузка — `201`; чек появляется в списке; выдаётся presigned URL на 5 минут; после удаления метаданные и объект отсутствуют. | Пройдено |
| T-FR6-2 | **FR-6**, запрет доступа к чужому чеку | Пользователь A владеет `foreign-receipt`; запрос выполняет пользователь B | Авто: [`test_another_users_receipt_is_not_accessible`](../tests/backend/integration/test_receipt.py). | Скачивание и удаление возвращают `404`; временная ссылка не выдаётся; метаданные и объект не удаляются. | Пройдено |
| T-FR6-3 | **FR-6**, ошибки объектного хранилища | Ошибка S3 при upload либо delete | Авто: [`test_failed_upload_rolls_back_receipt_metadata`](../tests/backend/integration/test_receipt.py) и [`test_failed_object_delete_keeps_receipt_metadata`](../tests/backend/integration/test_receipt.py). | После ошибки upload метаданные откатываются; после ошибки delete метаданные сохраняются для повторной попытки; PostgreSQL и S3 не расходятся необратимо. | Пройдено |
| T-FR8-1 | **FR-8**, назначение и снятие роли | Администратор; пользователь `test@example.com` с ролью `user` | Авто: [`test_admin_role_lifecycle_protection_and_access_control`](../tests/backend/integration/test_user.py). Ручная: на `/admin/rights` назначить пользователю роль администратора, обновить список и снять роль. | Метка и связь `admin` появляются, затем исчезают; роль `user` сохраняется. | Пройдено |
| T-FR8-2 | **FR-8**, ограничения доступа | Обычный пользователь; защищённая запись `admin@treasury.com` | Авто: тот же тест. | Обычный пользователь получает `403`; снять роль с `admin@treasury.com` нельзя, API возвращает `403`. | Пройдено |
| T-FR9-1 | **FR-9**, успешный расчёт среднего | Расходы пользователей A и B: `1000.00` и `2500.00`; третий пользователь без операций; показатель `Среднее`; период `Все` | Авто: [`test_statistics_average_counts_only_users_with_operations`](../tests/backend/integration/test_admin_statistics.py). Ручная: на `/admin/expenses` выбрать «Среднее», текущий год и «Все», нажать «Найти». | Возвращены `count=2`, `value=1750.00`; пользователь без операций не меняет среднее. | Пройдено |
| T-FR9-2 | **FR-9 / CR-1 ЛР5**, неполный ввод | Показатель `Среднее`, год `2026`, месяц не выбран | Авто: [`AdminExpencesPage.test.tsx`](../tests/frontend/pages/AdminExpencesPage/AdminExpencesPage.test.tsx) и [`AdminIncomesPage.test.tsx`](../tests/frontend/pages/AdminIncomesPage/AdminIncomesPage.test.tsx). Ручная: повторить для `/admin/expenses` и `/admin/incomes`, контролируя Network в DevTools. | Показано «Выберите месяц»; `statService.getStat` и HTTP-запрос не выполняются; прежний результат не заменяется. | Пройдено |
| T-FR9-3 | **FR-9**, пустая выборка и защита API | База без подходящих операций; затем запрос от роли `user`; отдельно недопустимый пустой месяц | Авто: [`test_average_statistics_is_zero_when_there_are_no_users`](../tests/backend/unit/test_user_repository.py) и [`test_statistics_rejects_invalid_period_and_non_admin`](../tests/backend/integration/test_admin_statistics.py). | Пустая выборка даёт `count=0`, `value=0`; обычный пользователь получает `403`; некорректный период — `422`, а не `500`. | Пройдено |

## Итог

Каждое обязательное требование имеет минимум одну воспроизводимую проверку. Существенные успешные, ошибочные и авторизационные исходы разделены на отдельные строки. Последний полный контейнерный прогон: **30 frontend-тестов и 38 backend unit/integration тестов — успешно**.
