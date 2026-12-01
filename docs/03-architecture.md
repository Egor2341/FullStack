# Архитектурный путь CR-1

## CR-1. Проверка параметров административной статистики

Разбор относится к [CR-1](https://github.com/Egor2341/FullStack/issues/9), обязательному требованию [FR-9](01-requirements.md#1-функциональные-требования) и сценарию [US-10](01-requirements.md#us-10-административная-статистика-fr-9).

За основу взяты:

- строка «Статистика расходов и доходов» из [карты функций ЛР1](00-project.md#карта-функций);
- [диаграмма контекста](diagrams/context.png), задающая границу React/FastAPI и PostgreSQL;
- [диаграмма вариантов использования](diagrams/usecases.png), где административная статистика представлена как UC-9 и связана с FR-9.

### Схема компонентов

Красным отмечены компоненты, которые требуется изменить или добавить по CR-1. Серые компоненты участвуют в успешном пути, но их контракт не меняется.

Файлы диаграммы: [исходник PlantUML](diagrams/cr-1-components.puml), [PNG](diagrams/cr-1-components.png).

![Компоненты и связи CR-1](diagrams/cr-1-components.png)

### Путь действия по коду

| Шаг | Компонент и реальная реализация | Передаваемые данные и результат | Изменение по CR-1 |
| --- | --- | --- | --- |
| 1 | Маршруты `/admin/expenses` и `/admin/incomes` в [`src/frontend/src/App.tsx`](../src/frontend/src/App.tsx); компонент `ProtectedRoute` | Разрешает открыть страницу только пользователю с ролью `admin` | Нет |
| 2 | `AdminExpencesPage` в [`pages/AdminExpencesPage/index.tsx`](../src/frontend/src/pages/AdminExpencesPage/index.tsx) или `AdminIncomesPage` в [`pages/AdminIncomesPage/index.tsx`](../src/frontend/src/pages/AdminIncomesPage/index.tsx) | Администратор выбирает `infoType`, `year`, `month` и нажимает `Найти` | **Да:** проверить все параметры до переключения в поиск или вызова API |
| 3 | `fetchSearch()` в каждой странице и планируемая общая функция проверки | Сейчас `fetchSearch()` сразу вызывает API; после изменения возвращает конкретную ошибку для первого незаполненного поля | **Да:** сообщения `Выберите показатель`, `Выберите год`, `Выберите месяц`; при ошибке завершить действие без HTTP-запроса |
| 4 | `statService.getStat()` в [`src/frontend/src/api/statService.ts`](../src/frontend/src/api/statService.ts) | При корректном вводе формирует query-параметры `type_data`, `type_value`, `year`, `month` | Нет: сигнатура и параметры сохраняются |
| 5 | Axios instance в [`src/frontend/src/api/axiosInstance.ts`](../src/frontend/src/api/axiosInstance.ts) | Добавляет `Authorization: Bearer <access-token>`, отправляет `GET /api/admin/stat`, обрабатывает обновление токена | Нет |
| 6 | `get_stat()` в [`src/backend/app/api/routers/admin.py`](../src/backend/app/api/routers/admin.py) | FastAPI получает четыре query-параметра и dependency текущего администратора | Нет для CR-1 |
| 7 | `RoleChecker(["admin"])` в [`src/backend/app/services/security.py`](../src/backend/app/services/security.py) | Проверяет JWT и наличие роли `admin`; иначе возвращает `403` | Нет |
| 8 | `user_repository.get_statistics()` в [`src/backend/app/data/repositories/user_repository.py`](../src/backend/app/data/repositories/user_repository.py) | Загружает пользователей с расходами либо доходами, фильтрует операции по году и месяцу, считает сумму или среднее | Нет; требуется регрессионная проверка |
| 9 | SQLAlchemy `AsyncSession` и PostgreSQL | Читает `users` вместе с `expenses` или `incomes` | Нет |
| 10 | DTO `Stat` в [`src/backend/app/models/admin/statistics.py`](../src/backend/app/models/admin/statistics.py) | Возвращает `{count, value}`; цепочка router → Axios → `statService` передаёт ответ странице | Нет |
| 11 | `setSearchResult()` или `setErrorLabel()` в административной странице | Показывает результат и количество пользователей либо сообщение валидации | **Да:** локальная ошибка должна очищаться после исправления формы |

### Текущий и целевой поток

**Сейчас при неполном вводе:**

```text
Найти → setSearch(true) → useEffect → fetchSearch()
      → statService.getStat("", 0, "")
      → GET /api/admin/stat
      → month_to_int("") / ошибка
      → catch → «Поиск не удался»
```

**После CR-1:**

```text
Найти → проверка показателя, года и месяца
      ├─ параметр отсутствует → точное сообщение → завершение без getStat()
      └─ параметры корректны → getStat() → FastAPI → repository
                              → PostgreSQL → {count, value} → результат
```

Порядок клиентской проверки фиксирован: показатель, год, месяц. Значение `Все` проходит проверку и передаётся в backend без преобразования.

### Точки изменения и проверки

1. **Изменить** две административные страницы либо вынести единый валидатор и вызвать его из обеих страниц.
2. **Добавить** компонентные тесты:
   - `tests/frontend/pages/AdminExpencesPage/AdminExpencesPage.test.tsx`;
   - `tests/frontend/pages/AdminIncomesPage/AdminIncomesPage.test.tsx`.
3. В тестах замокать `statService.getStat` и отдельно доказать:
   - отсутствие вызова при неполном вводе;
   - точное сообщение;
   - один вызов с правильными параметрами при корректном вводе;
   - допустимость периода `Все`;
   - очистку ошибки после исправления формы.
4. **Не изменять**, но повторно проверить:
   - `statService.getStat`;
   - `admin.get_stat`;
   - `RoleChecker`;
   - `user_repository.get_statistics`;
   - модель ответа `Stat`.
5. Запустить существующий `tests/backend/unit/test_user_repository.py`, чтобы сохранить поведение пустой выборки `count=0`, `value=0`.

Подробная матрица проверок приведена в [разборе и плане валидации CR-1](02-validation.md#cr-1-проверка-параметров-административной-статистики).
