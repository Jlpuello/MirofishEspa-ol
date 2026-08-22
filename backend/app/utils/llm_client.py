"""
Encapsulación del Cliente LLM
Invocaciones unificadas en formato OpenAI
"""

import json
import re
from typing import Optional, Dict, Any, List
from openai import OpenAI

from ..config import Config


class LLMClient:
    """Cliente LLM"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        self.api_key = api_key or Config.LLM_API_KEY
        self.base_url = base_url or Config.LLM_BASE_URL
        self.model = model or Config.LLM_MODEL_NAME
        
        if not self.api_key:
            raise ValueError("LLM_API_KEY no está configurado")
        
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: Optional[Dict] = None
    ) -> str:
        """
        Enviar solicitud de chat al modelo con reintentos automáticos ante alta demanda (503/429/500)

        Args:
            messages: Lista de mensajes
            temperature: Parámetro de temperatura
            max_tokens: Máximo de tokens permitidos
            response_format: Formato de respuesta (ej. modo JSON)

        Returns:
            Texto de respuesta del modelo
        """
        import time
        import hashlib
        from .logger import get_logger
        from .redis_client import redis_client
        logger = get_logger('mirofish.llm')

        # 0. Verificar Caché en Redis para la consulta idéntica
        cache_raw = f"{self.model}:{json.dumps(messages, sort_keys=True)}:{temperature}:{max_tokens}"
        cache_key = f"llm:cache:{hashlib.md5(cache_raw.encode('utf-8')).hexdigest()}"
        cached_content = redis_client.get_json(cache_key)
        if cached_content and isinstance(cached_content, str):
            logger.info("Caché hit (Redis) para respuesta de LLM.")
            return cached_content

        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        
        if response_format:
            kwargs["response_format"] = response_format
        
        max_retries = 8
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(**kwargs)
                content = response.choices[0].message.content or ""
                content = re.sub(r'<think>[\s\S]*?</think>', '', content).strip()
                
                # Guardar respuesta exitosa en Redis (TTL 2 horas)
                if content:
                    redis_client.set_json(cache_key, content, ttl_seconds=7200)
                    
                return content
            except Exception as e:
                err_str = str(e).lower()
                is_retryable = any(code in err_str for code in ["503", "429", "500", "502", "504", "high demand", "unavailable", "rate limit", "resource_exhausted", "quota"])
                
                if is_retryable and attempt < max_retries - 1:
                    default_sleep = (2 ** attempt) * 3 + 2
                    
                    # Extraer el tiempo de espera exacto en inglés o español (ej: "vuelva a intentarlo en 56.9s", "retry in 23.1s", "retryDelay: 56s")
                    delay_match = re.search(r'(?:retry|intentarlo|esperar)\s+(?:in\s+|en\s+)?([\d\.]+)\s*s', str(e), re.IGNORECASE) or \
                                  re.search(r"retrydelay['\"]?:\s*['\"]?([\d\.]+)s", str(e), re.IGNORECASE)
                    if delay_match:
                        suggested_delay = int(float(delay_match.group(1)) + 2.0)
                        sleep_time = max(default_sleep, suggested_delay)
                    else:
                        sleep_time = default_sleep

                    logger.warning("El proveedor de IA reportó cuota/demanda alta (intento %d/%d). Pausando %ds antes del reintento... Error: %s", attempt + 1, max_retries, sleep_time, e)
                    time.sleep(sleep_time)
                    continue
                
                # Si el modelo no soporta el parámetro response_format="json_object", reintentar sin él
                if response_format and ("response_format" in err_str or "unsupported" in err_str):
                    kwargs.pop("response_format", None)
                    continue
                
                raise
    
    def chat_json(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 8192
    ) -> Dict[str, Any]:
        """
        Enviar solicitud de chat y retornar JSON procesado con reparación automática en caso de truncado
        """
        response = self.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"}
        )
        # Limpiar delimitadores de bloque de código Markdown
        cleaned_response = response.strip()
        cleaned_response = re.sub(r'^```(?:json)?\s*\n?', '', cleaned_response, flags=re.IGNORECASE)
        cleaned_response = re.sub(r'\n?```\s*$', '', cleaned_response)
        cleaned_response = cleaned_response.strip()

        try:
            return json.loads(cleaned_response)
        except json.JSONDecodeError:
            try:
                import json_repair
                repaired = json_repair.loads(cleaned_response)
                if isinstance(repaired, dict) and repaired:
                    return repaired
            except Exception as repair_err:
                logger.warning("Falló json_repair: %s", repair_err)
            
            raise ValueError(f"El formato JSON devuelto por el LLM no es válido: {cleaned_response[:200]}...")


