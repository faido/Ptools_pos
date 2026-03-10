import sys
from loguru import logger
from app.core.config import settings

def setup_logging():
    """
    Configures logging using loguru.
    Logs are directed to stdout and a rotating file.
    """
    logger.remove()  # Remove default handler
    
    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )
    
    # Console handler
    logger.add(
        sys.stdout, 
        format=log_format, 
        level=settings.LOG_LEVEL,
        colorize=True
    )
    
    # File handler
    logger.add(
        settings.LOG_FILE,
        format=log_format,
        level=settings.LOG_LEVEL,
        rotation="10 MB",
        retention="1 week",
        compression="zip"
    )

    return logger

# Initialize logger instance
logger = setup_logging()
