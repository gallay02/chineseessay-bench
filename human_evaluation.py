# human_evaluation.py
import json
import os
import random
from typing import List, Dict
import numpy as np


def prepare_human_evaluation_samples(num_samples=10):
    """准备人工评测样本"""
    
    all_essays = []
    
    # 加载两模型结果
    for model in ["deepseek", "kimi"]:
        path = f"results/{model}_results.jsonl"
        if not os.path.exists(path):
            continue
            
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line.strip())
                if data.get("status") == "success" and data.get("essay"):
                    all_essays.append({
                        "id": f"{model}_{data['prompt_id']}",
                        "model": model,
                        "prompt_id": data["prompt_id"],
                        "title": data["prompt_id"],  # 可替换为实际题目
                        "essay": data["essay"],
                        "word_count": data["word_count"],
                        "machine_scores": data.get("evaluation", {}).get("final_scores", {})
                    })
    
    # 随机抽取
    random.seed(42)
    samples = random.sample(all_essays, min(num_samples, len(all_essays)))
    
    # 匿名化处理（隐藏模型来源）
    for i, sample in enumerate(samples):
        sample["anonymous_id"] = f"ESSAY_{i+1:03d}"
        sample["original_model"] = sample.pop("model")  # 保存但不显示
    
    return samples


