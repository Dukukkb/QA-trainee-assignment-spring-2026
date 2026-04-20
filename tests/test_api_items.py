import random
import re
import time
import uuid

import requests
from requests import Response
from requests.exceptions import RequestException

BASE_URL = "https://qa-internship.avito.com"
TIMEOUT = 10
RETRIES = 3
RETRY_DELAY_SECONDS = 1.0
UUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)


# Helpers


def make_payload(seller_id: int | None = None, **overrides) -> dict:
    sid = seller_id if seller_id is not None else random.randint(111111, 999999)
    ts = int(time.time() * 1000)
    payload = {
        "sellerID": sid,
        "name": f"qa-item-{ts}",
        "price": random.randint(1, 999999),
        "statistics": {
            "likes": random.randint(1, 100),
            "viewCount": random.randint(1, 1000),
            "contacts": random.randint(1, 100),
        },
    }
    payload.update(overrides)
    return payload


def parse_item_id(create_response: Response) -> str:
    body = create_response.json()

    if isinstance(body, dict) and isinstance(body.get("id"), str):
        return body["id"]

    status_text = body.get("status") if isinstance(body, dict) else None
    if isinstance(status_text, str):
        match = UUID_RE.search(status_text)
        if match:
            return match.group(0)

    raise AssertionError(f"Cannot extract item id from response body: {body}")


def request_with_retry(
    method: str,
    path: str,
    *,
    json: dict | None = None,
    headers: dict | None = None,
    timeout: int = TIMEOUT,
) -> Response:
    merged_headers = {"Accept": "application/json"}
    if headers:
        merged_headers.update(headers)

    last_exc: Exception | None = None
    for attempt in range(1, RETRIES + 1):
        try:
            response = requests.request(
                method=method,
                url=f"{BASE_URL}{path}",
                json=json,
                headers=merged_headers,
                timeout=timeout,
            )
            if response.status_code >= 500 and attempt < RETRIES:
                time.sleep(RETRY_DELAY_SECONDS * attempt)
                continue
            return response
        except RequestException as exc:
            last_exc = exc
            if attempt < RETRIES:
                time.sleep(RETRY_DELAY_SECONDS * attempt)
            else:
                raise

    raise AssertionError(f"Request failed without response after {RETRIES} attempts: {last_exc}")


def create_item(payload: dict | None = None) -> tuple[str, dict, Response]:
    data = payload or make_payload()
    response = request_with_retry("POST", "/api/1/item", json=data)
    assert response.status_code == 200, f"Create failed: {response.status_code}, body={response.text}"
    item_id = parse_item_id(response)
    return item_id, data, response


def get_item_by_id(item_id: str) -> Response:
    return request_with_retry("GET", f"/api/1/item/{item_id}")


def get_stats_by_id(item_id: str) -> Response:
    return request_with_retry("GET", f"/api/1/statistic/{item_id}")


def get_items_by_seller(seller_id: int) -> Response:
    return request_with_retry("GET", f"/api/1/{seller_id}/item")


# TC-API-001  Создание с полным валидным payload


def test_create_item_returns_200_and_uuid():
    item_id, _, response = create_item()

    assert UUID_RE.fullmatch(item_id), f"Invalid UUID format: {item_id}"
    assert response.headers.get("Content-Type", "").startswith("application/json")


# TC-API-002  Граничное значение price = 1


def test_create_item_with_minimum_price():
    item_id, _, _ = create_item(make_payload(price=1))
    assert UUID_RE.fullmatch(item_id)


# TC-API-003  statistics со всеми нулями → должен создаться (BUG: сервер возвращает 400)


def test_create_item_with_zero_statistics():
    payload = make_payload(statistics={"likes": 0, "viewCount": 0, "contacts": 0})
    response = request_with_retry("POST", "/api/1/item", json=payload)
    assert response.status_code == 200, (
        f"[BUG] Expected 200 for statistics with zero values, "
        f"got {response.status_code}: {response.text}"
    )


