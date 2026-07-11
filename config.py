# config.py
import os
from dotenv import load_dotenv

# 加载 .env 文件
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
load_dotenv(env_path)

# 国产大模型API配置（仅DeepSeek和Kimi）
MODEL_CONFIG = {
    "deepseek": {
        "api_key": os.getenv("DEEPSEEK_API_KEY", ""),
        "base_url": "https://api.deepseek.com/v1",
        "model_name": "deepseek-chat",
        "max_tokens": 4096,
        "temperature": 0.7,
    },
    "kimi": {
        "api_key": os.getenv("KIMI_API_KEY", ""),
        "base_url": "https://api.moonshot.cn/v1",
        "model_name": "moonshot-v1-128k",
        "max_tokens": 4096,
        "temperature": 0.7,
    }
}

# 评测模型列表
TEST_MODELS = ["deepseek", "kimi"]
JUDGE_MODELS = ["deepseek", "kimi"]