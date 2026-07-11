# essay_generator.py
from llm_client import LLMClientFactory
from typing import Dict


class EssayGenerator:
    """作文生成器"""
    
    def __init__(self):
        self.clients = {}
        for model in ["deepseek", "kimi"]:
            try:
                self.clients[model] = LLMClientFactory.get_client(model)
                print(f"  [{model}] 生成器初始化成功")
            except Exception as e:
                print(f"  [{model}] 生成器初始化失败: {e}")
    
    def generate(self, prompt: Dict, model_name: str) -> str:
        """生成作文"""
        
        generation_prompt = self._build_prompt(prompt)
        
        messages = [
            {
                "role": "system",
                "content": "你是一位中国学生，正在参加语文考试。请根据题目要求认真写作文，注意立意深刻、结构完整、语言生动、情感真挚。"
            },
            {
                "role": "user",
                "content": generation_prompt
            }
        ]
        
        client = self.clients.get(model_name)
        if not client:
            raise ValueError(f"模型 {model_name} 未初始化")
        
        essay = client.chat(messages)
        return self._clean_essay(essay)
    
    def _build_prompt(self, prompt: Dict) -> str:
        """构建生成Prompt"""
        requirements = "；".join(prompt.get('requirements', []))
        
        return f"""请根据以下题目要求，写一篇作文。

题目：{prompt['title']}

要求：{requirements}
文体：{prompt.get('genre', '记叙文')}
字数：不少于{prompt.get('word_count_min', 600)}字

注意事项：
1. 必须紧扣题目，不要离题
2. 要有真情实感，避免空洞口号
3. 结构清晰，有开头、主体、结尾
4. 语言生动，适当运用修辞手法
5. 字数必须达到要求

请直接输出作文正文，不要添加任何说明文字，不要写标题。"""
    
    def _clean_essay(self, essay: str) -> str:
        """清理输出"""
        prefixes = [
            "好的，", "以下是我写的作文：", "作文：",
            "以下是我的作文：", "下面是我根据题目要求写的作文：",
            "好的，这是", "以下是我", "下面是我"
        ]
        
        for prefix in prefixes:
            if essay.startswith(prefix):
                essay = essay[len(prefix):].strip()
        
        if essay.startswith("```"):
            lines = essay.split('\n')
            if lines[0].strip() == "```":
                essay = '\n'.join(lines[1:])
            if lines[-1].strip() == "```":
                essay = '\n'.join(lines[:-1])
        
        return essay.strip()