import pytest
import httpx
from app.services.polymarket import polymarket_client
from app.core.config import settings

# Адрес для всех тестов
TEST_ADDRESS = "0xd77debb259be5c25fc6334e0684c1116fb90e0d2"


# ─── Тест 1: Проверка сетевого подключения к GraphQL Subgraph ────────
@pytest.mark.asyncio
async def test_subgraph_connection():
    """Проверка сетевого подключения к Goldsky fpmm-subgraph."""
    payload = {"query": "{ _meta { block { number } } }"}
    async with httpx.AsyncClient() as client:
        response = await client.post(
            settings.SUBGRAPH_URL,
            json=payload,
            timeout=15.0
        )
        assert response.status_code == 200, f"HTTP status {response.status_code}, expected 200"
        data = response.json()
        assert "data" in data, f"No 'data' key in response: {data}"
        assert "_meta" in data["data"], "Missing '_meta' in response data"
        block_number = data["data"]["_meta"]["block"]["number"]
        assert int(block_number) > 0, "Block number should be positive"


# ─── Тест 2: Валидация формата ответа для позиций (REST API) ─────────
@pytest.mark.asyncio
async def test_get_user_positions_format():
    """
    Валидация формата ответа для списка позиций пользователя
    через Polymarket Data API с использованием Pydantic моделей.
    """
    positions = await polymarket_client.get_user_positions(TEST_ADDRESS)

    # 1. Результат должен быть списком позиций
    assert isinstance(positions, list), "Positions result must be a list"
    assert len(positions) > 0, f"User {TEST_ADDRESS} should have at least one position"

    # 2. Проверяем ключевые поля первой позиции (через модель)
    first = positions[0]
    assert first.title is not None, "Position must have a title"
    assert first.size > 0, "Position size should be positive"
    assert first.outcome in ["Yes", "No"], f"Unexpected outcome: {first.outcome}"


# ─── Тест 3: Валидация формата ответа для профиля (REST API) ─────────
@pytest.mark.asyncio
async def test_get_user_profile_format():
    """
    Валидация формата ответа для профиля пользователя
    через Activity API с использованием Pydantic моделей.
    """
    profile = await polymarket_client.get_user_profile(TEST_ADDRESS)

    assert profile.id == TEST_ADDRESS.lower()
    assert profile.found is True, "Profile should be found for this address"
    assert profile.name is not None, "User should have a name in the profile"
    assert isinstance(profile.name, str)
