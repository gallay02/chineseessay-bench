import streamlit as st
import json
import os
import numpy as np
from scipy import stats

BASE_DIR = "materials/human_evaluation"
os.makedirs(BASE_DIR, exist_ok=True)

DIMENSIONS = {
    "content": {"name": "内容", "max_score": 30, "sub": [
        {"name": "审题立意", "max": 10},
        {"name": "选材取材", "max": 10},
        {"name": "思想情感", "max": 10}
    ]},
    "language": {"name": "语言", "max_score": 30, "sub": [
        {"name": "表达准确", "max": 10},
        {"name": "表达生动", "max": 10},
        {"name": "表达个性", "max": 10}
    ]},
    "structure": {"name": "结构", "max_score": 20, "sub": [
        {"name": "整体布局", "max": 7},
        {"name": "逻辑推进", "max": 7},
        {"name": "文体规范", "max": 6}
    ]},
    "creativity": {"name": "创意", "max_score": 20, "sub": [
        {"name": "构思新颖", "max": 7},
        {"name": "想象丰富", "max": 7},
        {"name": "批判思维", "max": 6}
    ]}
}


def load_essays():
    essays = []
    path = os.path.join(BASE_DIR, "答案对照表.json")
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            for essay_id, info in data.items():
                essays.append({
                    "id": essay_id,
                    "prompt_id": info.get("prompt_id", ""),
                    "original_model": info.get("original_model", ""),
                    "machine_scores": info.get("machine_scores", {})
                })
    return essays


def load_ratings():
    path = os.path.join(BASE_DIR, "human_scores.json")
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_ratings(ratings):
    path = os.path.join(BASE_DIR, "human_scores.json")
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(ratings, f, ensure_ascii=False, indent=2)


def load_essay_content(essay_id):
    for model in ["deepseek", "kimi"]:
        path = f"results/{model}_results.jsonl"
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        data = json.loads(line)
                        if data.get("prompt_id") == essay_id.replace("ESSAY_", "CE-NA-GR-").replace("_", ""):
                            return data.get("essay", "")
    return ""


def calculate_agreement(human_scores, machine_scores):
    dimensions = ["content", "language", "structure", "creativity"]
    agreement = {}
    
    for dim in dimensions:
        h_scores = []
        m_scores = []
        for essay_id in human_scores:
            if essay_id in machine_scores:
                h_val = human_scores[essay_id].get(dim, 0)
                m_val = machine_scores[essay_id].get(dim, 0)
                if h_val > 0 and m_val > 0:
                    h_scores.append(h_val)
                    m_scores.append(m_val)
        
        if len(h_scores) >= 2:
            pearson_r, _ = stats.pearsonr(h_scores, m_scores)
            spearman_r, _ = stats.spearmanr(h_scores, m_scores)
            mae = np.mean([abs(h - m) for h, m in zip(h_scores, m_scores)])
            agreement[dim] = {
                "pearson_r": round(pearson_r, 3),
                "spearman_r": round(spearman_r, 3),
                "mae": round(mae, 3),
                "human_mean": round(np.mean(h_scores), 2),
                "machine_mean": round(np.mean(m_scores), 2)
            }
    
    return agreement


