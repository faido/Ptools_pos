"""
Конфигурация приложения
"""
from typing import Final

# API endpoints
POSITIONS_API_URL: Final[str] = "https://data-api.polymarket.com/positions"
ACTIVITY_API_URL: Final[str] = "https://data-api.polymarket.com/activity"
TRADES_API_URL: Final[str] = "https://data-api.polymarket.com/trades"

# Настройки по умолчанию
DEFAULT_TIMEOUT: Final[int] = 20
DEFAULT_USERS_FILE: Final[str] = "polymarket_users.txt"
DEFAULT_RESULT_FILE: Final[str] = "result.json"
DEFAULT_USER_NAMES_CACHE: Final[str] = "user_names_cache.json"

# Задержка при ошибках API (404, timeout)
ERROR_RETRY_DELAY: Final[int] = 40

# Лимиты API
ACTIVITY_LIMIT: Final[int] = 1

# Настройки для trades API
TRADES_FILTER_TYPE: Final[str] = "CASH"
TRADES_FILTER_USER: Final[str] = "0x9d84ce0306f8551e02efef1680475fc0f1dc1344"
TRADES_FILTER_AMOUNT: Final[int] = 30
TRADES_HOURS_LIMIT: Final[int] = 8  # Агрегировать сделки за последние N часов
