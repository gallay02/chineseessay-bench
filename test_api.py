# test_api.py
from config import MODEL_CONFIG
from llm_client import LLMClientFactory


import os
import sys

# 确保当前目录在路径中（Windows需要）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import MODEL_CONFIG
from llm_client import LLMClientFactory


def test_model(model_name):
    print(f"\n{'='*50}")
    print(f"测试模型: {model_name}")
    print(f"{'='*50}")
    
    # 检查配置是否存在
    if model_name not in MODEL_CONFIG:
        print(f"✗ 配置不存在: {model_name}")
        return False
    
    # 检查API密钥
    config = MODEL_CONFIG[model_name]
    if not config.get("api_key"):
        print(f"✗ API密钥未设置")
        return False
    
    try:
        client = LLMClientFactory.get_client(model_name)
        messages = [
            {"role": "user", "content": "你好，请用一句话介绍自己。"}
        ]
        response = client.chat(messages)
        print(f"响应: {response[:100]}...")
        print("✓ 连接成功")
        return True
    except Exception as e:
        print(f"✗ 连接失败: {e}")
        return False


# 测试所有配置中的模型
if __name__ == "__main__":
    # 加载环境变量
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
    if os.path.exists(env_path):
        with open(env_path, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' in line:
                    if line.startswith('export '):
                        line = line[7:]
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    os.environ[key] = value
                    print(f"已加载: {key}=***")
    
    # 只测试配置中存在的模型
    print(f"配置中的模型: {list(MODEL_CONFIG.keys())}")
    
    for model in MODEL_CONFIG.keys():
        test_model(model)