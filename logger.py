import sys
from loguru import logger
import os

def setup_logger(log_file: str = "app.log"):
    """
    Настраивает логирование с использованием loguru.
    Логи выводятся в консоль и записываются в файл.
    """
    logger.remove() # Удаляем стандартный обработчик
    
    # Формат логов
    log_format = "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    
    # Обработчик для консоли
    logger.add(sys.stdout, format=log_format, level="INFO")
    
    # Обработчик для файла
    logger.add(
        log_file,
        format=log_format,
        level="INFO",
        rotation="10 MB", # Ротация: новый файл, если старый > 10MB
        retention="1 week", # Храним файлы неделю
        compression="zip" # Сжимаем старые файлы
    )

    return logger

# Инициализируем логгер при импорте модуля
logger = setup_logger()
