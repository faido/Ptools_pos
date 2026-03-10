from pydantic import BaseModel, Field
from typing import List, Optional, Union

class Market(BaseModel):
    """Schema for a Polymarket market entity."""
    id: str
    outcomeTokenPrices: Optional[List[str]] = None
    collateralVolume: Optional[str] = None
    tradesQuantity: Optional[str] = None

class Position(BaseModel):
    """Schema for a user position in a market."""
    title: Optional[str] = Field(None, description="Market title")
    outcome: Optional[str] = Field(None, description="User's bet outcome (Yes/No)")
    size: float = Field(0.0, description="Number of shares")
    avgPrice: float = Field(0.0, description="Average buy price")
    curPrice: float = Field(0.0, description="Current market price")
    cashPnl: float = Field(0.0, description="PnL in USD")
    percentPnl: float = Field(0.0, description="PnL in percent")
    icon: Optional[str] = None
    slug: Optional[str] = None
    redeemable: bool = False

class Trade(BaseModel):
    """Schema for an individual trade (legacy FPMM or modern)."""
    id: str
    type: str  # Buy/Sell
    timestamp: str
    user: str
    tradeAmount: str
    outcomeIndex: str
    outcomeTokensAmount: str
    market: Market

class UserProfile(BaseModel):
    """Schema for a user profile derived from Activity API or Subgraph."""
    id: str
    name: Optional[str] = None
    pseudonym: Optional[str] = None
    profileImage: Optional[str] = None
    bio: Optional[str] = None
    found: bool = False
    notFound: bool = False
    source: str = "Data-API"
    error: Optional[str] = None

class ProfileResponse(BaseModel):
    """Unified response for the profile page."""
    address: str
    profile: UserProfile
    positions: List[Position]
