import httpx
from typing import List, Dict, Any, Optional
from app.core.config import settings
from app.core.logging import logger
from app.models.schemas import Position, UserProfile, Trade, Market

import asyncio

class PolymarketClient:
    """
    Polymarket API client providing access to both REST (Data API) 
    and GraphQL (Goldsky Subgraph) endpoints.
    """

    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    async def get_client(self) -> httpx.AsyncClient:
        """
        Returns a singleton-like httpx.AsyncClient instance.
        Ensures the client is associated with the current running event loop.
        """
        current_loop = asyncio.get_running_loop()
        
        if self._client is None or self._client.is_closed or self._loop != current_loop:
            # We don't close the old client if the loop is different; 
            # we just create a new one for the current loop context.
            self._client = httpx.AsyncClient(timeout=15.0)
            self._loop = current_loop
            
        return self._client

    async def close(self):
        """Closes the underlying httpx client session."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    # ──────────────────────────────────────────────────────────────────
    #  REST Data API - Primary Source
    # ──────────────────────────────────────────────────────────────────

    async def get_user_positions(self, user_address: str) -> List[Position]:
        """
        Fetches open positions for a user via the Polymarket Data API.
        
        Args:
            user_address: Wallet address (0x...)
            
        Returns:
            List of Position models.
        """
        user_address = user_address.lower()
        client = await self.get_client()
        
        try:
            logger.info(f"Fetching REST positions for: {user_address}")
            response = await client.get(
                settings.POSITIONS_API_URL, 
                params={"user": user_address}
            )
            response.raise_for_status()
            data = response.json()

            # Normalize data structure
            raw_positions = []
            if isinstance(data, list):
                raw_positions = data
            elif isinstance(data, dict):
                raw_positions = data.get("value", data.get("positions", []))
                if not raw_positions and "title" in data:
                    raw_positions = [data]

            positions = [Position(**p) for p in raw_positions]
            logger.info(f"Loaded {len(positions)} positions via REST.")
            return positions

        except Exception as e:
            logger.error(f"REST Positions Error: {e}")
            return []

    async def get_user_profile(self, user_address: str) -> UserProfile:
        """
        Fetches user profile/nickname via the Activity API.
        
        Args:
            user_address: Wallet address
            
        Returns:
            UserProfile model.
        """
        user_address = user_address.lower()
        client = await self.get_client()
        
        try:
            logger.info(f"Fetching profile for: {user_address}")
            response = await client.get(
                settings.ACTIVITY_API_URL,
                params={"user": user_address, "limit": 1}
            )
            response.raise_for_status()
            data = response.json()
            # API may return a list or a dict with "value"
            if isinstance(data, list):
                activities = data
            elif isinstance(data, dict):
                activities = data.get("value", data.get("activities", []))
            else:
                activities = []
            
            if activities:
                first = activities[0]
                return UserProfile(
                    id=user_address,
                    name=first.get("name"),
                    pseudonym=first.get("pseudonym"),
                    profileImage=first.get("profileImage"),
                    bio=first.get("bio"),
                    found=True
                )
            
            return UserProfile(id=user_address, notFound=True)

        except Exception as e:
            logger.error(f"Profile Fetch Error: {e}")
            return UserProfile(id=user_address, error=str(e))

    # ──────────────────────────────────────────────────────────────────
    #  GraphQL (Subgraph) - Specialized On-Chain Source
    # ──────────────────────────────────────────────────────────────────

    async def execute_graphql(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Executes a GraphQL query against Goldsky Subgraph."""
        client = await self.get_client()
        try:
            payload = {"query": query, "variables": variables or {}}
            response = await client.post(settings.SUBGRAPH_URL, json=payload)
            response.raise_for_status()
            res_json = response.json()
            
            if "errors" in res_json:
                raise Exception(f"GQL Error: {res_json['errors']}")
            
            return res_json.get("data", {})
        except Exception as e:
            logger.error(f"GraphQL Execution Error: {e}")
            raise

    async def get_user_trades_graph(self, user_address: str) -> List[Trade]:
        """Fetches legacy FPMM trades via GraphQL."""
        query = """
        query GetUserPositions($user: String!) {
          fpmmTransactions(where: {user: $user}, orderBy: timestamp, orderDirection: desc, first: 50) {
            id type timestamp user tradeAmount feeAmount outcomeIndex outcomeTokensAmount
            market { id outcomeTokenPrices collateralVolume tradesQuantity }
          }
        }
        """
        try:
            data = await self.execute_graphql(query, {"user": user_address.lower()})
            raw_trades = data.get("fpmmTransactions", [])
            return [Trade(**t) for t in raw_trades]
        except Exception:
            return []

# Unified client instance
polymarket_client = PolymarketClient()
