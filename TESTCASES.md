# TESTCASES.md

Проект: QA trainee assignment (вариант 2.1, API)  
Хост: `https://qa-internship.avito.com`  
Версия API: `v1`

## Покрытые ручки

1. `POST /api/1/item` — создание объявления
2. `GET /api/1/item/{id}` — получение объявления по id
3. `GET /api/1/{sellerId}/item` — получение объявлений продавца
4. `GET /api/1/statistic/{id}` — получение статистики объявления

## Применённые техники тест-дизайна

- Классы эквивалентности
- Анализ граничных значений (BVA)
- Негативное тестирование (валидация входных данных, несуществующие сущности)
- Corner case: идемпотентность/неидемпотентность
- Нефункциональное тестирование (время ответа)

---

## Тест-кейсы

### POST /api/1/item — Создание объявления

#### Позитивные

**TC-API-001 — Создание объявления с полным валидным payload**
- Preconditions: нет
- Steps:
  1. Отправить `POST /api/1/item` с полями `sellerID` (111111–999999), `name`, `price` > 0, `statistics`.
- Expected:
  1. HTTP `200`.
  2. В ответе присутствует UUID созданного объявления.
  3. `Content-Type: application/json`.

**TC-API-002 — Создание объявления с минимальным валидным price (граница: 1)**
- Preconditions: нет
- Steps:
  1. Отправить `POST /api/1/item` с `price = 1`.
- Expected:
  1. HTTP `200`.
  2. UUID в ответе.

**TC-API-003 — Создание объявления с нулевыми значениями statistics**
- Preconditions: нет
- Steps:
  1. Отправить `POST /api/1/item` с `statistics.likes = 0`, `viewCount = 0`, `contacts = 0`.
- Expected:
  1. HTTP `200`.
  2. UUID в ответе.
- **Статус: FAIL — баг BUG-002.** Сервер возвращает `400 "поле likes обязательно"`, обрабатывая `0` как отсутствующее значение.

#### Негативные

**TC-API-004 — Создание без обязательного поля `name`**
- Preconditions: нет
- Steps:
  1. Отправить `POST /api/1/item` без поля `name`.
- Expected:
  1. HTTP `400`.
  2. Сообщение об ошибке валидации.

**TC-API-005 — Создание без обязательного поля `price`**
- Preconditions: нет
- Steps:
  1. Отправить `POST /api/1/item` без поля `price`.
- Expected:
  1. HTTP `400`.

**TC-API-006 — Создание без обязательного поля `sellerID`**
- Preconditions: нет
- Steps:
  1. Отправить `POST /api/1/item` без поля `sellerID`.
- Expected:
  1. HTTP `400`.

**TC-API-007 — Создание с отрицательным `price` (граница: -1)**
- Preconditions: нет
- Steps:
  1. Отправить `POST /api/1/item` с `price = -1`.
- Expected:
  1. HTTP `400`.
- **Статус: FAIL — баг BUG-001.** Сервер возвращает `200` и создаёт объявление с отрицательной ценой.

**TC-API-008 — Создание с `price = 0` (граница снизу)**
- Preconditions: нет
- Steps:
  1. Отправить `POST /api/1/item` с `price = 0`.
- Expected:
  1. HTTP `400` (ноль — невалидная цена для объявления).

**TC-API-009 — Создание с пустой строкой в поле `name`**
- Preconditions: нет
- Steps:
  1. Отправить `POST /api/1/item` с `name = ""`.
- Expected:
  1. HTTP `400`.

#### Corner case

**TC-API-010 — Проверка неидемпотентности создания**
- Preconditions: нет
- Steps:
  1. Дважды отправить `POST /api/1/item` с одинаковым payload.
- Expected:
  1. Оба ответа HTTP `200`.
  2. Возвращённые UUID различаются (создаются два разных объявления).

---

### GET /api/1/item/{id} — Получение объявления по id

#### Позитивные

**TC-API-011 — Получение объявления по валидному id**
- Preconditions: создано объявление.
- Steps:
  1. Отправить `GET /api/1/item/{id}`.
- Expected:
  1. HTTP `200`.
  2. В ответе объект с переданным `id`.
  3. Поля `sellerId`, `name`, `price`, `statistics` соответствуют значениям при создании.
  4. Поле `createdAt` присутствует и непустое.

#### Негативные

**TC-API-012 — Получение с невалидным форматом id (не UUID)**
- Preconditions: нет
- Steps:
  1. Отправить `GET /api/1/item/not-a-uuid`.
- Expected:
  1. HTTP `400`.
  2. Сообщение о некорректном формате.

**TC-API-013 — Получение с валидным, но несуществующим UUID**
- Preconditions: нет
- Steps:
  1. Сгенерировать новый UUID v4.
  2. Отправить `GET /api/1/item/{uuid}`.
