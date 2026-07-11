# evaluation_pipeline.py
from essay_generator import EssayGenerator
from llm_judge import MultiJudgeEnsemble
from typing import List, Dict
import json
import os
import time
from datetime import datetime


class ChineseEssayBench:
    """评测系统"""
    
    def __init__(self, output_dir: str = "results"):
        self.output_dir = output_dir
        self.generator = EssayGenerator()
        self.judge = MultiJudgeEnsemble()
        os.makedirs(os.path.join(output_dir, "checkpoints"), exist_ok=True)
        self.global_delay = 1.0  # 全局额外延迟
    
    def run(self, prompts: List[Dict], test_models: List[str] = None):
        """运行评测"""
        if test_models is None:
            test_models = ["deepseek", "kimi"]
        
        all_results = []
        
        for model in test_models:
            print(f"\n{'='*60}")
            print(f"评测模型: {model}")
            print(f"{'='*60}")
            
            model_results = []
            
            for i, prompt in enumerate(prompts):
                print(f"\n  [{i+1}/{len(prompts)}] {prompt['id']}: {prompt['title'][:20]}...")
                
                # 生成作文
                print(f"    生成作文...")
                try:
                    essay = self.generator.generate(prompt, model)
                    word_count = len(essay)
                    print(f"    完成，字数: {word_count}")
                except Exception as e:
                    print(f"    生成失败: {e}")
                    # 保存失败记录
                    model_results.append({
                        "prompt_id": prompt["id"],
                        "model": model,
                        "status": "generation_failed",
                        "error": str(e)
                    })
                    time.sleep(self.global_delay)
                    continue
                
                # 全局延迟
                time.sleep(self.global_delay)
                
                # 评测
                print(f"    多模型评测...")
                try:
                    evaluation = self.judge.ensemble_score(prompt, essay)
                except Exception as e:
                    print(f"    评测失败: {e}")
                    evaluation = {"status": "error", "error": str(e)}
                
                result = {
                    "prompt_id": prompt["id"],
                    "model": model,
                    "essay": essay,
                    "word_count": word_count,
                    "evaluation": evaluation,
                    "timestamp": datetime.now().isoformat(),
                    "status": "success" if evaluation.get("status") == "success" else "failed"
                }
                
                model_results.append(result)
                all_results.append(result)
                
                # 保存检查点
                if (i + 1) % 5 == 0:
                    self._save_checkpoint(model, model_results)
                    print(f"    检查点已保存")
                
                # 题目间延迟
                time.sleep(1.0)
            
            # 保存模型结果
            self._save_model_results(model, model_results)
        
        # 生成报告
        self._generate_report(all_results)
        return all_results
    
    def _save_checkpoint(self, model: str, results: List[Dict]):
        """保存检查点"""
        path = os.path.join(self.output_dir, "checkpoints", f"{model}.jsonl")
        with open(path, 'w', encoding='utf-8') as f:
            for r in results:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
    
    def _save_model_results(self, model: str, results: List[Dict]):
        """保存模型结果"""
        path = os.path.join(self.output_dir, f"{model}_results.jsonl")
        with open(path, 'w', encoding='utf-8') as f:
            for r in results:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        print(f"  结果已保存: {path}")
    
    def _generate_report(self, all_results: List[Dict]):
        """生成报告"""
        import numpy as np
        
        model_stats = {}
        for model in ["deepseek", "kimi"]:
            model_data = [r for r in all_results 
                         if r["model"] == model and r.get("status") == "success"]
            
            if not model_data:
                continue
            
            scores = {dim: [] for dim in ["content", "language", "structure", "creativity", "total"]}
            
            for r in model_data:
                eval_data = r.get("evaluation", {})
                if eval_data.get("status") == "success":
                    for dim in scores:
                        if dim in eval_data.get("final_scores", {}):
                            scores[dim].append(eval_data["final_scores"][dim]["median"])
            
            model_stats[model] = {
                "count": len(model_data),
                "avg_scores": {
                    dim: round(sum(vals)/len(vals), 2) if vals else 0
                    for dim, vals in scores.items()
                }
            }
        
        # 排序
        ranking = sorted(
            model_stats.items(),
            key=lambda x: x[1]["avg_scores"]["total"],
            reverse=True
        )
        
        report = {
            "time": datetime.now().isoformat(),
            "ranking": [
                {
                    "rank": i+1,
                    "model": m,
                    "total": s["avg_scores"]["total"],
                    "content": s["avg_scores"]["content"],
                    "language": s["avg_scores"]["language"],
                    "structure": s["avg_scores"]["structure"],
                    "creativity": s["avg_scores"]["creativity"]
                }
                for i, (m, s) in enumerate(ranking)
            ],
            "model_stats": model_stats
        }
        
        # 保存JSON
        with open(os.path.join(self.output_dir, "report.json"), 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        # 保存Markdown
        self._save_markdown(report)
        
        print(f"\n{'='*60}")
        print("评测报告已生成")
        print(f"  JSON: {self.output_dir}/report.json")
        print(f"  Markdown: {self.output_dir}/report.md")
        print(f"{'='*60}")
    
    def _save_markdown(self, report: Dict):
        """保存Markdown报告"""
        lines = [
            "# ChineseEssay-Bench 评测报告",
            f"\n评测时间: {report['time']}",
            "\n## 排行榜",
            "\n| 排名 | 模型 | 总分 | 内容 | 语言 | 结构 | 创意 |",
            "|------|------|------|------|------|------|------|"
        ]
        
        for item in report["ranking"]:
            lines.append(
                f"| {item['rank']} | {item['model']} | {item['total']} | "
                f"{item['content']} | {item['language']} | "
                f"{item['structure']} | {item['creativity']} |"
            )
        
        lines.extend([
            "",
            "## 各模型详细统计",
            ""
        ])
        
        for model, stats in report["model_stats"].items():
            lines.extend([
                f"### {model}",
                f"- 有效样本: {stats['count']}",
                f"- 内容均分: {stats['avg_scores']['content']}",
                f"- 语言均分: {stats['avg_scores']['language']}",
                f"- 结构均分: {stats['avg_scores']['structure']}",
                f"- 创意均分: {stats['avg_scores']['creativity']}",
                f"- 总分均分: {stats['avg_scores']['total']}",
                ""
            ])
        
        with open(os.path.join(self.output_dir, "report.md"), 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))