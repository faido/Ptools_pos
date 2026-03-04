from fastapi import FastAPI, Request, HTTPException, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import uvicorn
import os

from logger import logger
from services.subgraph_client import subgraph_client

app = FastAPI(title="Polymarket Profile App")

# Настраиваем шаблонизатор Jinja2
# Убедимся, что директория templates существует
os.makedirs("templates", exist_ok=True)
templates = Jinja2Templates(directory="templates")

@app.on_event("startup")
async def startup_event():
    logger.info("Приложение успешно запущено. Инициализация...")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Приложение остановлено.")

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Главная страница с поиском"""
    logger.info("Запрошена главная страница.")
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/search")
async def search_profile(address: str = Form(...)):
    """Обрабатывает форму поиска и редиректит на страницу профиля"""
    address = address.strip()
    logger.info(f"Поиск адреса: {address}")
    if not address.startswith("0x"):
        # Добавляем базовую нормализацию
        pass
    return RedirectResponse(url=f"/profile/{address}", status_code=303)


@app.get("/profile/{address}", response_class=HTMLResponse)
async def get_profile(request: Request, address: str):
    """Страница профиля пользователя"""
    logger.info(f"Запрошен профиль пользователя: {address}")
    
    # 1. Получаем профиль
    profile_data = await subgraph_client.get_user_profile(address)
    
    # 2. Получаем позиции (сделки)
    positions = await subgraph_client.get_user_positions(address)
    
    # Расшифровка Timestamp в читаемый вид можно сделать прямо в Jinja
    
    return templates.TemplateResponse(
        "profile.html", 
        {
            "request": request, 
            "address": address,
            "profile": profile_data,
            "positions": positions
        }
    )

if __name__ == "__main__":
    logger.info("Запуск сервера Uvicorn на порту 8000...")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
