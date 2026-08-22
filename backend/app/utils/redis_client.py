import os
import json
import redis
from typing import Any
from .logger import get_logger

logger = get_logger('mirofish.redis')

REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')


class RedisClient:
    """
    Cliente singleton de Redis con reconexión automática y manejo seguro de fallos.
    Si Redis no está disponible, realiza un fallback transparente sin colapsar la app.
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(RedisClient, cls).__new__(cls)
            cls._instance._connect()
        return cls._instance
    
    def _connect(self):
        try:
            self.client = redis.Redis.from_url(
                REDIS_URL, 
                decode_responses=True, 
                socket_timeout=1.5,
                socket_connect_timeout=2.0
            )
            self.client.ping()
            self.is_connected = True
            logger.info(f"Conexión con Redis establecida exitosamente ({REDIS_URL}).")
        except Exception as e:
            self.client = None
            self.is_connected = False
            logger.warning(f"No se pudo conectar a Redis ({str(e)}). Operando sin capa de caché.")
    
    def get_json(self, key: str):
        """Obtener y deserializar JSON de Redis"""
        if not self.is_connected:
            return None
        try:
            data = self.client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"Error al leer de Redis (key={key}): {str(e)}")
            return None
    
    def set_json(self, key: str, value: Any, ttl_seconds: int = 900) -> bool:
        """Serializar y guardar JSON en Redis con tiempo de vida (TTL)"""
        if not self.is_connected:
            return False
        try:
            self.client.setex(key, ttl_seconds, json.dumps(value, ensure_ascii=False))
            return True
        except Exception as e:
            logger.error(f"Error al escribir en Redis (key={key}): {str(e)}")
            return False

    def delete(self, key: str) -> bool:
        """Eliminar clave de Redis"""
        if not self.is_connected:
            return False
        try:
            self.client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Error al eliminar de Redis (key={key}): {str(e)}")
            return False

    def delete_pattern(self, pattern: str) -> int:
        """Eliminar claves que coincidan con un patrón"""
        if not self.is_connected:
            return 0
        try:
            keys = self.client.keys(pattern)
            if keys:
                return self.client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Error al eliminar patrón en Redis (pattern={pattern}): {str(e)}")
            return 0

    def set_checkpoint(self, process_type: str, process_id: str, data: Any, step_name: str = "", ttl_seconds: int = 86400) -> bool:
        """Establecer un punto de control (checkpoint) para reanudación de tareas (TTL 24h por defecto)"""
        key = f"checkpoint:{process_type}:{process_id}"
        payload = {
            "process_type": process_type,
            "process_id": process_id,
            "step_name": step_name,
            "data": data
        }
        return self.set_json(key, payload, ttl_seconds=ttl_seconds)

    def get_checkpoint(self, process_type: str, process_id: str) -> Any:
        """Recuperar punto de control (checkpoint) de una tarea"""
        key = f"checkpoint:{process_type}:{process_id}"
        result = self.get_json(key)
        if isinstance(result, dict) and "data" in result:
            return result["data"]
        return result

    def clear_checkpoint(self, process_type: str, process_id: str) -> bool:
        """Limpiar punto de control al finalizar una tarea"""
        key = f"checkpoint:{process_type}:{process_id}"
        return self.delete(key)


# Instancia compartida
redis_client = RedisClient()
