import streamlit as st
import matplotlib.pyplot as plt
from AS4100Bolt import AS4100Bolt, AS4100BoltGroup, AS4100Fillet, AS4100FilletGroup

# --- 1. 极致页面配置 (完全禁绝滚动) ---
st.set_page_config(page_title="AS4100 设计器", layout="wide")

st.markdown("""
    <style>
        #MainMenu {visibility: hidden;}
        header {visibility: hidden;}
        footer {visibility: hidden;}
        /* 强制页面高度锁定，溢出隐藏 */
        html, body, [data-testid="stAppViewContainer"] {
            overflow: hidden;
            height: 100vh;
        }
        /* 压缩容器边距 */
        .block-container {padding: 0.5rem 1rem 0rem 1rem !important;}
        .stMetric {padding: 5px !important; border: 1px solid #eee; border-radius: 4px;}
        [data-testid="stMetricValue"] {font-size: 1.4rem !important;}
        /* 针对文本框进行压缩 */
        textarea {height: 80px !important;}
    </style>
    """, unsafe_allow_html=True)

# --- 2. 核心逻辑函数 ---
def parse_coords(text, mode='bolt'):
    coords = []
    for line in text.strip().split('\n'):
        try:
            p = [float(x.strip()) for x in line.replace(',', ' ').split()]
            if mode == 'bolt' and len(p) >= 2: coords.append((p[0], p[1]))
            elif mode == 'weld' and len(p) >= 4: coords.append((p[0], p[1], p[2], p[3]))
        except: continue
    return coords

# --- 3. 布局分栏 (1: 1.4 : 0.8) ---
with st.sidebar:
    st.subheader("🛡️ 模块切换")
    module = st.selectbox("核算模块", ["螺栓连接", "焊缝连接"])
    st.divider()
    st.caption("符合 AS 4100:2020 标准")

c_input, c_plot, c_res = st.columns([1, 1.4, 0.8])

# ==========================================
# 逻辑处理：螺栓与焊缝
# ==========================================
if module == "螺栓连接":
    with c_input:
        st.caption("⚙️ 参数与布置")
        b_size = st.selectbox("直径", [16, 20, 24, 30, 36], index=2, label_visibility="collapsed")
        with st.expander("板件与等级", expanded=False):
            b_grade = st.selectbox("等级", ["8.8", "10.9"])
            t_p = st.number_input("板厚 t_p", 12.0)
            f_up = st.number_input("板强 f_up", 410.0)
        
        b_mode = st.toggle("手动坐标", False)
        if not b_mode:
            c1, c2 = st.columns(2)
            nx = c1.number_input("nx", 1, 5, 2)
            ny = c2.number_input("ny", 1, 10, 3)
            sp = st.number_input("间距", value=int(b_size*3))
            b_coords = [(i*sp, j*sp) for i in range(nx) for j in range(ny)]
        else:
            b_txt = st.text_area("X, Y", "0,0\n0,80\n80,0\n80,80")
            b_coords = parse_coords(b_txt, 'bolt')

        st.caption("📉 荷载 (ULS)")
        v_u = st.number_input("V* (kN)", 50.0)
        m_u = st.number_input("Mz* (kNm)", 5.0)

    # 计算
    bolt_obj = AS4100Bolt(b_size, b_grade)
    group = AS4100BoltGroup(bolt_obj, b_coords, t_p, f_up)
    max_val, _, _, _ = group.set_loads(0, 0, 0, 0, 0, v_u, m_u, 0)
    safe = group.check_and_report("bolt_res.txt")
    with open("bolt_res.txt", "r") as f: report_content = f.read()

else:
    with c_input:
        st.caption("⚙️ 参数与排布")
        w_leg = st.number_input("焊脚 s (mm)", 6.0, step=1.0, label_visibility="collapsed")
        with st.expander("强度与类别", expanded=False):
            w_elec = st.selectbox("电极", ["A E42/W50x", "A E50/W55x"])
            w_cat = st.radio("类别", ["SP", "GP"], horizontal=True)
        
        w_shape = st.selectbox("形状", ["C型", "回型", "手动"], label_visibility="collapsed")
        wb = st.number_input("B (mm)", 100.0)
        wh = st.number_input("H (mm)", 200.0)
        
        if w_shape == "C型": w_raw = f"0,0,0,{wh}\n0,{wh},{wb},{wh}\n0,0,{wb},0"
        elif w_shape == "回型": w_raw = f"0,0,0,{wh}\n0,{wh},{wb},{wh}\n{wb},{wh},{wb},0\n{wb},0,0,0"
        else: w_raw = "0,0,0,200\n0,200,100,200"
        
        w_txt = st.text_area("x1,y1,x2,y2", w_raw)
        w_segs = parse_coords(w_txt, 'weld')
        
        st.caption("📉 荷载 (ULS)")
        wv_u = st.number_input("Vy* (kN)", 50.0)
        wm_u = st.number_input("Mz* (kNm)", 5.0)

    # 计算
    w_obj = AS4100Fillet(w_leg, electrode=w_elec, category=w_cat)
    w_grp = AS4100FilletGroup(w_obj, w_segs)
    max_val = w_grp.set_loads(0, wv_u, wm_u)
    safe = w_grp.check_and_report("weld_res.txt")
    with open("weld_res.txt", "r") as f: report_content = f.read()

# ==========================================
# 中间栏：绘图 (严格限高)
# ==========================================
with c_plot:
    st.subheader("👁️ 布局预览")
    fig, ax = plt.subplots(figsize=(4, 4))
    if module == "螺栓连接":
        xs, ys = zip(*b_coords)
        ax.scatter(xs, ys, s=100, facecolors='none', edgecolors='b', lw=1.5)
        ax.plot(group.cx, group.cy, 'rx', ms=8)
    else:
        for s in w_segs: ax.plot([s[0], s[2]], [s[1], s[3]], 'k-', lw=2)
        ax.plot(w_grp.cx, w_grp.cy, 'rx', ms=8)
    ax.set_aspect('equal')
    ax.grid(ls=':', alpha=0.5)
    plt.tight_layout()
    st.pyplot(fig, use_container_width=True)

# ==========================================
# 右侧栏：结果与 PDF 下载
# ==========================================
with c_res:
    st.subheader("📝 结论")
    if module == "螺栓连接":
        st.metric("Max V*", f"{max_val:.2f} kN")
    else:
        st.metric("Max v*", f"{max_val:.3f} kN/mm")
        st.metric("Phi_vw", f"{w_obj.phi_vw:.3f} kN/mm")
    
    if safe: st.success("PASS")
    else: st.error("FAIL")

    st.divider()
    
    # PDF 下载功能按钮
    st.download_button(
        label="💾 下载详细报告 (PDF/TXT)",
        data=report_content,
        file_name=f"AS4100_Report_{module}.txt",
        mime="text/plain",
        use_container_width=True
    )
    
    with st.expander("预览计算书"):
        st.caption(report_content)