- Expected:
  1. HTTP `404`.

#### Нефункциональные

**TC-API-014 — Время ответа GET /api/1/item/{id} < 2 секунд**
- Preconditions: создано объявление.
- Steps:
  1. Измерить время выполнения `GET /api/1/item/{id}`.
- Expected:
  1. HTTP `200`.
  2. Elapsed time < 2.0 с.

---

### GET /api/1/{sellerId}/item — Получение объявлений продавца

#### Позитивные

**TC-API-015 — Получение объявлений по существующему sellerId**
- Preconditions: создано объявление с конкретным `sellerID`.
- Steps:
  1. Отправить `GET /api/1/{sellerId}/item`.
- Expected:
  1. HTTP `200`.
  2. В списке присутствует созданное объявление.
  3. Все объекты в списке имеют поле `sellerId`, равное запрошенному.

**TC-API-016 — Получение объявлений по sellerId, у которого несколько объявлений**
- Preconditions: создано два объявления с одним `sellerID`.
- Steps:
  1. Отправить `GET /api/1/{sellerId}/item`.
- Expected:
  1. HTTP `200`.
  2. Оба объявления присутствуют в ответе.

#### Негативные

**TC-API-017 — Получение объявлений по несуществующему sellerId**
- Preconditions: нет
- Steps:
  1. Отправить `GET /api/1/999999999/item` (заведомо не использованный sellerId).
- Expected:
  1. HTTP `404` или пустой список `[]` с HTTP `200`.

---

### GET /api/1/statistic/{id} — Статистика объявления

#### Позитивные

**TC-API-018 — Получение статистики по существующему item id**
- Preconditions: создано объявление со `statistics`.
- Steps:
  1. Отправить `GET /api/1/statistic/{id}`.
- Expected:
  1. HTTP `200`.
  2. В ответе поля `likes`, `viewCount`, `contacts`.
  3. Значения соответствуют переданным при создании.

#### Негативные

**TC-API-019 — Получение статистики с невалидным форматом id**
- Preconditions: нет
- Steps:
  1. Отправить `GET /api/1/statistic/not-a-uuid`.
- Expected:
  1. HTTP `400`.

**TC-API-020 — Получение статистики с несуществующим UUID**
- Preconditions: нет
- Steps:
  1. Сгенерировать новый UUID v4.
  2. Отправить `GET /api/1/statistic/{uuid}`.
- Expected:
  1. HTTP `404`.

---

### E2E-сценарии

**TC-E2E-001 — Полный цикл: создать → получить → проверить статистику**
- Preconditions: нет
- Steps:
  1. Отправить `POST /api/1/item` с валидным payload.
  2. Запомнить UUID из ответа.
  3. Отправить `GET /api/1/item/{id}`.
  4. Отправить `GET /api/1/statistic/{id}`.
  5. Отправить `GET /api/1/{sellerId}/item`.
- Expected:
  1. Все 4 запроса возвращают HTTP `200`.
  2. Данные на каждом шаге согласованы с созданным объявлением.

---

## Автоматизированное покрытие

| Тест-кейс | Функция в `tests/test_api_items.py` |
|---|---|
| TC-API-001 | `test_create_item_returns_200_and_uuid` |
| TC-API-002 | `test_create_item_with_minimum_price` |
| TC-API-003 | `test_create_item_with_zero_statistics` |
| TC-API-004 | `test_create_item_without_name_returns_400` |
| TC-API-005 | `test_create_item_without_price_returns_400` |
| TC-API-006 | `test_create_item_without_seller_id_returns_400` |
| TC-API-007 | `test_create_item_with_negative_price_returns_400` |
| TC-API-008 | `test_create_item_with_zero_price_returns_400` |
| TC-API-009 | `test_create_item_with_empty_name_returns_400` |
| TC-API-010 | `test_create_same_payload_twice_returns_different_ids` |
| TC-API-011 | `test_get_item_by_id_returns_created_item_data` |
| TC-API-012 | `test_get_item_with_invalid_uuid_returns_400` |
| TC-API-013 | `test_get_item_with_nonexistent_uuid_returns_404` |
| TC-API-014 | `test_get_item_response_time_is_under_two_seconds` |
| TC-API-015 | `test_get_items_by_seller_contains_created_item` |
| TC-API-016 | `test_get_items_by_seller_returns_all_created_items` |
| TC-API-017 | `test_get_items_by_nonexistent_seller` |
| TC-API-018 | `test_get_statistics_by_item_id_returns_expected_statistics` |
| TC-API-019 | `test_get_statistics_with_invalid_uuid_returns_400` |
| TC-API-020 | `test_get_statistics_with_nonexistent_uuid_returns_404` |
| TC-E2E-001 | `test_e2e_create_get_stats_seller` |
