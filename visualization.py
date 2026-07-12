# visualization.py
import json
import os
import math
from typing import List, Dict
import numpy as np


def load_results(model: str) -> List[Dict]:
    """加载模型结果"""
    path = f"results/{model}_results.jsonl"
    results = []
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    results.append(json.loads(line))
    return results


def extract_scores(results: List[Dict]) -> Dict:
    """提取分数"""
    scores = {
        "content": [], "language": [], "structure": [], 
        "creativity": [], "total": []
    }
    
    for r in results:
        if r.get("status") == "success":
            eval_data = r.get("evaluation", {})
            if eval_data.get("status") == "success":
                final = eval_data.get("final_scores", {})
                for dim in scores:
                    if dim in final:
                        scores[dim].append(final[dim]["median"])
    
    return scores


def generate_html_report():
    """生成HTML可视化报告"""
    
    deepseek_results = load_results("deepseek")
    kimi_results = load_results("kimi")
    
    deepseek_scores = extract_scores(deepseek_results)
    kimi_scores = extract_scores(kimi_results)
    
    stats = {}
    for model, scores in [("deepseek", deepseek_scores), ("kimi", kimi_scores)]:
        stats[model] = {}
        for dim, vals in scores.items():
            if vals:
                stats[model][dim] = {
                    "mean": round(np.mean(vals), 2),
                    "count": len(vals)
                }
            else:
                stats[model][dim] = {"mean": 0, "count": 0}
    
    essays = {}
    for model, results in [("deepseek", deepseek_results), ("kimi", kimi_results)]:
        essays[model] = []
        for r in results:
            if r.get("status") == "success":
                essays[model].append({
                    "prompt_id": r.get("prompt_id", ""),
                    "title": r.get("prompt_id", ""),
                    "essay": r.get("essay", "")[:500] + "..." if len(r.get("essay", "")) > 500 else r.get("essay", ""),
                    "word_count": r.get("word_count", 0)
                })
    
    kimi_success_count = len([r for r in kimi_results if r.get('status')=='success'])
    kimi_failed_count = len([r for r in kimi_results if r.get('status')!='success'])
    kimi_status_class = "status-success" if kimi_success_count > 0 else "status-failed"
    kimi_status_text = "✓ 正常" if kimi_success_count > 0 else "✗ 失败"
    
    dim_labels = ["content", "language", "structure", "creativity", "total"]
    dim_max = [30, 30, 20, 20, 100]
    dim_names = ["内容", "语言", "结构", "创意", "总分"]
    
    ds_values = []
    km_values = []
    for i, dim in enumerate(dim_labels):
        ds_val = stats['deepseek'].get(dim, {}).get('mean', 0)
        km_val = stats['kimi'].get(dim, {}).get('mean', 0)
        ds_values.append(max(0, min(ds_val, dim_max[i])))
        km_values.append(max(0, min(km_val, dim_max[i])))
    
    cos_vals = []
    sin_vals = []
    for i in range(5):
        angle = math.radians(-90 + i * 72)
        cos_vals.append(round(math.cos(angle), 4))
        sin_vals.append(round(math.sin(angle), 4))
    
    ds_points = []
    km_points = []
    for i in range(5):
        ds_r = ds_values[i] / dim_max[i] * 80
        km_r = km_values[i] / dim_max[i] * 80
        ds_points.append(f"{round(ds_r * cos_vals[i], 2)},{round(ds_r * sin_vals[i], 2)}")
        km_points.append(f"{round(km_r * cos_vals[i], 2)},{round(km_r * sin_vals[i], 2)}")
    
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>ChineseEssay-Bench 可视化报告</title>
    <style>
        body {{
            font-family: "Microsoft YaHei", Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }}
        h1 {{
            color: #333;
            text-align: center;
            border-bottom: 3px solid #4CAF50;
            padding-bottom: 15px;
        }}
        h2 {{
            color: #555;
            margin-top: 30px;
            border-left: 4px solid #4CAF50;
            padding-left: 10px;
        }}
        .model-section {{
            background: white;
            border-radius: 8px;
            padding: 20px;
            margin: 20px 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .score-grid {{
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 15px;
            margin: 20px 0;
        }}
        .score-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 15px;
            border-radius: 8px;
            text-align: center;
        }}
        .score-card h3 {{
            margin: 0 0 10px 0;
            font-size: 14px;
        }}
        .score-value {{
            font-size: 28px;
            font-weight: bold;
        }}
        .essay-box {{
            background: #f9f9f9;
            border: 1px solid #ddd;
            border-radius: 5px;
            padding: 15px;
            margin: 10px 0;
            max-height: 300px;
            overflow-y: auto;
        }}
        .essay-meta {{
            color: #666;
            font-size: 12px;
            margin-bottom: 10px;
        }}
        .comparison-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        .comparison-table th, .comparison-table td {{
            border: 1px solid #ddd;
            padding: 12px;
            text-align: center;
        }}
        .comparison-table th {{
            background: #4CAF50;
            color: white;
        }}
        .comparison-table tr:nth-child(even) {{
            background: #f2f2f2;
        }}
        .status-success {{
            color: green;
            font-weight: bold;
        }}
        .status-failed {{
            color: red;
            font-weight: bold;
        }}
        .chart-bar {{
            height: 30px;
            background: linear-gradient(90deg, #4CAF50, #8BC34A);
            border-radius: 15px;
            display: flex;
            align-items: center;
            justify-content: flex-end;
            padding-right: 10px;
            color: white;
            font-weight: bold;
            margin: 5px 0;
        }}
        .dropdown-container {{
            margin: 20px 0;
        }}
        .essay-select {{
            padding: 10px 15px;
            font-size: 16px;
            border: 2px solid #ddd;
            border-radius: 8px;
            background: white;
            color: #333;
            cursor: pointer;
            min-width: 300px;
            max-width: 100%;
        }}
        .essay-select:hover {{
            border-color: #4CAF50;
        }}
        .essay-select:focus {{
            outline: none;
            border-color: #4CAF50;
            box-shadow: 0 0 0 3px rgba(76, 175, 80, 0.1);
        }}
        .essay-content {{
            display: none;
        }}
        .essay-content.active {{
            display: block;
        }}
        .radar-container {{
            display: flex;
            justify-content: center;
            align-items: center;
            margin: 20px 0;
        }}
        .radar-chart {{
            width: 350px;
            height: 350px;
        }}
    </style>
</head>
<body>
    <h1>ChineseEssay-Bench 评测可视化报告</h1>
    <p style="text-align:center;color:#666;">国产大模型中文作文生成能力对比</p>
    
    <h2>📊 评测概况</h2>
    <table class="comparison-table">
        <tr>
            <th>模型</th>
            <th>成功样本</th>
            <th>失败样本</th>
            <th>状态</th>
        </tr>
        <tr>
            <td><strong>DeepSeek</strong></td>
            <td>{len(deepseek_results)}</td>
            <td>0</td>
            <td class="status-success">✓ 正常</td>
        </tr>
        <tr>
            <td><strong>Kimi</strong></td>
            <td>{kimi_success_count}</td>
            <td>{kimi_failed_count}</td>
            <td class="{kimi_status_class}">{kimi_status_text}</td>
        </tr>
    </table>
    
    <h2>🏆 DeepSeek 能力得分</h2>
    <div class="model-section">
        <div class="score-grid">
            <div class="score-card">
                <h3>总分</h3>
                <div class="score-value">{stats['deepseek'].get('total', {}).get('mean', 0)}</div>
            </div>
            <div class="score-card">
                <h3>内容</h3>
                <div class="score-value">{stats['deepseek'].get('content', {}).get('mean', 0)}</div>
            </div>
            <div class="score-card">
                <h3>语言</h3>
                <div class="score-value">{stats['deepseek'].get('language', {}).get('mean', 0)}</div>
            </div>
            <div class="score-card">
                <h3>结构</h3>
                <div class="score-value">{stats['deepseek'].get('structure', {}).get('mean', 0)}</div>
            </div>
            <div class="score-card">
                <h3>创意</h3>
                <div class="score-value">{stats['deepseek'].get('creativity', {}).get('mean', 0)}</div>
            </div>
        </div>
        
        <h3>维度可视化</h3>
        <div style="margin: 20px 0;">
            <div style="display:flex;align-items:center;margin:8px 0;">
                <span style="width:80px;">总分</span>
                <div style="flex:1;background:#eee;border-radius:15px;">
                    <div class="chart-bar" style="width:{min(stats['deepseek'].get('total', {}).get('mean', 0), 100)}%">
                        {stats['deepseek'].get('total', {}).get('mean', 0)}
                    </div>
                </div>
            </div>
            <div style="display:flex;align-items:center;margin:8px 0;">
                <span style="width:80px;">内容</span>
                <div style="flex:1;background:#eee;border-radius:15px;">
                    <div class="chart-bar" style="width:{min(stats['deepseek'].get('content', {}).get('mean', 0)/30*100, 100)}%;background:linear-gradient(90deg, #2196F3, #03A9F4);">
                        {stats['deepseek'].get('content', {}).get('mean', 0)}
                    </div>
                </div>
            </div>
            <div style="display:flex;align-items:center;margin:8px 0;">
                <span style="width:80px;">语言</span>
                <div style="flex:1;background:#eee;border-radius:15px;">
                    <div class="chart-bar" style="width:{min(stats['deepseek'].get('language', {}).get('mean', 0)/30*100, 100)}%;background:linear-gradient(90deg, #FF9800, #FFC107);">
                        {stats['deepseek'].get('language', {}).get('mean', 0)}
                    </div>
                </div>
            </div>
            <div style="display:flex;align-items:center;margin:8px 0;">
                <span style="width:80px;">结构</span>
                <div style="flex:1;background:#eee;border-radius:15px;">
                    <div class="chart-bar" style="width:{min(stats['deepseek'].get('structure', {}).get('mean', 0)/20*100, 100)}%;background:linear-gradient(90deg, #9C27B0, #E91E63);">
                        {stats['deepseek'].get('structure', {}).get('mean', 0)}
                    </div>
                </div>
            </div>
            <div style="display:flex;align-items:center;margin:8px 0;">
                <span style="width:80px;">创意</span>
                <div style="flex:1;background:#eee;border-radius:15px;">
                    <div class="chart-bar" style="width:{min(stats['deepseek'].get('creativity', {}).get('mean', 0)/20*100, 100)}%;background:linear-gradient(90deg, #f44336, #FF5722);">
                        {stats['deepseek'].get('creativity', {}).get('mean', 0)}
                    </div>
                </div>
            </div>
        </div>
        
    </div>
    
    <h2>🏆 Kimi 能力得分</h2>
    <div class="model-section">
        <div class="score-grid">
            <div class="score-card">
                <h3>总分</h3>
                <div class="score-value">{stats['kimi'].get('total', {}).get('mean', 0)}</div>
            </div>
            <div class="score-card">
                <h3>内容</h3>
                <div class="score-value">{stats['kimi'].get('content', {}).get('mean', 0)}</div>
            </div>
            <div class="score-card">
                <h3>语言</h3>
                <div class="score-value">{stats['kimi'].get('language', {}).get('mean', 0)}</div>
            </div>
            <div class="score-card">
                <h3>结构</h3>
                <div class="score-value">{stats['kimi'].get('structure', {}).get('mean', 0)}</div>
            </div>
            <div class="score-card">
                <h3>创意</h3>
                <div class="score-value">{stats['kimi'].get('creativity', {}).get('mean', 0)}</div>
            </div>
        </div>
        
        <h3>维度可视化</h3>
        <div style="margin: 20px 0;">
            <div style="display:flex;align-items:center;margin:8px 0;">
                <span style="width:80px;">总分</span>
                <div style="flex:1;background:#eee;border-radius:15px;">
                    <div class="chart-bar" style="width:{min(stats['kimi'].get('total', {}).get('mean', 0), 100)}%">
                        {stats['kimi'].get('total', {}).get('mean', 0)}
                    </div>
                </div>
            </div>
            <div style="display:flex;align-items:center;margin:8px 0;">
                <span style="width:80px;">内容</span>
                <div style="flex:1;background:#eee;border-radius:15px;">
                    <div class="chart-bar" style="width:{min(stats['kimi'].get('content', {}).get('mean', 0)/30*100, 100)}%;background:linear-gradient(90deg, #2196F3, #03A9F4);">
                        {stats['kimi'].get('content', {}).get('mean', 0)}
                    </div>
                </div>
            </div>
            <div style="display:flex;align-items:center;margin:8px 0;">
                <span style="width:80px;">语言</span>
                <div style="flex:1;background:#eee;border-radius:15px;">
                    <div class="chart-bar" style="width:{min(stats['kimi'].get('language', {}).get('mean', 0)/30*100, 100)}%;background:linear-gradient(90deg, #FF9800, #FFC107);">
                        {stats['kimi'].get('language', {}).get('mean', 0)}
                    </div>
                </div>
            </div>
            <div style="display:flex;align-items:center;margin:8px 0;">
                <span style="width:80px;">结构</span>
                <div style="flex:1;background:#eee;border-radius:15px;">
                    <div class="chart-bar" style="width:{min(stats['kimi'].get('structure', {}).get('mean', 0)/20*100, 100)}%;background:linear-gradient(90deg, #9C27B0, #E91E63);">
                        {stats['kimi'].get('structure', {}).get('mean', 0)}
                    </div>
                </div>
            </div>
            <div style="display:flex;align-items:center;margin:8px 0;">
                <span style="width:80px;">创意</span>
                <div style="flex:1;background:#eee;border-radius:15px;">
                    <div class="chart-bar" style="width:{min(stats['kimi'].get('creativity', {}).get('mean', 0)/20*100, 100)}%;background:linear-gradient(90deg, #f44336, #FF5722);">
                        {stats['kimi'].get('creativity', {}).get('mean', 0)}
                    </div>
                </div>
            </div>
        </div>
        
    </div>
    
    <h2>🎯 能力对比雷达图</h2>
    <div class="model-section">
        <div class="radar-container">
            <svg class="radar-chart" viewBox="0 0 200 200">
                <g transform="translate(100, 100)">
                    <circle cx="0" cy="0" r="80" fill="none" stroke="#eee" stroke-width="1"/>
                    <circle cx="0" cy="0" r="60" fill="none" stroke="#eee" stroke-width="1"/>
                    <circle cx="0" cy="0" r="40" fill="none" stroke="#eee" stroke-width="1"/>
                    <circle cx="0" cy="0" r="20" fill="none" stroke="#eee" stroke-width="1"/>
                    
                    {''.join([f'<line x1="0" y1="0" x2="{round(80*cos_vals[i], 2)}" y2="{round(80*sin_vals[i], 2)}" stroke="#eee" stroke-width="1"/>' for i in range(5)])}
                    
                    <polygon points="{', '.join(ds_points)}" fill="rgba(76, 175, 80, 0.3)" stroke="#4CAF50" stroke-width="2"/>
                    <polygon points="{', '.join(km_points)}" fill="rgba(156, 39, 176, 0.3)" stroke="#9C27B0" stroke-width="2"/>
                    
                    {''.join([f'<text x="{85*cos_vals[i]}" y="{85*sin_vals[i]}" text-anchor="middle" font-size="12" fill="#666">{dim_names[i]}</text>' for i in range(5)])}
                    
                    {''.join([f'<circle cx="{ds_points[i].split(",")[0]}" cy="{ds_points[i].split(",")[1]}" r="3" fill="#4CAF50"/>' for i in range(5)])}
                    {''.join([f'<circle cx="{km_points[i].split(",")[0]}" cy="{km_points[i].split(",")[1]}" r="3" fill="#9C27B0"/>' for i in range(5)])}
                </g>
            </svg>
        </div>
        <div style="text-align:center;">
            <span style="display:inline-block;margin-right:30px;">
                <span style="display:inline-block;width:20px;height:15px;background:rgba(76, 175, 80, 0.5);border:2px solid #4CAF50;border-radius:3px;margin-right:8px;"></span>
                DeepSeek
            </span>
            <span style="display:inline-block;">
                <span style="display:inline-block;width:20px;height:15px;background:rgba(156, 39, 176, 0.5);border:2px solid #9C27B0;border-radius:3px;margin-right:8px;"></span>
                Kimi
            </span>
        </div>
    </div>
    
    <h2>📝 DeepSeek 生成作文示例</h2>
    <div class="model-section">
        <div class="dropdown-container">
            <select class="essay-select" id="deepseek-select" onchange="showDeepseekEssay(this.value)">
                <option value="">请选择题目...</option>
"""

    for i, essay_data in enumerate(essays.get("deepseek", [])):
        html += f"""
                <option value="ds-{i}">{essay_data['title']} ({essay_data['word_count']}字)</option>
"""

    html += """
            </select>
        </div>
"""

    for i, essay_data in enumerate(essays.get("deepseek", [])):
        html += f"""
        <div class="essay-content" id="ds-content-{i}">
            <div class="essay-meta">
                题目: {essay_data['title']} | 字数: {essay_data['word_count']}
            </div>
            <div class="essay-box">
                {essay_data['essay'].replace(chr(10), '<br>')}
            </div>
        </div>
"""

    html += """
    </div>
    
    <h2>📝 Kimi 生成作文示例</h2>
    <div class="model-section">
        <div class="dropdown-container">
            <select class="essay-select" id="kimi-select" onchange="showKimiEssay(this.value)">
                <option value="">请选择题目...</option>
"""

    for i, essay_data in enumerate(essays.get("kimi", [])):
        html += f"""
                <option value="km-{i}">{essay_data['title']} ({essay_data['word_count']}字)</option>
"""

    html += """
            </select>
        </div>
"""

    for i, essay_data in enumerate(essays.get("kimi", [])):
        html += f"""
        <div class="essay-content" id="km-content-{i}">
            <div class="essay-meta">
                题目: {essay_data['title']} | 字数: {essay_data['word_count']}
            </div>
            <div class="essay-box">
                {essay_data['essay'].replace(chr(10), '<br>')}
            </div>
        </div>
"""

    html += """
    </div>
    
    <script>
        function showDeepseekEssay(selected) {
            var contents = document.querySelectorAll('[id^=\"ds-content-\"]');
            contents.forEach(function(el) {
                el.classList.remove('active');
            });
            if (selected) {
                var id = selected.replace('ds-', 'ds-content-');
                var el = document.getElementById(id);
                if (el) el.classList.add('active');
            }
        }
        
        function showKimiEssay(selected) {
            var contents = document.querySelectorAll('[id^=\"km-content-\"]');
            contents.forEach(function(el) {
                el.classList.remove('active');
            });
            if (selected) {
                var id = selected.replace('km-', 'km-content-');
                var el = document.getElementById(id);
                if (el) el.classList.add('active');
            }
        }
    </script>
    
    <h2>📋 评分详情</h2>
    <div class="model-section">
        <table class="comparison-table">
            <tr>
                <th>题目ID</th>
                <th>DeepSeek评分</th>
                <th>Kimi评分</th>
                <th>评分一致性</th>
            </tr>
"""

    for r in deepseek_results:
        prompt_id = r.get("prompt_id", "")
        eval_data = r.get("evaluation", {})
        
        ds_scores = "N/A"
        km_scores = "N/A"
        consistency = "N/A"
        
        if eval_data.get("status") == "success":
            final = eval_data.get("final_scores", {})
            ds_score = final.get("total", {}).get("median", 0)
            ds_scores = f"{ds_score:.1f}"
            
            all_scores = final.get("total", {}).get("all_scores", {})
            km_score = all_scores.get("kimi", 0)
            km_scores = f"{km_score:.1f}" if km_score else "失败"
            
            consistency = eval_data.get("consistency", "unknown")
        
        html += f"""
            <tr>
                <td>{prompt_id}</td>
                <td>{ds_scores}</td>
                <td>{km_scores}</td>
                <td>{consistency}</td>
            </tr>
"""

    html += """
        </table>
    </div>
"""
    
    material_categories = {
        "历史人物": ["苏轼", "苏东坡", "李白", "杜甫", "鲁迅", "屈原", "司马迁", 
                    "陶渊明", "诸葛亮", "曹操", "文天祥", "岳飞"],
        "现代人物": ["袁隆平", "钟南山", "张桂梅", "黄文秀", "屠呦呦", "钱学森",
                    "邓稼先", "焦裕禄", "雷锋", "王进喜"],
        "外国人物": ["爱迪生", "居里夫人", "海伦凯勒", "贝多芬", "霍金", "爱因斯坦"],
        "经典意象": ["梅花", "竹子", "松树", "蜡烛", "灯塔", "航船", "雄鹰"],
        "常见事件": ["红军", "长征", "抗疫", "疫情", "航天", "宇航员", "奥运会"]
    }
    
    def count_materials(essays_list):
        counts = {}
        for category, materials in material_categories.items():
            counts[category] = {}
            for material in materials:
                count = sum(1 for e in essays_list if material in e['essay'])
                counts[category][material] = count
        return counts
    
    ds_material_counts = count_materials(essays.get("deepseek", []))
    km_material_counts = count_materials(essays.get("kimi", []))
    
    html += """
    <h2>📊 素材同质化详情分析</h2>
    <div class="model-section">
        <h3>各维度高频素材对比</h3>
        <p style="color:#666;">以下统计了两模型作文中各类素材的使用频率，反映出素材同质化问题的严重程度。</p>
"""
    
    for category, materials in material_categories.items():
        html += f"""
        <div style="margin:20px 0;">
            <h4>{category}</h4>
            <table class="comparison-table" style="margin:10px 0;">
                <tr>
                    <th>素材</th>
                    <th>DeepSeek</th>
                    <th>Kimi</th>
                </tr>
"""
        for material in materials[:8]:
            ds_count = ds_material_counts.get(category, {}).get(material, 0)
            km_count = km_material_counts.get(category, {}).get(material, 0)
            ds_total = len(essays.get("deepseek", []))
            km_total = len(essays.get("kimi", []))
            ds_ratio = f"{ds_count/ds_total*100:.1f}%" if ds_total else "0%"
            km_ratio = f"{km_count/km_total*100:.1f}%" if km_total else "0%"
            html += f"""
                <tr>
                    <td>{material}</td>
                    <td>{ds_count} ({ds_ratio})</td>
                    <td>{km_count} ({km_ratio})</td>
                </tr>
"""
        html += """
            </table>
        </div>
"""
    
    all_ds_counts = [count for cat in ds_material_counts.values() for count in cat.values()]
    all_km_counts = [count for cat in km_material_counts.values() for count in cat.values()]
    ds_total_usage = sum(all_ds_counts)
    km_total_usage = sum(all_km_counts)
    ds_essays_count = len(essays.get("deepseek", []))
    km_essays_count = len(essays.get("kimi", []))
    
    ds_avg_usage = ds_total_usage / ds_essays_count if ds_essays_count else 0
    km_avg_usage = km_total_usage / km_essays_count if km_essays_count else 0
    
    ds_high_freq = [m for cat, items in ds_material_counts.items() for m, c in items.items() if c > ds_essays_count * 0.1]
    km_high_freq = [m for cat, items in km_material_counts.items() for m, c in items.items() if c > km_essays_count * 0.1]
    
    all_high_freq = list(set(ds_high_freq + km_high_freq))
    
    if ds_avg_usage > 1 or km_avg_usage > 1 or len(all_high_freq) > 3:
        severity = "严重"
        color = "#e74c3c"
    elif ds_avg_usage > 0.5 or km_avg_usage > 0.5 or len(all_high_freq) > 1:
        severity = "中等"
        color = "#f39c12"
    else:
        severity = "轻微"
        color = "#27ae60"
    
    findings = []
    if len(all_high_freq) >= 3:
        findings.append(f"<p><strong>素材高度集中</strong>：两模型频繁使用{', '.join(all_high_freq[:5])}等常见素材</p>")
    elif len(all_high_freq) >= 1:
        findings.append(f"<p><strong>部分素材集中</strong>：{', '.join(all_high_freq)}等素材出现频率较高</p>")
    else:
        findings.append("<p><strong>素材分布均匀</strong>：未发现明显的高频集中素材</p>")
    
    if ds_avg_usage > km_avg_usage * 1.5:
        findings.append(f"<p><strong>DeepSeek同质化更明显</strong>：平均每篇使用{ds_avg_usage:.1f}个常见素材，高于Kimi的{km_avg_usage:.1f}个</p>")
    elif km_avg_usage > ds_avg_usage * 1.5:
        findings.append(f"<p><strong>Kimi同质化更明显</strong>：平均每篇使用{km_avg_usage:.1f}个常见素材，高于DeepSeek的{ds_avg_usage:.1f}个</p>")
    elif ds_avg_usage > 0.5 or km_avg_usage > 0.5:
        findings.append(f"<p><strong>两模型同质化程度相近</strong>：DeepSeek平均{ds_avg_usage:.1f}个/篇，Kimi平均{km_avg_usage:.1f}个/篇</p>")
    
    if severity in ["严重", "中等"]:
        findings.append("<p><strong>个性化选材不足</strong>：建议增加日常生活、个人经历等独特素材的使用</p>")
    
    html += f"""
        <h3>同质化核心发现</h3>
        <div style="background:#fff3e0;border-left:4px solid {color};padding:15px;margin:15px 0;">
            <p style="font-weight:bold;color:{color};margin-bottom:10px;">同质化严重程度：{severity}</p>
"""
    for finding in findings:
        html += finding
    
    html += """
        </div>
        
        <h3>优化建议</h3>
        <ul>
            <li>构建教育专用语料库，按主题、年级、文体分类丰富素材</li>
            <li>引入个性化素材推荐机制</li>
            <li>增加当代人物、时事素材、地方文化等多元内容</li>
        </ul>
    </div>
"""
    
    if kimi_failed_count > 0:
        html += """
    <h2>⚠️ 问题分析</h2>
    <div class="model-section">
        <h3>Kimi API 限流问题</h3>
        <p>Kimi API 返回 429 Too Many Requests 错误，可能原因：</p>
        <ul>
            <li>免费额度请求频率限制（通常每分钟3-5次）</li>
            <li>并发请求过多</li>
            <li>需要增加请求间隔至 10-15 秒</li>
        </ul>
        <p><strong>建议：</strong></p>
        <ul>
            <li>购买 Kimi 付费额度</li>
            <li>或仅使用 DeepSeek 进行评测</li>
            <li>或将请求间隔增加至 15 秒以上</li>
        </ul>
    </div>
"""
    
    html += """
    <div style="text-align:center;margin-top:40px;color:#999;padding:20px;">
        <p>ChineseEssay-Bench 评测报告 | 生成时间: 2024</p>
    </div>
</body>
</html>
"""
    
    output_path = "results/visual_report.html"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"可视化报告已生成: {output_path}")
    return output_path


if __name__ == "__main__":
    generate_html_report()