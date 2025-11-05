import sys
from loguru import logger
from config.settings import Settings

def setup_logger(settings: Settings) -> None:
    logger.remove()
    
    logger.add(
        sys.stderr,
        format=settings.log_format,
        level=settings.log_level,
        colorize=True
    )
    
    logger.add(
        "logs/grass_bot_{time:YYYY-MM-DD}.log",
        format=settings.log_format,
        level=settings.log_level,
        rotation=settings.log_rotation,
        retention=settings.log_retention,
        compression="zip"
    )
    
    logger.info("Logger initialized successfully")
