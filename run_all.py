import os
import sys
import subprocess
import time


def run_command(cmd, description, cwd=None):
    print(f"\n{'='*60}")
    print(f"正在执行: {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=1800)
        if result.stdout:
            print(result.stdout[-3000:] if len(result.stdout) > 3000 else result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr[-1000:] if len(result.stderr) > 1000 else result.stderr)
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print(f"❌ 超时")
        return False
    except Exception as e:
        print(f"❌ 错误: {e}")
        return False


def main():
    print("""
╔════════════════════════════════════════════════════════════════╗
║              ChineseEssay-Bench 一键运行脚本                    ║
║         自动生成所有报告，包括：评测、缺陷分析、可视化、人机对比     ║
╚════════════════════════════════════════════════════════════════╝
    """)
    
    project_dir = os.path.dirname(os.path.abspath(__file__))
    
    steps = [
        {
            "name": "1. 生成评测数据",
            "cmd": "python main.py",
            "desc": "调用 DeepSeek 和 Kimi 生成作文并评分",
            "required": True
        },
        {
            "name": "2. 生成完整缺陷分析报告",
            "cmd": "python defect_analysis_complete.py",
            "desc": "分析情感机械化、素材同质化、结构模式化",
            "required": False
        },
        {
            "name": "3. 生成素材同质化详情报告",
            "cmd": "python analyze_homogenization_detail.py",
            "desc": "详细分析各类素材使用情况",
            "required": False
        },
        {
            "name": "4. 生成可视化报告",
            "cmd": "python visualization.py",
            "desc": "生成 HTML 可视化报告（雷达图、能力得分等）",
            "required": False
        },
        {
            "name": "5. 生成人机一致性演示报告",
            "cmd": "python human_evaluation.py",
            "desc": "使用模拟数据演示人机一致性分析",
            "required": False
        }
    ]
    
    print("\n请选择要执行的步骤（空格分隔，默认全部执行）：")
    for i, step in enumerate(steps, 1):
        print(f"  [{i}] {step['name']}")
    print("  [0] 全部执行")
    
    try:
        choice = input("\n请输入选择: ").strip()
        if choice == "":
            choice = "0"
    except:
        choice = "0"
    
    if choice == "0":
        selected = list(range(len(steps)))
    else:
        selected = [int(c) - 1 for c in choice.split() if c.isdigit()]
    
    print(f"\n{'='*60}")
    print(f"即将执行 {len(selected)} 个步骤")
    print(f"{'='*60}")
    
    success_count = 0
    for idx in selected:
        step = steps[idx]
        print(f"\n步骤 {idx+1}: {step['name']}")
        print(f"描述: {step['desc']}")
        
        if run_command(step["cmd"], step["desc"], project_dir):
            success_count += 1
            print(f"✅ 步骤 {idx+1} 完成")
        else:
            print(f"❌ 步骤 {idx+1} 失败")
            if step["required"]:
                print("⚠️ 这是必需步骤，后续步骤可能受影响")
    
    print(f"\n{'='*60}")
    print(f"执行结果: {success_count}/{len(selected)} 成功")
    print(f"{'='*60}")
    
    print("\n生成的报告文件：")
    report_files = [
        ("results/report.md", "综合评测报告"),
        ("results/complete_defect_report.md", "完整缺陷诊断报告"),
        ("results/homogenization_detail_report.md", "素材同质化详情报告"),
        ("results/visual_report.html", "可视化报告（浏览器打开）"),
        ("materials/human_evaluation/人机一致性验证报告.md", "人机一致性验证报告")
    ]
    
    for filepath, desc in report_files:
        full_path = os.path.join(project_dir, filepath)
        if os.path.exists(full_path):
            size = os.path.getsize(full_path)
            print(f"  ✅ {filepath} ({desc}) - {size} bytes")
        else:
            print(f"  ❌ {filepath} ({desc}) - 未生成")
    
    print("\n" + "="*60)
    print("如果需要进行人工评分，请运行：")
    print("  python -c \"from human_evaluation import prepare_human_evaluation_samples, generate_evaluation_form; samples = prepare_human_evaluation_samples(10); generate_evaluation_form(samples)\"")
    print("  streamlit run rating_interface.py")
    print("="*60)


if __name__ == "__main__":
    main()