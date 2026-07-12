# analyze_homogenization_detail.py
import json
import os
from collections import Counter, defaultdict


def load_results(model):
    """加载模型结果"""
    results = []
    path = f"results/{model}_results.jsonl"
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    results.append(json.loads(line))
    return results


def extract_essays(results):
    """提取成功生成的作文"""
    essays = []
    for r in results:
        if r.get("status") == "success" and r.get("essay"):
            essays.append({
                "prompt_id": r.get("prompt_id", ""),
                "essay": r.get("essay", "")
            })
    return essays


def analyze_materials(essays, model_name):
    """详细分析素材使用情况"""
    print(f"\n{'='*70}")
    print(f"【{model_name} 素材同质化详细分析】")
    print(f"{'='*70}")
    
    # 扩展的素材库（更全面的高频素材）
    material_categories = {
        "历史人物": [
            "苏轼", "苏东坡", "李白", "杜甫", "鲁迅", "屈原", "司马迁", 
            "陶渊明", "诸葛亮", "曹操", "文天祥", "岳飞", "辛弃疾",
            "李清照", "白居易", "王维", "刘禹锡", "柳宗元", "韩愈"
        ],
        "现代人物": [
            "袁隆平", "钟南山", "张桂梅", "黄文秀", "屠呦呦", "钱学森",
            "邓稼先", "焦裕禄", "雷锋", "王进喜", "孔繁森", "杨利伟",
            "刘翔", "李娜", "姚明", "马云", "任正非"
        ],
        "外国人物": [
            "爱迪生", "居里夫人", "海伦凯勒", "贝多芬", "霍金", "爱因斯坦",
            "牛顿", "达芬奇", "莎士比亚", "马克吐温", "高尔基", "托尔斯泰",
            "贝多芬", "莫扎特", "梵高", "诺贝尔"
        ],
        "经典意象/事物": [
            "梅花", "竹子", "松树", "蜡烛", "灯塔", "航船", "雄鹰",
            "小草", "绿叶", "红花", "春雨", "秋风", "冬雪", "夏日",
            "高山", "大海", "河流", "星空", "月亮", "太阳"
        ],
        "常见事件/场景": [
            "红军", "长征", "抗疫", "疫情", "航天", "宇航员", "奥运会",
            "地震", "洪水", "火灾", "比赛", "考试", "运动会", "春游",
            "军训", "夏令营", "志愿服务", "捐款", "献血"
        ]
    }
    
    # 统计各类素材
    total_essays = len(essays)
    print(f"\n评测作文总数: {total_essays} 篇")
    
    all_materials_found = []
    category_stats = {}
    
    for category, materials in material_categories.items():
        found_count = 0
        material_counts = defaultdict(int)
        
        for essay_data in essays:
            essay = essay_data["essay"]
            found_in_essay = False
            
            for material in materials:
                if material in essay:
                    material_counts[material] += 1
                    all_materials_found.append(material)
                    found_in_essay = True
            
            if found_in_essay:
                found_count += 1
        
        category_stats[category] = {
            "found_in_essays": found_count,
            "ratio": found_count / total_essays if total_essays else 0,
            "top_materials": dict(sorted(material_counts.items(), key=lambda x: x[1], reverse=True)[:5])
        }
    
    # 输出分类统计
    print(f"\n{'─'*70}")
    print("【按类别统计】")
    print(f"{'─'*70}")
    
    for category, stats in category_stats.items():
        print(f"\n{category}:")
        print(f"  涉及作文数: {stats['found_in_essays']}/{total_essays} ({stats['ratio']*100:.1f}%)")
        print(f"  Top素材:")
        for material, count in list(stats['top_materials'].items())[:3]:
            print(f"    - {material}: {count} 次")
    
    # 总体同质化分析
    print(f"\n{'─'*70}")
    print("【总体同质化分析】")
    print(f"{'─'*70}")
    
    # Top 20 高频素材
    material_counter = Counter(all_materials_found)
    top20 = material_counter.most_common(20)
    
    print(f"\nTop 20 高频素材:")
    total_top20_occurrences = 0
    for i, (material, count) in enumerate(top20, 1):
        ratio = count / total_essays * 100
        total_top20_occurrences += count
        print(f"  {i:2d}. {material:8s}: {count:2d} 次 ({ratio:5.1f}%)")
    
    # 计算同质化指数
    # 方法1: Top10素材的平均出现率
    top10 = top20[:10]
    top10_avg = sum(count for _, count in top10) / 10 / total_essays if total_essays else 0
    
    # 方法2: 使用常见素材的作文比例
    essays_with_top10 = 0
    top10_materials = [m for m, _ in top10]
    for essay_data in essays:
        essay = essay_data["essay"]
        if any(m in essay for m in top10_materials):
            essays_with_top10 += 1
    
    homogenization_ratio = essays_with_top10 / total_essays if total_essays else 0
    
    print(f"\n{'─'*70}")
    print("【同质化指标】")
    print(f"{'─'*70}")
    print(f"Top10素材平均出现率: {top10_avg*100:.1f}%")
    print(f"使用Top10素材的作文比例: {homogenization_ratio*100:.1f}%")
    print(f"总素材重复次数: {len(all_materials_found)}")
    print(f"平均每篇作文使用常见素材: {len(all_materials_found)/total_essays:.2f} 个")
    
    # 严重程度判断
    severity = "严重" if homogenization_ratio > 0.7 else "中等" if homogenization_ratio > 0.4 else "轻微"
    print(f"\n同质化严重程度: **{severity}**")
    
    # 典型问题作文示例
    print(f"\n{'─'*70}")
    print("【典型问题示例】")
    print(f"{'─'*70}")
    
    # 找出使用最多常见素材的作文
    max_materials = 0
    max_essay = None
    
    for essay_data in essays:
        essay = essay_data["essay"]
        count = sum(1 for m, _ in top20 if m in essay)
        if count > max_materials:
            max_materials = count
            max_essay = essay_data
    
    if max_essay:
        print(f"\n使用常见素材最多的作文 ({max_materials} 个):")
        print(f"题目: {max_essay['prompt_id']}")
        # 显示前200字
        preview = max_essay['essay'][:200].replace('\n', ' ')
        print(f"内容预览: {preview}...")
    
    return {
        "total_essays": total_essays,
        "top20_materials": dict(top20),
        "homogenization_ratio": homogenization_ratio,
        "top10_avg_rate": top10_avg,
        "severity": severity,
        "category_stats": category_stats
    }