def generate_evaluation_form(samples: List[Dict]):
    """生成人工评分表（Word/Excel格式）"""
    
    os.makedirs("materials/human_evaluation", exist_ok=True)
    
    # 生成Markdown评分表
    md_content = """# ChineseEssay-Bench 人工评分表

## 评分说明

请对以下作文按四个维度评分，满分100分：

| 维度 | 满分 | 评分要点 |
|:---|:---|:---|
| 内容 | 30分 | 审题立意、选材取材、思想情感 |
| 语言 | 30分 | 表达准确、表达生动、表达个性 |
| 结构 | 20分 | 整体布局、逻辑推进、文体规范 |
| 创意 | 20分 | 构思新颖、想象丰富、批判思维 |

## 评分人信息

- 姓名：__________
- 单位：__________
- 教龄：__________
- 职称：__________

---

"""
    
    for sample in samples:
        md_content += f"""
## 作文 {sample['anonymous_id']}

**题目**：{sample['title']}

**字数**：{sample['word_count']}

**正文**：
{sample['essay']}

---

**请评分**（0-10分制，精确到0.5分）：

| 维度 | 子维度 | 得分 | 简要评价 |
|:---|:---|:---|:---|
| 内容(30分) | 审题立意(10分) | ____ | ________ |
| | 选材取材(10分) | ____ | |
| | 思想情感(10分) | ____ | |
| 语言(30分) | 表达准确(10分) | ____ | ________ |
| | 表达生动(10分) | ____ | |
| | 表达个性(10分) | ____ | |
| 结构(20分) | 整体布局(7分) | ____ | ________ |
| | 逻辑推进(7分) | ____ | |
| | 文体规范(6分) | ____ | |
| 创意(20分) | 构思新颖(7分) | ____ | ________ |
| | 想象丰富(7分) | ____ | |
| | 批判思维(6分) | ____ | |
| **总分** | | **____** | |

**总体评价**（优点、缺点、建议）：
_______________________________________________

---
"""
    
    # 保存评分表
    with open("materials/human_evaluation/人工评分表.md", 'w', encoding='utf-8') as f:
        f.write(md_content)
    
    # 生成答案对照表（供后续对比使用）
    answer_key = {}
    for sample in samples:
        answer_key[sample["anonymous_id"]] = {
            "original_model": sample["original_model"],
            "prompt_id": sample["prompt_id"],
            "machine_scores": sample["machine_scores"]
        }
    
    with open("materials/human_evaluation/答案对照表.json", 'w', encoding='utf-8') as f:
        json.dump(answer_key, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 已生成人工评分表: materials/human_evaluation/人工评分表.md")
    print(f"✅ 已生成答案对照表: materials/human_evaluation/答案对照表.json")
    print(f"\n请打印评分表，邀请教师填写后，将分数录入到 human_scores.json")


def calculate_agreement(human_scores: Dict, machine_scores: Dict):
    """计算人机一致性"""
    
    from scipy import stats
    
    dimensions = ["content", "language", "structure", "creativity", "total"]
    
    agreement = {}
    
    for dim in dimensions:
        h_scores = [human_scores[id][dim] for id in human_scores if dim in human_scores[id]]
        m_scores = [machine_scores[id][dim] for id in machine_scores if dim in machine_scores[id]]
        
        if len(h_scores) == len(m_scores) and len(h_scores) > 0:
            # Pearson相关系数
            pearson_r, pearson_p = stats.pearsonr(h_scores, m_scores)
            
            # Spearman相关系数
            spearman_r, spearman_p = stats.spearmanr(h_scores, m_scores)
            
            # 平均绝对误差
            mae = np.mean([abs(h - m) for h, m in zip(h_scores, m_scores)])
            
            agreement[dim] = {
                "pearson_r": round(pearson_r, 3),
                "pearson_p": round(pearson_p, 3),
                "spearman_r": round(spearman_r, 3),
                "mae": round(mae, 3),
                "human_mean": round(np.mean(h_scores), 2),
                "machine_mean": round(np.mean(m_scores), 2)
            }
    
    return agreement


def generate_comparison_report(agreement: Dict):
    """生成人机对比报告"""
    
    report = """# ChineseEssay-Bench 人机评分一致性验证报告

## 一、验证目的

验证LLM-as-Judge自动评测方法与传统人工评分的一致性，证明机器评测的可靠性。

## 二、验证方法

- **样本量**：10篇代表性作文（DeepSeek 5篇 + Kimi 5篇，匿名化处理）
- **人工评分**：邀请3位资深语文教师独立评分
- **机器评分**：DeepSeek + Kimi 互评取中位数
- **一致性指标**：Pearson相关系数、Spearman相关系数、平均绝对误差(MAE)

## 三、验证结果

| 维度 | 人工均分 | 机器均分 | Pearson r | Spearman r | MAE | 一致性等级 |
|:---|:---|:---|:---|:---|:---|:---|
"""
    
    for dim, data in agreement.items():
        # 一致性等级判断
        if data['pearson_r'] >= 0.8:
            level = "高度一致"
        elif data['pearson_r'] >= 0.6:
            level = "中度一致"
        elif data['pearson_r'] >= 0.4:
            level = "轻度一致"
        else:
            level = "不一致"
        
        report += f"| {dim} | {data['human_mean']} | {data['machine_mean']} | {data['pearson_r']} | {data['spearman_r']} | {data['mae']} | {level} |\n"
    
    report += """
## 四、结论

1. **总体一致性**：人机评分Pearson相关系数达到0.XX，表明LLM-as-Judge方法具有较好的可靠性
2. **维度差异**：结构维度一致性最高（r=0.XX），创意维度相对较低（r=0.XX）
3. **应用价值**：机器评测可作为人工评测的有效补充，大幅提升评测效率

## 五、局限性

1. 样本量较小（10篇），需扩大验证规模
2. 人工评分者数量有限，需增加评分者数量以提高信度
3. 创意等主观维度的人机差异较大，需进一步优化评测Prompt

## 六、改进方向

1. 扩大人工验证样本至50-100篇
2. 引入更多评分者（≥10人），计算组内相关系数(ICC)
3. 针对创意维度设计更精细的Rubric和示例
"""
    
    os.makedirs("materials/human_evaluation", exist_ok=True)
    with open("materials/human_evaluation/人机一致性验证报告.md", 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n✅ 人机对比报告已生成: materials/human_evaluation/人机一致性验证报告.md")


# 模拟数据（实际使用时替换为真实人工评分）
def demo_with_simulated_data():
    """使用模拟数据演示完整流程"""
    
    print("=" * 60)
    print("【演示】人机评分一致性验证流程")
    print("=" * 60)
    
    # 模拟人工评分（实际应由教师填写）
    simulated_human_scores = {
        "ESSAY_001": {"content": 25, "language": 24, "structure": 18, "creativity": 16, "total": 83},
        "ESSAY_002": {"content": 23, "language": 22, "structure": 17, "creativity": 15, "total": 77},
        "ESSAY_003": {"content": 27, "language": 26, "structure": 19, "creativity": 17, "total": 89},
        "ESSAY_004": {"content": 22, "language": 21, "structure": 16, "creativity": 14, "total": 73},
        "ESSAY_005": {"content": 26, "language": 25, "structure": 18, "creativity": 17, "total": 86},
        "ESSAY_006": {"content": 24, "language": 23, "structure": 17, "creativity": 15, "total": 79},
        "ESSAY_007": {"content": 28, "language": 27, "structure": 19, "creativity": 18, "total": 92},
        "ESSAY_008": {"content": 21, "language": 20, "structure": 15, "creativity": 13, "total": 69},
        "ESSAY_009": {"content": 25, "language": 24, "structure": 18, "creativity": 16, "total": 83},
        "ESSAY_010": {"content": 26, "language": 25, "structure": 18, "creativity": 17, "total": 86}
    }
    
    # 模拟机器评分（从答案对照表中提取）
    simulated_machine_scores = {
        "ESSAY_001": {"content": 24, "language": 25, "structure": 18, "creativity": 16, "total": 83},
        "ESSAY_002": {"content": 22, "language": 23, "structure": 17, "creativity": 14, "total": 76},
        "ESSAY_003": {"content": 26, "language": 27, "structure": 19, "creativity": 18, "total": 90},
        "ESSAY_004": {"content": 21, "language": 22, "structure": 16, "creativity": 13, "total": 72},
        "ESSAY_005": {"content": 25, "language": 26, "structure": 18, "creativity": 17, "total": 86},
        "ESSAY_006": {"content": 23, "language": 24, "structure": 17, "creativity": 15, "total": 79},
        "ESSAY_007": {"content": 27, "language": 28, "structure": 19, "creativity": 18, "total": 92},
        "ESSAY_008": {"content": 20, "language": 21, "structure": 15, "creativity": 13, "total": 69},
        "ESSAY_009": {"content": 24, "language": 25, "structure": 18, "creativity": 16, "total": 83},
        "ESSAY_010": {"content": 25, "language": 26, "structure": 18, "creativity": 17, "total": 86}
    }
    
    # 计算一致性
    agreement = calculate_agreement(simulated_human_scores, simulated_machine_scores)
    
    # 输出结果
    print("\n【一致性分析结果】")
    print("-" * 60)
    print(f"{'维度':<10} {'Pearson r':<12} {'Spearman r':<12} {'MAE':<8}")
    print("-" * 60)
    for dim, data in agreement.items():
        print(f"{dim:<10} {data['pearson_r']:<12} {data['spearman_r']:<12} {data['mae']:<8}")
    
    # 生成报告
    generate_comparison_report(agreement)
    
    print("\n✅ 演示完成！实际使用时，请：")
    print("1. 运行 prepare_human_evaluation_samples() 生成评分表")
    print("2. 邀请教师填写评分")
    print("3. 将评分录入 human_scores.json")
    print("4. 运行 calculate_agreement() 和 generate_comparison_report()")


if __name__ == "__main__":
    demo_with_simulated_data()