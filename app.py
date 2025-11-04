import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd
import io
from typing import List, Dict

# 设置页面
st.set_page_config(
    page_title="板材排样优化系统",
    page_icon="📐",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans', 'Arial']
plt.rcParams['axes.unicode_minus'] = False


class CuttingOptimizer:
    def __init__(self):
        self.plate_width = 1500
        self.plate_height = 3000

    def optimize_cutting(self, parts_list: List[Dict]):
        """优化排样算法"""
        if not parts_list:
            return []

        # 合并相同零件
        merged_parts = {}
        for part in parts_list:
            key = (part['width'], part['height'])
            merged_parts[key] = merged_parts.get(key, 0) + part['quantity']

        # 按面积排序
        sorted_parts = sorted(merged_parts.items(),
                              key=lambda x: x[0][0] * x[0][1],
                              reverse=True)

        # 执行排样
        plates = []
        for (width, height), quantity in sorted_parts:
            remaining = quantity

            while remaining > 0:
                placed = False

                # 尝试放在现有板材
                for plate in plates:
                    if plate['remaining_height'] >= height:
                        max_fit = min(remaining, self.plate_width // width)
                        if max_fit > 0:
                            for j in range(max_fit):
                                plate['parts'].append({
                                    'width': width,
                                    'height': height,
                                    'x': j * width,
                                    'y': plate['current_y']
                                })
                            plate['current_y'] += height
                            plate['remaining_height'] -= height
                            remaining -= max_fit
                            placed = True
                            if remaining == 0:
                                break

                # 开新板材
                if not placed and remaining > 0:
                    new_plate = {
                        'parts': [],
                        'current_y': 0,
                        'remaining_height': self.plate_height
                    }
                    max_fit = min(remaining, self.plate_width // width)

                    for j in range(max_fit):
                        new_plate['parts'].append({
                            'width': width,
                            'height': height,
                            'x': j * width,
                            'y': new_plate['current_y']
                        })

                    new_plate['current_y'] += height
                    new_plate['remaining_height'] -= height
                    remaining -= max_fit
                    plates.append(new_plate)

        return plates

    def visualize_results(self, plates):
        """可视化排样结果"""
        if not plates:
            return None

        n_plates = len(plates)
        fig, axes = plt.subplots(1, n_plates, figsize=(5 * n_plates, 6))

        if n_plates == 1:
            axes = [axes]

        colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7', '#DDA0DD']

        for i, (plate, ax) in enumerate(zip(plates, axes)):
            # 绘制板材
            plate_rect = patches.Rectangle(
                (0, 0), self.plate_width, self.plate_height,
                linewidth=2, edgecolor='navy', facecolor='lightgray', alpha=0.5
            )
            ax.add_patch(plate_rect)

            # 绘制零件
            for j, part in enumerate(plate['parts']):
                color = colors[j % len(colors)]
                part_rect = patches.Rectangle(
                    (part['x'], part['y']), part['width'], part['height'],
                    linewidth=1, edgecolor='black', facecolor=color, alpha=0.8
                )
                ax.add_patch(part_rect)

                # 标注尺寸
                ax.text(
                    part['x'] + part['width'] / 2,
                    part['y'] + part['height'] / 2,
                    f"{part['width']}x{part['height']}",
                    ha='center', va='center', fontsize=8, weight='bold',
                    bbox=dict(boxstyle="round,pad=0.2", facecolor='white', alpha=0.8)
                )

            ax.set_xlim(0, self.plate_width)
            ax.set_ylim(0, self.plate_height)
            ax.set_aspect('equal')
            ax.grid(True, alpha=0.3)

            # 计算利用率
            used_area = sum(p["width"] * p["height"] for p in plate["parts"])
            total_area = self.plate_width * self.plate_height
            utilization = (used_area / total_area) * 100

            ax.set_title(f'第 {i + 1} 块板材\n利用率: {utilization:.1f}%')

        plt.tight_layout()
        return fig


# 初始化优化器
optimizer = CuttingOptimizer()

# 应用标题
st.title("📐 板材排样优化系统")
st.markdown("智能优化零件在板材上的排列，最大化材料利用率")

# 侧边栏 - 输入参数
st.sidebar.header("配置参数")

# 板材尺寸设置
st.sidebar.subheader("板材尺寸")
plate_width = st.sidebar.number_input("宽度 (mm)", min_value=100, max_value=5000, value=1500, step=100)
plate_height = st.sidebar.number_input("高度 (mm)", min_value=100, max_value=5000, value=3000, step=100)

# 更新优化器尺寸
optimizer.plate_width = plate_width
optimizer.plate_height = plate_height

# 零件输入方式选择
input_method = st.sidebar.radio("输入方式", ["手动输入", "文件上传"])

# 使用 session state 存储零件列表
if 'parts_list' not in st.session_state:
    st.session_state.parts_list = []

parts_list = st.session_state.parts_list

if input_method == "手动输入":
    st.sidebar.subheader("手动输入零件")

    # 单零件输入
    col1, col2, col3 = st.sidebar.columns(3)
    with col1:
        width = st.number_input("宽度", min_value=10, max_value=plate_width, value=500, key="width")
    with col2:
        height = st.number_input("高度", min_value=10, max_value=plate_height, value=600, key="height")
    with col3:
        quantity = st.number_input("数量", min_value=1, value=2, key="quantity")

    if st.sidebar.button("添加零件"):
        parts_list.append({
            'width': width,
            'height': height,
            'quantity': quantity
        })
        st.session_state.parts_list = parts_list
        st.sidebar.success(f"已添加: {width}x{height} x {quantity}")

    # 显示已添加的零件
    if parts_list:
        st.sidebar.subheader("已添加的零件")
        for i, part in enumerate(parts_list):
            st.sidebar.text(f"{i + 1}. {part['width']}x{part['height']} x {part['quantity']}")

        if st.sidebar.button("清空所有零件"):
            st.session_state.parts_list = []
            st.sidebar.success("已清空所有零件")

else:  # 文件上传
    st.sidebar.subheader("文件上传")
    uploaded_file = st.sidebar.file_uploader("选择文件", type=['csv', 'xlsx', 'json'])

    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            elif uploaded_file.name.endswith('.xlsx'):
                df = pd.read_excel(uploaded_file)
            elif uploaded_file.name.endswith('.json'):
                data = pd.read_json(uploaded_file)
                df = pd.DataFrame(data)

            new_parts = []
            # 检查列名
            if all(col in df.columns for col in ['宽度', '高度', '数量']):
                for _, row in df.iterrows():
                    new_parts.append({
                        'width': int(row['宽度']),
                        'height': int(row['高度']),
                        'quantity': int(row['数量'])
                    })
            elif all(col in df.columns for col in ['width', 'height', 'quantity']):
                for _, row in df.iterrows():
                    new_parts.append({
                        'width': int(row['width']),
                        'height': int(row['height']),
                        'quantity': int(row['quantity'])
                    })
            else:
                st.sidebar.error("文件必须包含'宽度','高度','数量'列")

            if new_parts:
                st.session_state.parts_list = new_parts
                st.sidebar.success(f"从文件导入 {len(new_parts)} 个零件类型")

        except Exception as e:
            st.sidebar.error(f"读取文件失败: {e}")

# 主内容区域
if parts_list:
    # 显示零件摘要
    st.subheader("零件摘要")
    total_parts = sum(part['quantity'] for part in parts_list)
    st.write(f"总零件数: {total_parts}")

    # 显示零件列表
    parts_df = pd.DataFrame(parts_list)
    st.dataframe(parts_df, use_container_width=True)

    # 执行优化
    if st.button("执行优化排样", type="primary"):
        with st.spinner("正在优化排样布局..."):
            results = optimizer.optimize_cutting(parts_list)

            if results:
                # 显示结果统计
                st.subheader("优化结果")

                total_plates = len(results)
                total_cut_parts = sum(len(plate['parts']) for plate in results)
                total_area = plate_width * plate_height

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("使用板材数", total_plates)
                with col2:
                    st.metric("切割零件数", total_cut_parts)
                with col3:
                    total_used_area = sum(
                        sum(p["width"] * p["height"] for p in plate["parts"])
                        for plate in results
                    )
                    overall_utilization = (total_used_area / (total_area * total_plates)) * 100
                    st.metric("总体利用率", f"{overall_utilization:.1f}%")

                # 显示每块板材的详细信息
                for i, plate in enumerate(results, 1):
                    with st.expander(f"第 {i} 块板材详情"):
                        used_area = sum(p["width"] * p["height"] for p in plate["parts"])
                        utilization = (used_area / total_area) * 100

                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**利用率:** {utilization:.1f}%")
                            st.write(f"**零件数:** {len(plate['parts'])}")

                        with col2:
                            # 零件统计
                            part_count = {}
                            for part in plate['parts']:
                                key = f"{part['width']}x{part['height']}"
                                part_count[key] = part_count.get(key, 0) + 1

                            for part_type, count in part_count.items():
                                st.write(f"{part_type} x {count}")

                # 显示可视化结果
                st.subheader("可视化结果")
                fig = optimizer.visualize_results(results)
                st.pyplot(fig)

                # 提供下载功能
                st.subheader("导出结果")

                # 下载图片
                buf = io.BytesIO()
                fig.savefig(buf, format="png", dpi=300, bbox_inches='tight')
                buf.seek(0)

                col1, col2 = st.columns(2)
                with col1:
                    st.download_button(
                        label="下载可视化图片",
                        data=buf,
                        file_name="cutting_layout.png",
                        mime="image/png"
                    )

                # 下载报告
                report_text = f"板材排样优化报告\n"
                report_text += f"板材尺寸: {plate_width}x{plate_height} mm\n"
                report_text += f"使用板材: {total_plates} 块\n"
                report_text += f"切割零件: {total_cut_parts} 个\n"
                report_text += f"总体利用率: {overall_utilization:.1f}%\n\n"

                for i, plate in enumerate(results, 1):
                    report_text += f"第 {i} 块板材:\n"
                    used_area = sum(p["width"] * p["height"] for p in plate["parts"])
                    utilization = (used_area / total_area) * 100
                    report_text += f"  利用率: {utilization:.1f}%\n"
                    report_text += f"  零件数: {len(plate['parts'])}\n"

                    part_count = {}
                    for part in plate['parts']:
                        key = f"{part['width']}x{part['height']}"
                        part_count[key] = part_count.get(key, 0) + 1

                    for part_type, count in part_count.items():
                        report_text += f"    {part_type} x {count}\n"
                    report_text += "\n"

                with col2:
                    st.download_button(
                        label="下载详细报告",
                        data=report_text,
                        file_name="cutting_report.txt",
                        mime="text/plain"
                    )
            else:
                st.error("优化失败，请检查输入参数。")
else:
    # 欢迎界面
    st.subheader("欢迎使用板材排样优化系统")
    st.info("请在侧边栏配置板材尺寸并添加零件以开始使用。")

    # 显示示例
    st.subheader("使用示例")
    example_parts = [
        {"width": 500, "height": 600, "quantity": 2},
        {"width": 300, "height": 400, "quantity": 4},
        {"width": 200, "height": 300, "quantity": 6}
    ]

    st.write("示例零件数据:")
    st.dataframe(pd.DataFrame(example_parts))

    st.write("系统将优化这些零件在板材上的排列，以最小化材料浪费。")