def main():
    st.set_page_config(page_title="ChineseEssay-Bench 人工评分系统", layout="wide")
    
    st.title("🎯 ChineseEssay-Bench 人工评分系统")
    st.markdown("---")
    
    tabs = st.tabs(["📝 评分", "📊 统计", "📋 设置"])
    
    with tabs[0]:
        essays = load_essays()
        ratings = load_ratings()
        
        if not essays:
            st.warning("未找到评分样本，请先运行 `prepare_human_evaluation_samples()` 生成样本")
            return
        
        selected_essay = st.selectbox(
            "选择作文",
            essays,
            format_func=lambda e: f"{e['id']} - {e['prompt_id']}",
            key="essay_select"
        )
        
        essay_content = load_essay_content(selected_essay["id"])
        
        st.subheader(f"作文 {selected_essay['id']}")
        st.markdown(f"**题目ID**: {selected_essay['prompt_id']}")
        st.markdown(f"**字数**: {len(essay_content)}")
        
        st.markdown("---")
        st.markdown("**正文内容**")
        st.markdown(essay_content.replace("\n", "\n\n"))
        st.markdown("---")
        
        st.subheader("评分")
        
        current_rating = ratings.get(selected_essay["id"], {})
        
        for dim_key, dim_info in DIMENSIONS.items():
            st.markdown(f"### {dim_info['name']} (满分 {dim_info['max_score']} 分)")
            
            total_score = 0
            col1, col2 = st.columns([1, 3])
            
            with col1:
                for sub in dim_info["sub"]:
                    key = f"{selected_essay['id']}_{dim_key}_{sub['name']}"
                    score = st.slider(
                        f"{sub['name']} (0-{sub['max']})",
                        min_value=0.0,
                        max_value=float(sub["max"]),
                        step=0.5,
                        value=float(current_rating.get(sub['name'], 0)),
                        key=key
                    )
                    total_score += score
            
            with col2:
                st.markdown(f"**{dim_info['name']}得分**: {total_score:.1f}/{dim_info['max_score']}")
                comment_key = f"{selected_essay['id']}_{dim_key}_comment"
                comment = st.text_input(
                    f"{dim_info['name']}评价",
                    value=current_rating.get(f"{dim_key}_comment", ""),
                    key=comment_key
                )
            
            current_rating[sub['name']] = total_score
            current_rating[f"{dim_key}_comment"] = comment
        
        total = sum(current_rating.get(dim, 0) for dim in ["content", "language", "structure", "creativity"])
        current_rating["total"] = round(total, 1)
        
        st.markdown("---")
        st.markdown(f"## 总分: **{current_rating['total']}/100**")
        
        if st.button("保存评分"):
            ratings[selected_essay["id"]] = current_rating
            save_ratings(ratings)
            st.success(f"已保存作文 {selected_essay['id']} 的评分！")
        
        progress = len(ratings) / len(essays) * 100
        st.progress(progress)
        st.markdown(f"进度: {len(ratings)}/{len(essays)} ({progress:.1f}%)")
    
    with tabs[1]:
        st.subheader("📊 评分统计")
        
        ratings = load_ratings()
        essays = load_essays()
        
        if not ratings:
            st.info("暂无评分数据，请先进行评分")
            return
        
        st.markdown(f"已评作文: {len(ratings)}/{len(essays)}")
        
        dim_means = {}
        for dim_key, dim_info in DIMENSIONS.items():
            scores = [r.get(dim_key, 0) for r in ratings.values()]
            dim_means[dim_key] = {
                "mean": round(np.mean(scores), 2),
                "min": round(min(scores), 2),
                "max": round(max(scores), 2),
                "std": round(np.std(scores), 2)
            }
        
        col1, col2 = st.columns(2)
        for i, (dim_key, dim_info) in enumerate(DIMENSIONS.items()):
            with col1 if i % 2 == 0 else col2:
                stats = dim_means[dim_key]
                st.markdown(f"### {dim_info['name']}")
                st.markdown(f"- 平均分: {stats['mean']}")
                st.markdown(f"- 最高分: {stats['max']}")
                st.markdown(f"- 最低分: {stats['min']}")
                st.markdown(f"- 标准差: {stats['std']}")
        
        machine_scores = {}
        for essay in essays:
            if essay["id"] in ratings:
                machine_scores[essay["id"]] = essay["machine_scores"]
        
        if machine_scores:
            st.markdown("---")
            st.subheader("人机一致性分析")
            
            agreement = calculate_agreement(ratings, machine_scores)
            
            st.markdown("| 维度 | 人工均分 | 机器均分 | Pearson r | Spearman r | MAE |")
            st.markdown("|:---|:---|:---|:---|:---|:---|")
            for dim_key, dim_info in DIMENSIONS.items():
                if dim_key in agreement:
                    data = agreement[dim_key]
                    st.markdown(f"| {dim_info['name']} | {data['human_mean']} | {data['machine_mean']} | {data['pearson_r']} | {data['spearman_r']} | {data['mae']} |")
        
        st.markdown("---")
        st.subheader("评分详情")
        st.dataframe({
            "作文ID": list(ratings.keys()),
            "内容": [r.get("content", 0) for r in ratings.values()],
            "语言": [r.get("language", 0) for r in ratings.values()],
            "结构": [r.get("structure", 0) for r in ratings.values()],
            "创意": [r.get("creativity", 0) for r in ratings.values()],
            "总分": [r.get("total", 0) for r in ratings.values()]
        })
    
    with tabs[2]:
        st.subheader("📋 设置")
        
        st.markdown("### 评分说明")
        st.markdown("""
        **评分维度及标准**：
        
        **内容 (30分)**
        - 审题立意 (10分)：是否准确理解题意，立意是否深刻
        - 选材取材 (10分)：素材是否恰当、新颖、丰富
        - 思想情感 (10分)：思想是否健康，情感是否真挚
        
        **语言 (30分)**
        - 表达准确 (10分)：语言规范，用词准确
        - 表达生动 (10分)：描写具体，修辞恰当
        - 表达个性 (10分)：语言风格独特，有感染力
        
        **结构 (20分)**
        - 整体布局 (7分)：结构完整，层次清晰
        - 逻辑推进 (7分)：过渡自然，论证有力
        - 文体规范 (6分)：符合文体要求，格式正确
        
        **创意 (20分)**
        - 构思新颖 (7分)：视角独特，构思巧妙
        - 想象丰富 (7分)：联想合理，想象丰富
        - 批判思维 (6分)：见解独到，批判性思考
        """)
        
        if st.button("生成一致性报告"):
            ratings = load_ratings()
            essays = load_essays()
            machine_scores = {}
            
            for essay in essays:
                if essay["id"] in ratings:
                    machine_scores[essay["id"]] = essay["machine_scores"]
            
            if machine_scores:
                agreement = calculate_agreement(ratings, machine_scores)
                
                report = f"""# ChineseEssay-Bench 人机评分一致性验证报告

## 一、验证概况
- 人工评分作文数: {len(ratings)}
- 验证维度: 内容、语言、结构、创意

## 二、一致性分析结果

| 维度 | 人工均分 | 机器均分 | Pearson r | Spearman r | MAE |
|:---|:---|:---|:---|:---|:---|
"""
                for dim_key, dim_info in DIMENSIONS.items():
                    if dim_key in agreement:
                        data = agreement[dim_key]
                        report += f"| {dim_info['name']} | {data['human_mean']} | {data['machine_mean']} | {data['pearson_r']} | {data['spearman_r']} | {data['mae']} |\n"
                
                report += """
## 三、结论

1. **总体一致性**: 根据Pearson相关系数判断人机评分一致性等级
2. **维度差异**: 分析各维度的一致性差异
3. **应用价值**: 机器评测可作为人工评测的有效补充

## 四、局限性与改进方向

1. 样本量有限，需扩大验证规模
2. 创意等主观维度的人机差异较大，需优化评测Prompt
"""
                
                report_path = os.path.join(BASE_DIR, "人机一致性验证报告.md")
                with open(report_path, 'w', encoding='utf-8') as f:
                    f.write(report)
                
                st.success(f"报告已生成: {report_path}")
            else:
                st.warning("暂无足够数据生成报告")


if __name__ == "__main__":
    main()