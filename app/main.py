from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager
import os

from app.core.config import settings
from app.core.logging import logger
from app.services.polymarket import polymarket_client

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan event manager to handle startup and shutdown logic.
    Ensures that network clients are properly initialized and closed.
    """
    logger.info("Application starting up...")
    yield
    await polymarket_client.close()
    logger.info("Application shutting down...")

app = FastAPI(
    title="Polymarket Portfolio Explorer",
    version="2.0.0",
    lifespan=lifespan
)

# Template setup - assuming templates are in the project root
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Renders the landing page with a search bar."""
    logger.info("Accessing index page.")
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/search")
async def search_profile(address: str = Form(...)):
    """Handles address search and redirects to the profile page."""
    address = address.strip()
    logger.info(f"Searching for address: {address}")
    return RedirectResponse(url=f"/profile/{address}", status_code=303)

@app.get("/profile/{address}", response_class=HTMLResponse)
async def get_profile(request: Request, address: str):
    """
    Fetches and displays the profile and positions for a given address.
    Integrates multiple data sources (REST + GraphQL) if needed.
    """
    address = address.strip()
    logger.info(f"Loading profile for: {address}")

    # Fetch data concurrently (asyncio.gather could be used for speed)
    profile_data = await polymarket_client.get_user_profile(address)
    positions = await polymarket_client.get_user_positions(address)

    # Note: GraphQL positions are available via:
    # trades_gql = await polymarket_client.get_user_trades_graph(address)

    return templates.TemplateResponse(
        "profile.html",
        {
            "request": request,
            "address": address,
            "profile": profile_data.model_dump(),
            "positions": [pos.model_dump() for pos in positions]
        }
    )

if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting server at {settings.HOST}:{settings.PORT}")
    uvicorn.run(
        "app.main:app", 
        host=settings.HOST, 
        port=settings.PORT, 
        reload=settings.RELOAD
    )
