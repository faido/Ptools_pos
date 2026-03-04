import aiohttp
from typing import Dict, Any, List, Optional
from logger import logger

SUBGRAPH_URL = "https://subgraph-matic.poly.market/subgraphs/name/polymarket/matic-markets-4"

class PolymarketSubgraphClient:
    def __init__(self, endpoint: str = SUBGRAPH_URL):
        self.endpoint = endpoint

    async def _execute_query(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Базовый метод для отправки GraphQL запросов."""
        logger.debug(f"Отправка GraphQL запроса к {self.endpoint}")
        async with aiohttp.ClientSession() as session:
            try:
                payload = {"query": query}
                if variables:
                    payload["variables"] = variables

                async with session.post(self.endpoint, json=payload, timeout=aiohttp.ClientTimeout(total=15)) as response:
                    response.raise_for_status()
                    data = await response.json()
                    
                    if "errors" in data:
                        logger.error(f"GraphQL ошибки: {data['errors']}")
                        raise Exception(f"GraphQL Error: {data['errors']}")
                        
                    return data.get("data", {})
                    
            except aiohttp.ClientError as e:
                logger.error(f"Ошибка сети при запросе к Subgraph: {e}")
                raise
            except Exception as e:
                logger.error(f"Непредвиденная ошибка API: {e}")
                raise

    async def get_user_positions(self, user_address: str) -> List[Dict[str, Any]]:
        """
        Получает открытые позиции пользователя.
        
        Используется запрос к сущностям 'fpmmTrade' и 'fpmmFunding' 
        или прямая выборка 'user' -> 'positions' в зависимости от схемы.
        Так как мы работаем со стандартным графом Polymarket, запрашиваем сделки пользователя.
        """
        # Note: GraphQL schema needs to be specific.
        # Polymarket Subgraph structure often uses 'fpmms', 'fpmmTrades', or 'fpmmPoolMemberships'.
        # We will use a standard query for getting User data which often includes positions/trades.
        # For simplicity and robustness, we fetch User's FPMMPoolMemberships which often represent positions.
        user_address = user_address.lower()
        query = """
        query GetUserPositions($user: String!) {
          fpmmTrades(
            where: {creator: $user}
            orderBy: creationTimestamp
            orderDirection: desc
            first: 50
          ) {
            id
            title
            type
            outcomeIndex
            outcomeTokensBought
            creationTimestamp
            fpmm {
              id
              question {
                id
                title
              }
              outcomes
            }
          }
        }
        """
        variables = {"user": user_address}
        
        try:
            logger.info(f"Запрос позиций для адреса: {user_address}")
            result = await self._execute_query(query, variables)
            trades = result.get("fpmmTrades", [])
            logger.info(f"Успешно получено {len(trades)} сделок для {user_address}")
            return trades
        except Exception as e:
            logger.error(f"Не удалось получить позиции пользователя {user_address}: {e}")
            return []

    async def get_user_profile(self, user_address: str) -> Dict[str, Any]:
        """
        Получает профиль пользователя (базовая статистика).
        """
        user_address = user_address.lower()
        query = """
        query GetUser($user: String!) {
          user(id: $user) {
            id
            creationTimestamp
          }
        }
        """
        variables = {"user": user_address}
        
        try:
            result = await self._execute_query(query, variables)
            user_data = result.get("user")
            
            if user_data:
                logger.info(f"Профиль {user_address} найден.")
                return user_data
            else:
                logger.warning(f"Профиль {user_address} не найден в Subgraph.")
                return {"id": user_address, "creationTimestamp": None, "notFound": True}
        except Exception as e:
            logger.error(f"Не удалось получить профиль пользователя {user_address}: {e}")
            return {"id": user_address, "error": str(e)}

# Единый экземпляр клиента для использования в приложении
subgraph_client = PolymarketSubgraphClient()
