# -*- coding: utf-8 -*-
"""
Created on Tue Jan 27 17:14:13 2026

@author: xiaokangli
"""

import streamlit as st
import pandas as pd
from AS4100_Bolt import AS4100Bolt, AS4100BoltGroup

# 页面配置
st.set_page_config(page_title="AS 4100 螺栓校核工具", layout="wide")

st.title("🏗️ AS 4100:2020 螺栓连接校核系统")
st.markdown("---")

# 侧边栏：基础参数设置
st.sidebar.header("🔧 螺栓基本规格")
bolt_size = st.sidebar.selectbox("螺栓直径 (mm)", [16, 20, 24, 30, 36], index=2)
bolt_grade = st.sidebar.selectbox("螺栓等级", ["8.8", "10.9"])
hole_type = st.sidebar.selectbox("孔型 (Clause 14.3.5.2)", ["Standard", "Short_slotted", "Oversized", "Long_slotted"])
mu = st.sidebar.slider("滑移系数 (μ)", 0.1, 0.6, 0.35, 0.05)
n_ei = st.sidebar.number_input("摩擦面数量 (n_ei)", min_value=1, value=1)

# 主界面：分为两栏
col1, col2 = st.columns(2)

with col1:
    st.header("📈 荷载输入")
    st.subheader("正常使用极限状态 (SLS)")
    v_sls = st.number_input("SLS 剪力 (kN)", value=20.0)
    nt_sls = st.number_input("SLS 拉力 (kN)", value=5.0)
    
    st.subheader("强度极限状态 (ULS)")
    v_uls = st.number_input("ULS 剪力 (kN)", value=35.0)
    nt_uls = st.number_input("ULS 拉力 (kN)", value=10.0)

with col2:
    st.header("🧱 板件与构造")
    t_p = st.number_input("连接板厚度 t_p (mm)", value=12.0)
    f_up = st.number_input("板材抗拉强度 f_up (MPa)", value=410.0)
    e_f = st.number_input("沿受力方向端距 e_f (mm)", value=50.0)
    threads_in = st.checkbox("螺纹在剪切面内 (Threads in plane)", value=True)

# 核心计算触发
if st.button("🚀 开始校核", use_container_width=True):
    # 实例化类
    bolt = AS4100Bolt(size=bolt_size, grade=bolt_grade, mu=mu, n_ei=n_ei, hole_type=hole_type)
    bolt.set_loads(v_sls, nt_sls, v_uls, nt_uls)
    bolt.set_plate_properties(t_p, f_up, e_f, threads_in_plane=threads_in)
    
    # 获取结果
    u_slip, p_vsf = bolt.slip_check()
    u_bolt, p_vf, p_ntf = bolt.strength_check()
    u_bear, p_vp = bolt.bearing_check()
    
    # 展示结果卡片
    st.markdown("---")
    st.header("📝 校核结果")
    
    res1, res2, res3 = st.columns(3)
    
    with res1:
        st.metric("抗滑移利用率 (SLS)", f"{u_slip:.2%}", delta="OK" if u_slip<=1 else "FAIL", delta_color="normal" if u_slip<=1 else "inverse")
        st.caption(f"φVsf = {p_vsf:.2f} kN")
        
    with res2:
        st.metric("螺栓强度利用率 (ULS)", f"{u_bolt:.2%}", delta="OK" if u_bolt<=1 else "FAIL", delta_color="normal" if u_bolt<=1 else "inverse")
        st.caption(f"φVf = {p_vf:.2f} kN / φNtf = {p_ntf:.2f} kN")
        
    with res3:
        st.metric("板件承压利用率 (ULS)", f"{u_bear:.2%}", delta="OK" if u_bear<=1 else "FAIL", delta_color="normal" if u_bear<=1 else "inverse")
        st.caption(f"φVp = {p_vp:.2f} kN")

    # 生成报告并提供下载
    report_name = f"Report_M{bolt_size}.txt"
    bolt.save_report(report_name)
    
    with open(report_name, "rb") as file:
        st.download_button(
            label="📥 下载完整计算书 (.txt)",
            data=file,
            file_name=report_name,
            mime="text/plain"
        )