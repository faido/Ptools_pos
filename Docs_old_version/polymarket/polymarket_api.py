"""
Модуль для работы с Polymarket API
"""
import sys
import time
from typing import Any, Dict, List, Optional

import requests
from loguru import logger

from polymarket.config import (
    ACTIVITY_API_URL,
    ACTIVITY_LIMIT,
    ERROR_RETRY_DELAY,
    POSITIONS_API_URL,
    TRADES_API_URL,
    TRADES_FILTER_AMOUNT,
    TRADES_FILTER_TYPE,
    DEFAULT_TIMEOUT,
)


class PolymarketAPIError(Exception):
    """Базовое исключение для ошибок API Polymarket"""
    pass


class PolymarketAPI:
    """Класс для работы с Polymarket API"""
    
    def __init__(self, timeout: int = DEFAULT_TIMEOUT, error_retry_delay: int = ERROR_RETRY_DELAY):
        """
        Инициализация API клиента
        
        Args:
            timeout: Таймаут запросов в секундах
            error_retry_delay: Задержка при ошибках 404 и timeout в секундах
        """
        self.timeout = timeout
        self.error_retry_delay = error_retry_delay
    
    def _handle_api_error(self, error: Exception, user_address: str, operation: str) -> None:
        """
        Обрабатывает ошибки API (404, timeout) с задержкой
        
        Args:
            error: Исключение от requests
            user_address: Адрес пользователя
            operation: Описание операции
        """
        should_wait = False
        error_type = ""
        
        # Проверяем на 404
        if isinstance(error, requests.exceptions.HTTPError):
            if hasattr(error, 'response') and error.response is not None:
                if error.response.status_code == 404:
                    should_wait = True
                    error_type = "404"
        
        # Проверяем на timeout
        if isinstance(error, requests.exceptions.Timeout):
            should_wait = True
            error_type = "timeout"
        
        if should_wait:
            print(
                f"[WARNING] Получена ошибка {error_type} для {user_address} ({operation}). "
                f"Ожидание {self.error_retry_delay} секунд...",
                file=sys.stderr
            )
            time.sleep(self.error_retry_delay)
            print(f"[OK] Задержка завершена, продолжаем работу", file=sys.stderr)
    
    def get_user_name(self, user_address: str) -> Optional[str]:
        """
        Получает имя пользователя из API activity
        
        Args:
            user_address: Адрес кошелька пользователя
            
        Returns:
            Имя пользователя или None, если не найдено
        """
        try:
            response = requests.get(
                ACTIVITY_API_URL,
                params={"user": user_address, "limit": ACTIVITY_LIMIT},
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            if not isinstance(data, list):
                logger.error(f"Неожиданный формат ответа activity API для {user_address}: ожидался список, получен {type(data)}. Данные: {data}")
                return None
            
            if isinstance(data, list) and len(data) > 0:
                name = data[0].get("name", "")
                return name if name else None
        except (requests.exceptions.HTTPError, requests.exceptions.Timeout) as e:
            self._handle_api_error(e, user_address, "получение имени")
            return None
        except requests.RequestException as e:
            logger.warning(f"Не удалось получить имя для {user_address}: {e}")
            print(f"[WARNING] Не удалось получить имя для {user_address}: {e}", file=sys.stderr)
        except Exception as e:
            logger.error(f"Неожиданная ошибка при обработке ответа для {user_address}: {type(e).__name__}: {e}. Данные ответа могут быть некорректными")
            print(f"[WARNING] Ошибка при обработке ответа для {user_address}: {e}", file=sys.stderr)
        
        return None
    
    def get_user_positions(self, user_address: str) -> List[Dict[str, Any]]:
        """
        Получает позиции пользователя
        
        Args:
            user_address: Адрес кошелька пользователя
            
        Returns:
            Список позиций пользователя
            
        Raises:
            PolymarketAPIError: При ошибке запроса или неверном формате ответа
        """
        try:
            response = requests.get(
                POSITIONS_API_URL,
                params={"user": user_address},
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            if not isinstance(data, list):
                logger.error(f"Неожиданный формат ответа positions API для {user_address}: ожидался список, получен {type(data)}. Данные: {data}")
                raise PolymarketAPIError(f"Неожиданный формат ответа API: ожидался список, получен {type(data)}")
            
            return data
        except (requests.exceptions.HTTPError, requests.exceptions.Timeout) as e:
            self._handle_api_error(e, user_address, "получение позиций")
            # После задержки пробрасываем ошибку дальше
            raise PolymarketAPIError(f"Ошибка при запросе позиций для {user_address}: {e}")
        except requests.RequestException as e:
            raise PolymarketAPIError(f"Ошибка при запросе позиций для {user_address}: {e}")
        except ValueError as e:
            raise PolymarketAPIError(f"Ошибка при парсинге JSON для {user_address}: {e}")
    
    def get_user_activity(self, user_address: str, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Получает активность пользователя (сделки)
        
        Args:
            user_address: Адрес кошелька пользователя
            limit: Максимальное количество записей
            
        Returns:
            Список активностей пользователя
            
        Raises:
            PolymarketAPIError: При ошибке запроса или неверном формате ответа
        """
        try:
            response = requests.get(
                ACTIVITY_API_URL,
                params={"user": user_address, "limit": limit},
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            if not isinstance(data, list):
                logger.error(f"Неожиданный формат ответа activity API для {user_address}: ожидался список, получен {type(data)}. Данные: {data}")
                raise PolymarketAPIError(f"Неожиданный формат ответа API: ожидался список, получен {type(data)}")
            
            return data
        except (requests.exceptions.HTTPError, requests.exceptions.Timeout) as e:
            self._handle_api_error(e, user_address, "получение активности")
            # После задержки пробрасываем ошибку дальше
            raise PolymarketAPIError(f"Ошибка при запросе активности для {user_address}: {e}")
        except requests.RequestException as e:
            raise PolymarketAPIError(f"Ошибка при запросе активности для {user_address}: {e}")
        except ValueError as e:
            raise PolymarketAPIError(f"Ошибка при парсинге JSON для {user_address}: {e}")
    
    def get_user_trades(
        self,
        user_address: str,
        filter_type: str = TRADES_FILTER_TYPE,
        filter_amount: int = TRADES_FILTER_AMOUNT
    ) -> List[Dict[str, Any]]:
        """
        Получает сделки пользователя из API trades
        
        Args:
            user_address: Адрес кошелька пользователя
            filter_type: Тип фильтра (CASH)
            filter_amount: Минимальная сумма сделки
            
        Returns:
            Список сделок пользователя
            
        Raises:
            PolymarketAPIError: При ошибке запроса или неверном формате ответа
        """
        try:
            logger.info(f"Запрос сделок для пользователя {user_address}")
            response = requests.get(
                TRADES_API_URL,
                params={
                    "user": user_address,
                    "filterType": filter_type,
                    "filterAmount": filter_amount
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            # Логируем неожиданный формат ответа
            if not isinstance(data, list):
                logger.error(f"Неожиданный формат ответа trades API для {user_address}: ожидался список, получен {type(data)}. Данные: {data}")
                raise PolymarketAPIError(f"Неожиданный формат ответа API: ожидался список, получен {type(data)}")
            
            logger.info(f"Получено {len(data)} сделок для пользователя {user_address}")
            return data
        except (requests.exceptions.HTTPError, requests.exceptions.Timeout) as e:
            self._handle_api_error(e, user_address, "получение сделок")
            # Логируем ошибку
            logger.error(f"Ошибка при запросе сделок для {user_address}: {e}")
            raise PolymarketAPIError(f"Ошибка при запросе сделок для {user_address}: {e}")
        except requests.RequestException as e:
            logger.error(f"Ошибка запроса сделок для {user_address}: {e}")
            raise PolymarketAPIError(f"Ошибка при запросе сделок для {user_address}: {e}")
        except ValueError as e:
            logger.error(f"Ошибка парсинга JSON сделок для {user_address}: {e}")
            raise PolymarketAPIError(f"Ошибка при парсинге JSON для {user_address}: {e}")
        except Exception as e:
            logger.error(f"Неожиданная ошибка при получении сделок для {user_address}: {type(e).__name__}: {e}")
            raise PolymarketAPIError(f"Неожиданная ошибка при получении сделок для {user_address}: {e}")