# TC-API-004  Без поля name → 400


def test_create_item_without_name_returns_400():
    payload = make_payload()
    payload.pop("name")
    response = request_with_retry("POST", "/api/1/item", json=payload)
    assert response.status_code == 400, (
        f"Expected 400 when name is missing, got {response.status_code}: {response.text}"
    )


# TC-API-005  Без поля price → 400


def test_create_item_without_price_returns_400():
    payload = make_payload()
    payload.pop("price")
    response = request_with_retry("POST", "/api/1/item", json=payload)
    assert response.status_code == 400, (
        f"Expected 400 when price is missing, got {response.status_code}: {response.text}"
    )


# TC-API-006  Без поля sellerID → 400


def test_create_item_without_seller_id_returns_400():
    payload = make_payload()
    payload.pop("sellerID")
    response = request_with_retry("POST", "/api/1/item", json=payload)
    assert response.status_code == 400, (
        f"Expected 400 when sellerID is missing, got {response.status_code}: {response.text}"
    )


# TC-API-007  price = -1 → 400  (BUG: сервис возвращает 200)


def test_create_item_with_negative_price_returns_400():
    payload = make_payload(price=-1)
    response = request_with_retry("POST", "/api/1/item", json=payload)
    assert response.status_code == 400, (
        f"[BUG] Expected 400 for negative price, got {response.status_code}: {response.text}"
    )


# TC-API-008  price = 0 → 400  (BUG: сервис возвращает 200)


def test_create_item_with_zero_price_returns_400():
    payload = make_payload(price=0)
    response = request_with_retry("POST", "/api/1/item", json=payload)
    assert response.status_code == 400, (
        f"[BUG] Expected 400 for zero price, got {response.status_code}: {response.text}"
    )


# TC-API-009  name = "" → 400  (BUG: сервис возвращает 200)


def test_create_item_with_empty_name_returns_400():
    payload = make_payload(name="")
    response = request_with_retry("POST", "/api/1/item", json=payload)
    assert response.status_code == 400, (
        f"[BUG] Expected 400 for empty name, got {response.status_code}: {response.text}"
    )


# TC-API-010  Неидемпотентность создания


def test_create_same_payload_twice_returns_different_ids():
    base_payload = make_payload()
    first_id, _, _ = create_item(base_payload)
    second_id, _, _ = create_item(base_payload)
    assert first_id != second_id, "Same payload produced same id — expected unique ids"


# TC-API-011  GET /item/{id} — данные соответствуют созданному объявлению


def test_get_item_by_id_returns_created_item_data():
    item_id, payload, _ = create_item()

    response = get_item_by_id(item_id)
    assert response.status_code == 200, response.text
    data = response.json()

    assert isinstance(data, list) and len(data) >= 1, f"Unexpected body: {data}"
    item = next((obj for obj in data if obj.get("id") == item_id), None)
    assert item is not None, f"Created item {item_id} not found in response: {data}"

    assert item["sellerId"] == payload["sellerID"]
    assert item["name"] == payload["name"]
    assert item["price"] == payload["price"]
    assert item["statistics"] == payload["statistics"]

    created_at = item.get("createdAt", "")
    assert isinstance(created_at, str) and created_at.strip(), "createdAt is empty"


# TC-API-012  GET /item/not-a-uuid → 400


def test_get_item_with_invalid_uuid_returns_400():
    response = get_item_by_id("not-a-uuid")
    assert response.status_code == 400, response.text


# TC-API-013  GET /item/{несуществующий UUID} → 404


def test_get_item_with_nonexistent_uuid_returns_404():
    response = get_item_by_id(str(uuid.uuid4()))
    assert response.status_code == 404, response.text


# TC-API-014  Время ответа GET /item/{id} < 2 секунд


def test_get_item_response_time_is_under_two_seconds():
    item_id, _, _ = create_item()

    started = time.perf_counter()
    response = get_item_by_id(item_id)
    elapsed = time.perf_counter() - started

    assert response.status_code == 200, response.text
    assert elapsed < 2.0, f"GET /api/1/item/:id too slow: {elapsed:.3f}s"


