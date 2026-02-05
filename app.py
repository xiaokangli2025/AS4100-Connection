import streamlit as st
import matplotlib.pyplot as plt
import math
from AS4100Bolt import AS4100Bolt, AS4100BoltGroup, AS4100Fillet, AS4100FilletGroup

st.set_page_config(page_title="AS4100 连接设计助手", layout="wide")

st.title("🏗️ AS 4100:2020 连接设计可视化平台")
st.markdown("---")

# 选择计算模式
mode = st.sidebar.radio("选择连接类型", ["螺栓群 (Bolt Group)", "焊缝群 (Weld Group)"])

if mode == "螺栓群 (Bolt Group)":
    # --- 螺栓群侧边栏输入 ---
    st.sidebar.header("1. 螺栓配置")
    size = st.sidebar.selectbox("直径 (mm)", [16, 20, 24, 30, 36], index=2)
    grade = st.sidebar.selectbox("等级", ["8.8", "10.9"])
    hole = st.sidebar.selectbox("孔型", ["Standard", "Short_slotted", "Oversized", "Long_slotted"])
    
    st.sidebar.header("2. 板件与布置")
    t_p = st.sidebar.number_input("板厚 t_p (mm)", value=12)
    f_up = st.sidebar.number_input("板强度 f_up (MPa)", value=410)
    n_total = st.sidebar.slider("螺栓总数", 2, 20, 6)
    p_factor = st.sidebar.slider("间距系数 (x d)", 2.5, 5.0, 3.0)
    
    st.sidebar.header("3. 荷载输入 (ULS)")
    vx_u = st.sidebar.number_input("Vx (kN)", value=0.0)
    vy_u = st.sidebar.number_input("Vy (kN)", value=50.0)
    mz_u = st.sidebar.number_input("Mz (kNm)", value=5.0)
    nt_u = st.sidebar.number_input("Nt (总拉力 kN)", value=0.0)

    # --- 后端计算 ---
    # 使用静态方法生成排布
    coords = AS4100BoltGroup.generate_matrix_layout(n_total, size, pitch_x=size*p_factor, pitch_y=size*p_factor)
    bolt_temp = AS4100Bolt(size, grade, hole_type=hole)
    
    # --- 在侧边栏显示 Ac 确认 ---
    st.sidebar.info(f"后台读取 Ac: {bolt_temp.Ac} mm²")
    
    group = AS4100BoltGroup(bolt_temp, coords, t_p, f_up)
    
    # 分配荷载 (假设 SLS = ULS/1.5)
    max_v, ind_nt, _, _ = group.set_loads(vx_u/1.5, vy_u/1.5, mz_u/1.5, nt_u/1.5, vx_u, vy_u, mz_u, nt_u)
    
    # 报告生成
    safe_force = group.check_and_report("bolt_group_res.txt")
    safe_geo = group.check_geometry()

    # --- 可视化 ---
    col1, col2 = st.columns([2, 1])
    with col1:
        st.subheader("螺栓群布置预览")
        fig, ax = plt.subplots(figsize=(8, 6))
        xs, ys = zip(*coords)
        ax.scatter(xs, ys, s=size*15, color='#4A90E2', edgecolors='black', label='Bolts')
        ax.plot(group.cx, group.cy, 'rx', markersize=10, label='Centroid')
        
        # 绘制简单的力矢量示意 (最大力点)
        ax.quiver(group.cx, group.cy, vx_u, vy_u, color='r', scale=100, label='Resultant V')
        
        ax.set_aspect('equal')
        ax.grid(True, linestyle=':', alpha=0.6)
        ax.legend()
        st.pyplot(fig)

    with col2:
        st.subheader("验算概览")
        if safe_force and safe_geo:
            st.success("✅ 整体通过 (PASS)")
        else:
            st.error("❌ 验算未通过 (FAIL)")
        
        st.write(f"**最大单栓剪力:** {max_v:.2f} kN")
        st.write(f"**间距校验:** {'通过' if safe_geo else '不符合规范'}")
        
        with open("bolt_group_res.txt", "r", encoding="utf-8") as f:
            st.text_area("详细计算书", f.read(), height=400)

else:
    # --- 焊缝群模式 ---
    st.sidebar.header("1. 焊缝参数")
    leg = st.sidebar.slider("焊脚尺寸 (mm)", 3, 20, 6)
    electrode = st.sidebar.selectbox("电极强度", ["A E50/W55x", "A E42/W50x", "A E35/W40x"])
    category = st.sidebar.selectbox("焊缝类别", ["SP (车间)", "GP (现场)"])
    
    st.sidebar.header("2. 荷载输入")
    vx_w = st.sidebar.number_input("Vx (kN)", value=10.0)
    vy_w = st.sidebar.number_input("Vy (kN)", value=30.0)
    mz_w = st.sidebar.number_input("Mz (kNm)", value=2.0)

    # 预定义几种典型的焊缝形状
    shape = st.selectbox("焊缝形状预设", ["C型 (开口)", "回型 (闭合)", "L型"])
    if shape == "C型 (开口)":
        segs = [(0,0,0,200), (0,200,100,200), (0,0,100,0)]
    elif shape == "回型 (闭合)":
        segs = [(0,0,0,200), (0,200,100,200), (100,200,100,0), (100,0,0,0)]
    else:
        segs = [(0,0,0,200), (0,200,100,200)]

    # --- 后端计算 ---
    weld_temp = AS4100Fillet(leg_size=leg, electrode=electrode, category=category[:2])
    w_group = AS4100FilletGroup(weld_temp, segs)
    max_stress = w_group.set_loads(vx_w, vy_w, mz_w)
    is_safe_w = w_group.check_and_report("weld_res.txt")

    # --- 可视化 ---
    col1, col2 = st.columns([2, 1])
    with col1:
        st.subheader("焊缝几何形状")
        fig, ax = plt.subplots(figsize=(8, 6))
        for x1, y1, x2, y2 in segs:
            ax.plot([x1, x2], [y1, y2], color='blue', linewidth=leg, solid_capstyle='round')
        
        ax.plot(w_group.cx, w_group.cy, 'rx', label='Centroid')
        ax.set_aspect('equal')
        ax.grid(True)
        st.pyplot(fig)

    with col2:
        st.subheader("焊缝计算结果")
        st.metric("最大单位受力", f"{max_stress:.3f} kN/mm")
        if is_safe_w:
            st.success("✅ 焊缝强度通过")
        else:
            st.error("❌ 焊缝强度不足")
            
        with open("weld_res.txt", "r", encoding="utf-8") as f:
            st.text_area("计算书", f.read(), height=300)