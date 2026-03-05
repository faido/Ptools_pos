import pytest
import aiohttp
from services.subgraph_client import subgraph_client, SUBGRAPH_URL

# Адрес для всех тестов
TEST_ADDRESS = "0xd77debb259be5c25fc6334e0684c1116fb90e0d2"


# ─── Тест 1: Проверка сетевого подключения к GraphQL Subgraph ────────
@pytest.mark.asyncio
async def test_subgraph_connection():
    """Проверка сетевого подключения к Goldsky fpmm-subgraph."""
    async with aiohttp.ClientSession() as session:
        payload = {"query": "{ _meta { block { number } } }"}
        async with session.post(
            SUBGRAPH_URL,
            json=payload,
            timeout=aiohttp.ClientTimeout(total=15)
        ) as response:
            assert response.status == 200, f"HTTP status {response.status}, expected 200"
            data = await response.json()
            assert "data" in data, f"No 'data' key in response: {data}"
            assert "_meta" in data["data"], "Missing '_meta' in response data"
            block_number = data["data"]["_meta"]["block"]["number"]
            assert int(block_number) > 0, "Block number should be positive"


# ─── Тест 2: Валидация формата ответа для позиций (REST API) ─────────
@pytest.mark.asyncio
async def test_get_user_positions_format():
    """
    Валидация формата ответа для списка позиций пользователя
    0xd77debb259be5c25fc6334e0684c1116fb90e0d2 через Polymarket Data API.
    """
    positions = await subgraph_client.get_user_positions(TEST_ADDRESS)

    # 1. Результат должен быть списком
    assert isinstance(positions, list), "Positions result must be a list"
    assert len(positions) > 0, f"User {TEST_ADDRESS} should have at least one position"

    # 2. Проверяем ключевые поля первой позиции
    first = positions[0]
    required_fields = ["title", "outcome", "size", "avgPrice", "curPrice", "cashPnl"]
    for field in required_fields:
        assert field in first, f"Missing required field '{field}' in position data"

    # 3. Проверяем типы данных
    assert isinstance(first["title"], str), "title should be a string"
    assert isinstance(first["size"], (int, float)), "size should be numeric"
    assert isinstance(first["avgPrice"], (int, float)), "avgPrice should be numeric"


# ─── Тест 3: Валидация формата ответа для профиля (REST API) ─────────
@pytest.mark.asyncio
async def test_get_user_profile_format():
    """
    Валидация формата ответа для профиля пользователя
    0xd77debb259be5c25fc6334e0684c1116fb90e0d2 через Polymarket Activity API.
    """
    profile = await subgraph_client.get_user_profile(TEST_ADDRESS)

    assert isinstance(profile, dict), "Profile must be a dict"
    assert "id" in profile, "Profile must have 'id'"
    assert profile["id"] == TEST_ADDRESS.lower()

    # Этот пользователь существует, поэтому профиль должен быть найден
    assert profile.get("found") is True, "Profile should be found"
    assert "name" in profile, "Profile should have 'name'"
    assert isinstance(profile["name"], str), "name should be a string"
