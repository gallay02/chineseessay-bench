# defect_analyzer.py
import re
from collections import Counter, defaultdict
from typing import List, Dict
import numpy as np
import json


class DefectAnalyzer:
    """缺陷诊断分析器"""
    
    def __init__(self, results: List[Dict]):
        self.results = results
    
    def analyze_all(self) -> Dict:
        """分析所有模型"""
        defects = {}
        
        for model in ["deepseek", "kimi"]:
            model_results = [r for r in self.results 
                           if r["model"] == model and r["status"] == "success"]
            
            if not model_results:
                continue
            
            print(f"\n分析模型: {model} ({len(model_results)} 篇)")
            
            defects[model] = {
                "dimensions": self._analyze_dimensions(model_results),
                "homogenization": self._analyze_homogenization(model_results),
                "mechanical_emotion": self._analyze_mechanical_emotion(model_results),
                "creativity": self._analyze_creativity(model_results)
            }
        
        return defects
    
    def _analyze_dimensions(self, results: List[Dict]) -> Dict:
        """分析维度得分"""
        stats = {}
        for dim in ["content", "language", "structure", "creativity", "total"]:
            scores = []
            for r in results:
                eval_data = r.get("evaluation", {})
                if eval_data.get("status") == "success":
                    final = eval_data.get("final_scores", {})
                    if dim in final:
                        scores.append(final[dim]["median"])
            
            if scores:
                stats[dim] = {
                    "mean": round(np.mean(scores), 2),
                    "std": round(np.std(scores), 2)
                }
        return stats
    
    def _analyze_homogenization(self, results: List[Dict]) -> Dict:
        """分析素材同质化"""
        essays = [r["essay"] for r in results if r.get("essay")]
        
        figures = ["苏轼", "李白", "杜甫", "鲁迅", "袁隆平", "钟南山", 
                   "张桂梅", "司马迁", "屈原", "爱迪生"]
        
        figure_freq = {}
        for figure in figures:
            count = sum(1 for e in essays if figure in e)
            figure_freq[figure] = {
                "count": count,
                "freq": round(count/len(essays), 3) if essays else 0
            }
        
        sorted_figures = sorted(figure_freq.items(), key=lambda x: x[1]["count"], reverse=True)
        top10 = sum(item[1]["count"] for item in sorted_figures[:10])
        index = round(top10/len(essays), 3) if essays else 0
        
        return {
            "top_figures": dict(sorted_figures[:10]),
            "homogenization_index": index,
            "severity": "severe" if index > 0.7 else "moderate" if index > 0.4 else "mild"
        }
    
    def _analyze_mechanical_emotion(self, results: List[Dict]) -> Dict:
        """分析情感机械化"""
        essays = [r["essay"] for r in results if r.get("essay")]
        
        patterns = [
            "我不禁热泪盈眶", "那一刻，我明白了", "我终于懂得了",
            "我深深地感受到", "一股暖流涌上心头", "我的眼睛湿润了",
            "这是我永生难忘的", "我为自己感到骄傲"
        ]
        
        total = 0
        for essay in essays:
            for p in patterns:
                total += essay.count(p)
        
        avg = round(total/len(essays), 2) if essays else 0
        
        return {
            "total_mechanical": total,
            "avg_per_essay": avg,
            "mechanical_index": round(min(avg/3, 1.0), 3),
            "severity": "severe" if avg > 2 else "moderate" if avg > 1 else "mild"
        }
    
    def _analyze_creativity(self, results: List[Dict]) -> Dict:
        """分析创意缺陷"""
        scores = []
        for r in results:
            eval_data = r.get("evaluation", {})
            if eval_data.get("status") == "success":
                final = eval_data.get("final_scores", {})
                if "creativity" in final:
                    scores.append(final["creativity"]["median"])
        
        if not scores:
            return {}
        
        return {
            "mean": round(np.mean(scores), 2),
            "below_12": round(sum(1 for s in scores if s < 12)/len(scores), 3),
            "severity": "severe" if np.mean(scores) < 12 else "moderate" if np.mean(scores) < 15 else "mild"
        }
    
    def generate_report(self, defects: Dict) -> str:
        """生成对比报告"""
        lines = [
            "# 国产大模型中文作文能力缺陷诊断报告",
            "",
            "## 一、能力得分对比",
            "",
            "| 模型 | 总分 | 内容 | 语言 | 结构 | 创意 |",
            "|------|------|------|------|------|------|"
        ]
        
        for model, data in defects.items():
            dims = data.get("dimensions", {})
            total = dims.get("total", {}).get("mean", 0)
            c = dims.get("content", {}).get("mean", 0)
            l = dims.get("language", {}).get("mean", 0)
            s = dims.get("structure", {}).get("mean", 0)
            cr = dims.get("creativity", {}).get("mean", 0)
            lines.append(f"| {model} | {total} | {c} | {l} | {s} | {cr} |")
        
        lines.extend(["", "## 二、缺陷分析", ""])
        
        for model, data in defects.items():
            lines.extend([
                f"### {model}",
                "",
                f"**素材同质化**: 指数 {data['homogenization']['homogenization_index']}, "
                f"严重程度: {data['homogenization']['severity']}",
                f"**情感机械化**: 平均每篇 {data['mechanical_emotion']['avg_per_essay']} 次, "
                f"严重程度: {data['mechanical_emotion']['severity']}",
                f"**创意不足**: 均分 {data['creativity'].get('mean', 0)}, "
                f"低于及格线比例: {data['creativity'].get('below_12', 0)}",
                ""
            ])
        
        lines.extend([
            "## 三、核心发现",
            "",
            "1. **素材高度同质化**: 高频素材反复出现",
            "2. **情感表达机械化**: 程式化表达普遍",
            "3. **创意能力薄弱**: 构思新颖度不足",
            "4. **结构优于内容**: 结构得分普遍高于创意",
            ""
        ])
        
        return '\n'.join(lines)