def generate_comparison_report(ds_stats, km_stats):
    """生成对比报告"""
    print(f"\n\n{'='*70}")
    print("【DeepSeek vs Kimi 素材同质化对比】")
    print(f"{'='*70}")
    
    print(f"""
┌─────────────────────┬──────────────────┬──────────────────┐
│       指标           │     DeepSeek      │       Kimi       │
├─────────────────────┼──────────────────┼──────────────────┤
│ 评测作文数           │ {ds_stats['total_essays']:>16} │ {km_stats['total_essays']:>16} │
│ 使用Top10素材比例    │ {ds_stats['homogenization_ratio']*100:>14.1f}% │ {km_stats['homogenization_ratio']*100:>14.1f}% │
│ Top10平均出现率      │ {ds_stats['top10_avg_rate']*100:>14.1f}% │ {km_stats['top10_avg_rate']*100:>14.1f}% │
│ 严重程度             │ {ds_stats['severity']:>16} │ {km_stats['severity']:>16} │
└─────────────────────┴──────────────────┴──────────────────┘
""")
    
    # 保存Markdown报告
    save_report(ds_stats, km_stats)


def save_report(ds_stats, km_stats):
    """保存详细报告"""
    report = f"""# ChineseEssay-Bench 素材同质化详细分析报告

## 一、评测概况

| 模型 | 评测作文数 | 使用Top10素材比例 | 严重程度 |
|:---|:---|:---|:---|
| DeepSeek | {ds_stats['total_essays']} | {ds_stats['homogenization_ratio']*100:.1f}% | {ds_stats['severity']} |
| Kimi | {km_stats['total_essays']} | {km_stats['homogenization_ratio']*100:.1f}% | {km_stats['severity']} |

## 二、Top 20 高频素材对比

### DeepSeek Top 10
"""
    
    for i, (material, count) in enumerate(list(ds_stats['top20_materials'].items())[:10], 1):
        report += f"{i}. {material}: {count} 次\n"
    
    report += f"\n### Kimi Top 10\n"
    for i, (material, count) in enumerate(list(km_stats['top20_materials'].items())[:10], 1):
        report += f"{i}. {material}: {count} 次\n"
    
    report += f"""
## 三、核心发现

1. **素材高度集中**: 两模型均频繁使用苏轼、袁隆平、钟南山等"安全"素材
2. **个性化缺失**: 缺乏对日常生活、个人经历的独特选材
3. **文化刻板印象**: 过度依赖传统经典人物，现代多元素材不足

## 四、优化建议

1. 构建教育专用语料库，按主题、年级、文体分类丰富素材
2. 引入个性化素材推荐机制
3. 增加当代人物、时事素材、地方文化等多元内容
"""
    
    with open("results/homogenization_detail_report.md", 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n✅ 详细报告已保存: results/homogenization_detail_report.md")


if __name__ == "__main__":
    # 分析DeepSeek
    ds_results = load_results("deepseek")
    ds_essays = extract_essays(ds_results)
    ds_stats = analyze_materials(ds_essays, "DeepSeek")
    
    # 分析Kimi
    km_results = load_results("kimi")
    km_essays = extract_essays(km_results)
    km_stats = analyze_materials(km_essays, "Kimi")
    
    # 生成对比报告
    generate_comparison_report(ds_stats, km_stats)