# main.py
import os
import json
from evaluation_pipeline import ChineseEssayBench
from defect_analyzer import DefectAnalyzer


def load_prompts(path: str):
    """加载题目"""
    prompts = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                prompts.append(json.loads(line))
    return prompts


def main():
    print("=" * 60)
    print("ChineseEssay-Bench 评测系统")
    print("=" * 60)
    
    # 加载题目
    prompts = load_prompts("data/prompts.jsonl")
    print(f"\n加载题目: {len(prompts)} 道")
    for p in prompts[:5]:  # 只显示前5道
        print(f"  - {p['id']}: {p['title']}")
    if len(prompts) > 5:
        print(f"  ... 共 {len(prompts)} 道")
    
    # 运行评测
    print(f"\n开始评测...")
    bench = ChineseEssayBench(output_dir="results")
    bench.run(prompts[:20], test_models=["deepseek", "kimi"])
    
    # 缺陷诊断
    print(f"\n{'='*60}")
    print("开始缺陷诊断分析...")
    print(f"{'='*60}")
    
    all_results = []
    for model in ["deepseek", "kimi"]:
        path = f"results/{model}_results.jsonl"
        try:
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    all_results.append(json.loads(line.strip()))
            print(f"加载 {model}: 成功")
        except Exception as e:
            print(f"加载 {model}: 失败 - {e}")
    
    analyzer = DefectAnalyzer(all_results)
    defects = analyzer.analyze_all()
    
    report = analyzer.generate_report(defects)
    
    with open("results/defect_report.md", 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n{'='*60}")
    print("全部完成！")
    print(f"{'='*60}")
    print("输出文件:")
    print("  - results/report.json")
    print("  - results/report.md")
    print("  - results/defect_report.md")
    print("  - results/deepseek_results.jsonl")
    print("  - results/kimi_results.jsonl")


if __name__ == "__main__":
    main()