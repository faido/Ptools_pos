import aiohttp
from typing import Dict, Any, List, Optional
from logger import logger

# Polymarket Data API (REST) — основной источник данных для позиций и активности
POSITIONS_API_URL = "https://data-api.polymarket.com/positions"
ACTIVITY_API_URL = "https://data-api.polymarket.com/activity"

# Goldsky Subgraph (GraphQL) — дополнительный источник для on-chain данных
SUBGRAPH_URL = "https://api.goldsky.com/api/public/project_cl6mb8i9h0003e201j6li0diw/subgraphs/fpmm-subgraph/0.0.1/gn"


class PolymarketSubgraphClient:
    """
    Клиент для получения данных Polymarket.
    
    Использует REST Data API (data-api.polymarket.com) как основной источник,
    т.к. он содержит данные CLOB-ордербука (современные сделки).
    Goldsky fpmm-subgraph используется для проверки подключения к GraphQL.
    """

    def __init__(self):
        self.positions_url = POSITIONS_API_URL
        self.activity_url = ACTIVITY_API_URL
        self.subgraph_url = SUBGRAPH_URL

    # ──────────────────────────────────────────────────────────────────
    #  GraphQL (Subgraph) — для проверки подключения / on-chain данных
    # ──────────────────────────────────────────────────────────────────

    async def execute_graphql(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Отправляет GraphQL-запрос к Goldsky fpmm-subgraph."""
        logger.debug(f"GraphQL запрос к {self.subgraph_url}")
        async with aiohttp.ClientSession() as session:
            try:
                payload: Dict[str, Any] = {"query": query}
                if variables:
                    payload["variables"] = variables

                async with session.post(
                    self.subgraph_url,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=15)
                ) as response:
                    response.raise_for_status()
                    data = await response.json()

                    if "errors" in data:
                        logger.error(f"GraphQL ошибки: {data['errors']}")
                        raise Exception(f"GraphQL Error: {data['errors']}")

                    return data.get("data", {})

            except aiohttp.ClientError as e:
                logger.error(f"Ошибка сети GraphQL: {e}")
                raise
            except Exception as e:
                logger.error(f"Ошибка GraphQL API: {e}")
                raise

    async def get_user_positions_graph(self, user_address: str) -> List[Dict[str, Any]]:
        """
        ПОЛУЧЕНИЕ ИЗ GRAPHQL: Получает последние сделки (позиции) пользователя из fpmm-subgraph.
        """
        user_address = user_address.lower()
        query = """
        query GetUserPositions($user: String!) {
          fpmmTransactions(
            where: {user: $user}
            orderBy: timestamp
            orderDirection: desc
            first: 50
          ) {
            id
            type
            timestamp
            user
            tradeAmount
            feeAmount
            outcomeIndex
            outcomeTokensAmount
            market {
              id
              outcomeTokenPrices
              collateralVolume
              tradesQuantity
            }
          }
        }
        """
        variables = {"user": user_address}
        
        try:
            logger.info(f"Запрос позиций (GraphQL) для адреса: {user_address}")
            result = await self.execute_graphql(query, variables)
            trades = result.get("fpmmTransactions", [])
            logger.info(f"Успешно получено {len(trades)} сделок (GraphQL) для {user_address}")
            logger.info(f"Данные позиций (GraphQL): {trades}")
            return trades
        except Exception as e:
            logger.error(f"Не удалось получить позиции (GraphQL) для {user_address}: {e}")
            return []

    async def get_user_profile_graph(self, user_address: str) -> Dict[str, Any]:
        """
        ПОЛУЧЕНИЕ ИЗ GRAPHQL: Получает профиль пользователя на основе его сделок в fpmm-subgraph.
        """
        user_address = user_address.lower()
        query = """
        query GetUserProfile($user: String!) {
          fpmmTransactions(
            where: {user: $user}
            first: 1
          ) {
            id
            timestamp
            user
          }
        }
        """
        variables = {"user": user_address}
        
        try:
            logger.info(f"Запрос профиля (GraphQL) для адреса: {user_address}")
            result = await self.execute_graphql(query, variables)
            txs = result.get("fpmmTransactions", [])
            logger.info(f"Данные профиля (GraphQL) для {user_address}: {txs}")
            
            if txs:
                return {
                    "id": user_address,
                    "firstSeen": txs[0].get("timestamp"),
                    "found": True,
                    "source": "GraphQL"
                }
            else:
                return {"id": user_address, "notFound": True, "source": "GraphQL"}
        except Exception as e:
            logger.error(f"Не удалось получить профиль (GraphQL) для {user_address}: {e}")
            return {"id": user_address, "error": str(e), "source": "GraphQL"}

    # ──────────────────────────────────────────────────────────────────
    #  REST Data API — основной источник данных
    # ──────────────────────────────────────────────────────────────────

    async def get_user_positions(self, user_address: str) -> List[Dict[str, Any]]:
        """
        Получает открытые позиции пользователя из Polymarket Data API.
        
        Возвращает список позиций с полями:
          title, outcome, size, avgPrice, curPrice, cashPnl, percentPnl,
          icon, slug, redeemable и другие.
        """
        user_address = user_address.lower()
        logger.info(f"Запрос позиций для адреса: {user_address}")

        async with aiohttp.ClientSession() as session:
            try:
                params = {"user": user_address}
                async with session.get(
                    self.positions_url,
                    params=params,
                    timeout=aiohttp.ClientTimeout(total=15)
                ) as response:
                    response.raise_for_status()
                    data = await response.json()

                    # API может вернуть список или объект с полем "value"
                    if isinstance(data, list):
                        positions = data
                    elif isinstance(data, dict):
                        positions = data if "title" in data else data.get("positions", [data] if "size" in data else [])
                    else:
                        positions = []

                    logger.info(f"Получено {len(positions)} позиций для {user_address}")
                    logger.info(f"Данные позиций для {user_address}: {positions}")
                    return positions

            except aiohttp.ClientError as e:
                logger.error(f"Ошибка сети при запросе позиций для {user_address}: {e}")
                return []
            except Exception as e:
                logger.error(f"Ошибка при запросе позиций для {user_address}: {e}")
                return []

    async def get_user_profile(self, user_address: str) -> Dict[str, Any]:
        """
        Получает профиль пользователя из Polymarket Activity API.
        
        Возвращает словарь с полями:
          id, name, pseudonym, profileImage, bio, found/notFound
        """
        user_address = user_address.lower()
        logger.info(f"Запрос профиля для адреса: {user_address}")

        async with aiohttp.ClientSession() as session:
            try:
                params = {"user": user_address, "limit": 1}
                async with session.get(
                    self.activity_url,
                    params=params,
                    timeout=aiohttp.ClientTimeout(total=15)
                ) as response:
                    response.raise_for_status()
                    data = await response.json()

                    # Нормализация ответа
                    if isinstance(data, list):
                        activities = data
                    elif isinstance(data, dict):
                        activities = data.get("value", data.get("activities", []))
                    else:
                        activities = []

                    logger.info(f"Данные профиля для {user_address}: {activities}")

                    if activities and len(activities) > 0:
                        first = activities[0]
                        profile = {
                            "id": user_address,
                            "name": first.get("name", ""),
                            "pseudonym": first.get("pseudonym", ""),
                            "profileImage": first.get("profileImage", ""),
                            "bio": first.get("bio", ""),
                            "found": True,
                        }
                        logger.info(f"Профиль {user_address} найден: {profile['name']}")
                        return profile
                    else:
                        logger.warning(f"Профиль {user_address} не найден.")
                        return {"id": user_address, "notFound": True}

            except aiohttp.ClientError as e:
                logger.error(f"Ошибка сети при запросе профиля для {user_address}: {e}")
                return {"id": user_address, "error": str(e)}
            except Exception as e:
                logger.error(f"Ошибка при запросе профиля для {user_address}: {e}")
                return {"id": user_address, "error": str(e)}


# Единый экземпляр клиента
subgraph_client = PolymarketSubgraphClient()