# TC-API-015  GET /{sellerId}/item содержит созданное объявление


def test_get_items_by_seller_contains_created_item():
    item_id, payload, _ = create_item()

    response = get_items_by_seller(payload["sellerID"])
    assert response.status_code == 200, response.text
    data = response.json()

    assert isinstance(data, list), f"Unexpected body: {data}"
    assert any(x.get("id") == item_id for x in data), f"Item {item_id} not found in seller list"


# TC-API-016  GET /{sellerId}/item возвращает все созданные объявления продавца


def test_get_items_by_seller_returns_all_created_items():
    seller_id = random.randint(111111, 999999)
    first_id, _, _ = create_item(make_payload(seller_id=seller_id))
    second_id, _, _ = create_item(make_payload(seller_id=seller_id))

    response = get_items_by_seller(seller_id)
    assert response.status_code == 200, response.text
    data = response.json()

    ids_in_response = {x.get("id") for x in data}
    assert first_id in ids_in_response, f"First item {first_id} missing"
    assert second_id in ids_in_response, f"Second item {second_id} missing"


# TC-API-017  GET /{несуществующий sellerId}/item → 404 или пустой список


def test_get_items_by_nonexistent_seller():
    # Используем заведомо нестандартный sellerId вне рекомендованного диапазона
    response = get_items_by_seller(999999999)
    assert response.status_code in (200, 404), (
        f"Unexpected status for unknown seller: {response.status_code}"
    )
    if response.status_code == 200:
        data = response.json()
        assert data == [] or isinstance(data, list), f"Expected empty list, got: {data}"


# TC-API-018  GET /statistic/{id} — значения совпадают с созданием


def test_get_statistics_by_item_id_returns_expected_statistics():
    item_id, payload, _ = create_item()

    response = get_stats_by_id(item_id)
    assert response.status_code == 200, response.text
    data = response.json()

    assert isinstance(data, list) and len(data) >= 1, f"Unexpected body: {data}"
    assert data[0] == payload["statistics"]


# TC-API-019  GET /statistic/not-a-uuid → 400


def test_get_statistics_with_invalid_uuid_returns_400():
    response = get_stats_by_id("not-a-uuid")
    assert response.status_code == 400, response.text


# TC-API-020  GET /statistic/{несуществующий UUID} → 404


def test_get_statistics_with_nonexistent_uuid_returns_404():
    response = get_stats_by_id(str(uuid.uuid4()))
    assert response.status_code == 404, response.text


# TC-E2E-001  Полный цикл: создать → получить → статистика → по продавцу


def test_e2e_create_get_stats_seller():
    # Шаг 1: создать объявление
    item_id, payload, create_resp = create_item()
    assert UUID_RE.fullmatch(item_id), f"Invalid UUID: {item_id}"

    # Шаг 2: получить по id
    get_resp = get_item_by_id(item_id)
    assert get_resp.status_code == 200, get_resp.text
    items = get_resp.json()
    assert isinstance(items, list)
    item = next((x for x in items if x.get("id") == item_id), None)
    assert item is not None, f"Item {item_id} not found after creation"
    assert item["name"] == payload["name"]
    assert item["price"] == payload["price"]

    # Шаг 3: получить статистику
    stats_resp = get_stats_by_id(item_id)
    assert stats_resp.status_code == 200, stats_resp.text
    stats_data = stats_resp.json()
    assert isinstance(stats_data, list) and len(stats_data) >= 1
    assert stats_data[0] == payload["statistics"]

    # Шаг 4: получить объявления продавца
    seller_resp = get_items_by_seller(payload["sellerID"])
    assert seller_resp.status_code == 200, seller_resp.text
    seller_items = seller_resp.json()
    assert any(x.get("id") == item_id for x in seller_items), (
        f"Item {item_id} not in seller {payload['sellerID']} list"
    )
