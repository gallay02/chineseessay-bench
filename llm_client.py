# llm_client.py
import requests
import time
from typing import Dict, Any
from config import MODEL_CONFIG


class BaseLLMClient:
    """国产大模型统一调用基类"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api_key = config.get("api_key", "")
        self.base_url = config.get("base_url", "")
        self.model_name = config.get("model_name", "")
        self.max_tokens = config.get("max_tokens", 4096)
        self.temperature = config.get("temperature", 0.7)
        self.last_request_time = 0  # 记录上次请求时间
        self.min_interval = 3.0  # 最小请求间隔3秒
    
    def chat(self, messages: list, max_retries: int = 3) -> str:
        raise NotImplementedError
    
    def _wait_for_interval(self):
        """确保请求间隔"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            wait = self.min_interval - elapsed
            print(f"    等待 {wait:.1f} 秒...")
            time.sleep(wait)
        self.last_request_time = time.time()
    
    def _safe_request(self, func, max_retries: int = 3):
        """带重试的请求封装"""
        for attempt in range(max_retries):
            try:
                self._wait_for_interval()  # 等待间隔
                result = func()
                if result:
                    return result
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 429:
                    wait_time = 5 * (2 ** attempt)  # 5, 10, 20秒
                    print(f"    429限流，等待 {wait_time} 秒...")
                    time.sleep(wait_time)
                    if attempt == max_retries - 1:
                        raise
                else:
                    print(f"    HTTP错误 (尝试 {attempt + 1}/{max_retries}): {e}")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)
                    else:
                        raise
            except Exception as e:
                print(f"    请求失败 (尝试 {attempt + 1}/{max_retries}): {str(e)[:80]}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise
        return ""


class DeepSeekClient(BaseLLMClient):
    """DeepSeek API客户端"""
    
    def __init__(self, config):
        super().__init__(config)
        self.min_interval = 2.0  # DeepSeek间隔2秒
    
    def chat(self, messages: list, max_retries: int = 3) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model_name,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "stream": False
        }
        
        def _request():
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=120
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]
        
        return self._safe_request(_request, max_retries)


class KimiClient(BaseLLMClient):
    """Kimi API客户端"""
    
    def __init__(self, config):
        super().__init__(config)
        self.min_interval = 5.0  # Kimi间隔5秒（更严格）
    
    def chat(self, messages: list, max_retries: int = 3) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model_name,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "stream": False
        }
        
        def _request():
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=120
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]
        
        return self._safe_request(_request, max_retries)


class LLMClientFactory:
    """LLM客户端工厂类"""
    
    @staticmethod
    def get_client(model_name: str):
        """根据模型名称获取客户端实例"""
        config = MODEL_CONFIG.get(model_name)
        if not config:
            raise ValueError(f"未知模型: {model_name}")
        
        if model_name == "deepseek":
            return DeepSeekClient(config)
        elif model_name == "kimi":
            return KimiClient(config)
        else:
            raise ValueError(f"未知模型: {model_name}")