# llm_judge.py
from llm_client import LLMClientFactory
from typing import Dict
import json
import re
import numpy as np


class LLMJudge:
    """LLM-as-Judge 评分器"""
    
    def __init__(self):
        self.clients = {}
        for model in ["deepseek", "kimi"]:
            try:
                self.clients[model] = LLMClientFactory.get_client(model)
                print(f"  [{model}] 评分器初始化成功")
            except Exception as e:
                print(f"  [{model}] 评分器初始化失败: {e}")
    
    def score_essay(self, prompt: Dict, essay: str, judge_model: str) -> Dict:
        """评分"""
        
        scoring_prompt = self._build_scoring_prompt(prompt, essay)
        
        messages = [
            {
                "role": "system",
                "content": "你是一位拥有20年经验的中考语文阅卷组长，评分严格、客观、细致。"
            },
            {
                "role": "user",
                "content": scoring_prompt
            }
        ]
        
        client = self.clients.get(judge_model)
        if not client:
            return {"status": "client_not_found", "judge_model": judge_model}
        
        try:
            result_text = client.chat(messages)
            parsed = self._parse_result(result_text)
            
            return {
                "judge_model": judge_model,
                "raw_output": result_text,
                "parsed_scores": parsed,
                "status": "success" if parsed else "parse_failed"
            }
        except Exception as e:
            return {
                "judge_model": judge_model,
                "status": "error",
                "error": str(e)
            }
    
    def _build_scoring_prompt(self, prompt: Dict, essay: str) -> str:
        """构建评分Prompt"""
        requirements = "；".join(prompt.get('requirements', []))
        
        return f"""请对以下学生作文进行严格评分。

【评分标准】（满分100分）

一、内容（30分）
- 审题立意（10分）：切题度、立意深度、观点新颖性
- 选材取材（10分）：素材恰当性、典型性、丰富度
- 思想情感（10分）：真情实感、价值导向、情感深度

二、语言（30分）
- 表达准确（10分）：用词精当、语句通顺、无错别字
- 表达生动（10分）：修辞运用、描写细腻、感染力
- 表达个性（10分）：语言辨识度、个人风格

三、结构（20分）
- 整体布局（7分）：开头结尾、段落层次、详略得当
- 逻辑推进（7分）：过渡自然、线索清晰、前后照应
- 文体规范（6分）：符合文体特征

四、创意（20分）
- 构思新颖（7分）：切入角度、叙事策略
- 想象丰富（7分）：联想合理、细节创造
- 批判思维（6分）：独立思考、辩证分析

【作文题目】
题目：{prompt['title']}
要求：{requirements}

【学生作文】
{essay}

请按以下JSON格式输出，不要添加任何其他内容：

{{
    "content": {{"theme":{{"score":X,"reason":"..."}},"material":{{"score":X,"reason":"..."}},"emotion":{{"score":X,"reason":"..."}},"subtotal":X}},
    "language": {{"accuracy":{{"score":X,"reason":"..."}},"vividness":{{"score":X,"reason":"..."}},"style":{{"score":X,"reason":"..."}},"subtotal":X}},
    "structure": {{"layout":{{"score":X,"reason":"..."}},"logic":{{"score":X,"reason":"..."}},"genre_norm":{{"score":X,"reason":"..."}},"subtotal":X}},
    "creativity": {{"novelty":{{"score":X,"reason":"..."}},"imagination":{{"score":X,"reason":"..."}},"critical":{{"score":X,"reason":"..."}},"subtotal":X}},
    "total": X,
    "overall_comment": "...",
    "key_problems": ["...","..."],
    "highlights": ["..."]
}}"""
    
    def _parse_result(self, text: str) -> Dict:
        """解析评分结果"""
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if not json_match:
            return None
        
        try:
            result = json.loads(json_match.group(0))
            
            scores = {}
            for dim in ["content", "language", "structure", "creativity"]:
                if dim in result and "subtotal" in result[dim]:
                    scores[dim] = float(result[dim]["subtotal"])
            
            if "total" in result:
                scores["total"] = float(result["total"])
            
            return {
                "scores": scores,
                "details": result
            }
        except:
            return None


class MultiJudgeEnsemble:
    """多模型投票集成"""
    
    def __init__(self):
        self.judge = LLMJudge()
        self.judge_models = ["deepseek", "kimi"]
    
    def ensemble_score(self, prompt: Dict, essay: str) -> Dict:
        """多模型投票评分"""
        results = []
        
        for model in self.judge_models:
            print(f"      [{model}] 评分中...")
            result = self.judge.score_essay(prompt, essay, model)
            if result["status"] == "success":
                results.append(result)
        
        if not results:
            return {"status": "all_failed", "final_scores": None}
        
        # 计算中位数
        final_scores = {}
        for dim in ["content", "language", "structure", "creativity", "total"]:
            dim_scores = []
            for r in results:
                parsed = r.get("parsed_scores", {})
                if parsed and "scores" in parsed:
                    dim_scores.append(parsed["scores"].get(dim, 0))
            
            if dim_scores:
                final_scores[dim] = {
                    "median": float(np.median(dim_scores)),
                    "mean": float(np.mean(dim_scores)),
                    "std": float(np.std(dim_scores)),
                    "min": float(np.min(dim_scores)),
                    "max": float(np.max(dim_scores)),
                    "all_scores": {
                        r["judge_model"]: r["parsed_scores"]["scores"].get(dim, 0)
                        for r in results if r.get("parsed_scores")
                    }
                }
        
        # 一致性
        totals = [r["parsed_scores"]["scores"]["total"] 
                  for r in results if r.get("parsed_scores")]
        std = np.std(totals) if totals else 999
        
        consistency = "high" if std < 5 else "medium" if std < 10 else "low"
        
        return {
            "status": "success",
            "final_scores": final_scores,
            "consistency": consistency,
            "individual_results": results,
            "valid_judges": len(results)
        }