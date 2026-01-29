# -*- coding: utf-8 -*-
"""
Created on Tue Jan 27 17:06:31 2026

@author: xiaokangli
"""
import math
from AS4100_Data import BOLT_GEOMETRY, PRE_TENSION, TENSILE_STRENGTH, HOLE_FACTORS, K_RD_TABLE, PHI_BOLT, PHI_PLY
from AS4100_Data import WELD_STRENGTH, PHI_WELD

class AS4100Bolt:
    """单颗螺栓校核类"""
    def __init__(self, size, grade, mu=0.35, n_ei=1, hole_type='Standard'):
        """
        初始化AS4100摩擦型高强螺栓

        Parameters
        ----------
        size : 螺栓直径(mm)。可选填[16,20,24,30,36]
        grade : 级别，可选填['8.8','10.9']
        mu : 摩擦系数，可选填。默认为0.35
        n_ei : 剪切面数量，可选填。默认为 1
        hole_type : 孔型，可选填['Standard','Short_slotted','Oversized','Long_slotted']。默认为'Standard'
        """
        self.size = size
        self.grade = grade
        self.mu = mu
        self.n_ei = n_ei
        self.hole_type = hole_type
        self.kh = HOLE_FACTORS.get(hole_type, 1.0)
        self.Ac = BOLT_GEOMETRY[size]['Ac']
        self.Ao = BOLT_GEOMETRY[size]['Ao']
        self.f_uf = TENSILE_STRENGTH[grade]
        self.P_ti = PRE_TENSION[grade][size]
        self.phi_bolt = PHI_BOLT
        self.phi_ply = PHI_PLY
        
        # 荷载与板件初始化
        self.v_sls = self.nt_sls = 0.0
        self.v_uls = self.nt_uls = 0.0
        self.t_p = self.f_up = 0.0
        self.a_e = None
        self.threads_in_plane = True

    def set_loads(self,  v_sls, nt_sls, v_uls, nt_uls):
        """设置 SLS 与 ULS 荷载 (kN)"""
        self.v_sls, self.nt_sls = v_sls, nt_sls
        self.v_uls, self.nt_uls = v_uls, nt_uls

    def set_plate_properties(self, t_p, f_up, a_e=None, threads_in_plane=True):
        """
        设置连接板物理参数
        
        Parameters
        ----------
        tp : 板厚 (mm)
        f_up : 板材抗拉强度 (MPa)
        a_e : 端距 (mm)，当构件板所受力的分量指向板边缘时应考虑该参数。默认为None
        threads_in_plane : 剪切面是否发生在螺纹处，默认为True
        """
        self.t_p = t_p
        self.f_up = f_up
        self.a_e = a_e
        self.threads_in_plane = threads_in_plane

    def slip_check(self):
        """
        正常使用极限状态 - 抗滑移校验 (AS4100 Clause 9.2.3)
        
        Return
        ----------   
        util,phi_Vsf = 利用比率，设计抗滑移力(kN)
        """
        # 考虑拉力对预拉力的折减 AS4100 Clause 9.2.3.3
        reduction = max(0.0, 1.0 - (self.nt_sls / (self.phi_bolt * self.P_ti)))
        # AS4100 Clause 9.2.3.1
        V_sf = self.mu * self.n_ei * self.P_ti * self.kh
        phi_Vsf = self.phi_bolt * V_sf * reduction
        util = self.v_sls / phi_Vsf if phi_Vsf > 0 else float('inf')
        return util, phi_Vsf

    def strength_check(self, k_r=1.0):
        """
        强度极限状态 - 螺栓本身强度校验 (AS4100 Clause 9.2)
        
        Parameters
        ----------
        k_r : 考虑螺栓搭接连接长度影响的折减系数，默认为1.0 (AS4100 TABLE 9.2.2.1)   
        
        Return
        ----------   
        util,phi_Vf,phi_Ntf = 利用比率，设计抗剪承载力(kN)，设计抗拉承载力(kN)     
        """
        mode = 'threads_in' if self.threads_in_plane else 'threads_out'
        k_rd = K_RD_TABLE[self.grade][mode]
        A_shear = self.Ac if self.threads_in_plane else self.Ao
        
        # 设计抗剪 φVf AS4100 Clause 9.2.2.1
        phi_Vf = self.phi_bolt * (0.62 * self.f_uf * k_rd * k_r * self.n_ei * A_shear) / 1000 # kN
        # 设计抗拉 φNtf AS4100 Clause 9.2.2.2
        phi_Ntf = self.phi_bolt * (self.Ac * self.f_uf) / 1000 # kN
        # 联合受力 AS4100 Clause 9.2.2.3
        util = (self.v_uls / phi_Vf)**2 + (self.nt_uls / phi_Ntf)**2
        return util, phi_Vf, phi_Ntf

    def bearing_check(self):
        """
        强度极限状态 - 板件承压校验 (AS4100 Clause 9.2.2.4)
        
        Return
        ----------   
        util,phi_Vp = 利用比率，设计板件承压承载力(kN)            
        """
        # 板件承压 AS4100 Clause 9.2.2.4
        V_p = 3.2 * self.size * self.t_p * self.f_up / 1000
        # 考虑端距影响 AS4100 Clause 9.2.2.4
        if self.a_e:
            V_p_end = (self.a_e * self.t_p * self.f_up) / 1000
            V_p = min(V_p, V_p_end)
        phi_Vp = self.phi_ply * V_p
        util = self.v_uls / phi_Vp if phi_Vp > 0 else float('inf')
        return util, phi_Vp
    

    def check_and_report(self, filename="Bolt_Report.txt"):
        """生成验算报告"""
        u_s, p_vsf = self.slip_check()
        u_b, p_vf, p_ntf = self.strength_check()
        u_p, p_vp = self.bearing_check()
        is_safe = True if max(u_s, u_b, u_p) <= 1.0 else False
        
        report = [
            "============================================================",
            "           AS 4100:2020 BOLT VERIFICATION REPORT            ",
            "============================================================",
            f" Bolt Specs: M{self.size} Grade {self.grade} ({self.n_ei} Shear Plane/s)",
            f" Materials:  f_uf={self.f_uf}MPa, f_up={self.f_up}MPa, tp={self.t_p}mm",
            f" Hole Type: {self.hole_type}",
            f" Conditions: mu={self.mu}, kh={self.kh} ({'Thread In' if self.threads_in_plane else 'Shank'})",
            "------------------------------------------------------------",
            f" 1. Slip (SLS - Cl 9.2.3):      Cap={p_vsf:.2f}kN, Util={u_s:.2%}",
            f" 2. Strength (ULS - Cl 9.2.2):    Util(Combined)={u_b:.2%}",
            f" 3. Bearing (ULS - Cl 9.2.2.4):   Cap={p_vp:.2f}kN, Util={u_p:.2%}",
            "------------------------------------------------------------",
            f" FINAL CONCLUSION:  {'PASS' if is_safe else 'FAIL'}",
            "============================================================"
        ]
        with open(filename, "w", encoding="utf-8") as f:
            f.write("\n".join(report))
        print(f"报告已保存至 {filename}")
        return is_safe
        

class AS4100BoltGroup:
    """螺栓群校核类：处理群锚效应与偏心荷载"""
    def __init__(self, bolt_template, coordinates, t_p, f_up):
        """
        初始化AS4100摩擦型高强螺栓群

        Parameters
        ----------        
        bolt_template : AS4100Bolt 实例 (作为规格模板)
        coordinates : 螺栓坐标列表 (mm) [(x1, y1), (x2, y2), ...]
        tp : 板厚 (mm)
        f_up : 板材抗拉强度 (MPa)        
        """
        self.bolt = bolt_template
        self.coords = coordinates
        self.n = len(coordinates)
        self.t_p = t_p
        self.f_up =f_up
        
        # 计算螺栓群形心 (Centroid)
        self.cx = sum(c[0] for c in coordinates) / self.n
        self.cy = sum(c[1] for c in coordinates) / self.n
        
        # 计算螺栓群极惯性矩 (Polar moment of inertia) Σ(r^2)
        self.sum_r2 = sum((c[0]-self.cx)**2 + (c[1]-self.cy)**2 for c in coordinates)
        
        # 螺栓群荷载初始化
        self.Vx_uls = self.Vy_uls = self.Mz_uls = self.Nt_uls = 0.0
        self.Vx_sls = self.Vy_sls = self.Mz_sls = self.Nt_sls = 0.0
        
        # 受力最大螺栓荷载初始化
        self.max_v_uls = self.individual_nt_uls = 0
        self.max_v_sls = self.individual_nt_sls = 0
        
        
    def set_loads(self,  Vx_sls, Vy_sls, Mz_sls, Nt_sls, Vx_uls, Vy_uls, Mz_uls, Nt_uls):
        """
        将群荷载分配至最不利螺栓 (AS4100 Clause 9.3)
        xyz采用右手法则
        
        Parameters
        ----------   
        Vx_uls : 沿螺栓群X向剪力 (kN) ULS
        Vy_uls : 沿螺栓群Y向剪力 (kN) ULS
        Mz_uls : 绕螺栓群形心的扭矩 (kN·m) ULS
        Nt_uls : 出螺栓群平面总拉力 (kN) ULS
        
        Vx_sls : 沿螺栓群X向剪力 (kN) SLS 
        Vy_sls : 沿螺栓群Y向剪力 (kN) SLS 
        Mz_sls : 绕螺栓群形心的扭矩 (kN·m) SLS 
        Nt_sls : 出螺栓群平面总拉力 (kN) SLS      
        Return
        ----------   
        max_v_uls,individual_nt_uls = 单个螺栓实际受到的最大剪力 (kN)，单个螺栓实际受到的拉力(kN)    ULS
        max_v_sls,individual_nt_sls = 单个螺栓实际受到的最大剪力 (kN)，单个螺栓实际受到的拉力(kN)    SLS        
        """
        self.Vx_uls, self.Vy_uls, self.Mz_uls, self.Nt_uls = Vx_uls, Vy_uls, Mz_uls, Nt_uls    
        self.Vx_sls, self.Vy_sls, self.Mz_sls, self.Nt_sls = Vx_sls, Vy_sls, Mz_sls, Nt_sls

        
        max_v_uls = max_v_sls = 0
        self.individual_nt_uls = self.Nt_uls / self.n
        self.individual_nt_sls = self.Nt_sls / self.n
        
        for x, y in self.coords:
            rx, ry = x - self.cx, y - self.cy
            
            # 1. 直接剪力
            vx_direct_uls = self.Vx_uls / self.n
            vy_direct_uls = self.Vy_uls / self.n
            vx_direct_sls = self.Vx_sls / self.n
            vy_direct_sls = self.Vy_sls / self.n            
            
            
            # 2. 扭转剪力 (V_torsion = M * r / Σr^2)
            if self.sum_r2 > 0:
                vx_torsion_uls = - self.Mz_uls * ry / self.sum_r2 * 1000
                vy_torsion_uls = self.Mz_uls * rx / self.sum_r2 * 1000
                vx_torsion_sls = - self.Mz_sls * ry / self.sum_r2 * 1000
                vy_torsion_sls = self.Mz_sls * rx / self.sum_r2 * 1000               
            else:
                vx_torsion_uls = vy_torsion_uls = vx_torsion_sls = vy_torsion_sls = 0
                
            # 3. 合剪力
            v_total_uls = math.sqrt((vx_direct_uls + vx_torsion_uls)**2 + (vy_direct_uls + vy_torsion_uls)**2)
            v_total_sls = math.sqrt((vx_direct_sls + vx_torsion_sls)**2 + (vy_direct_sls + vy_torsion_sls)**2)
            max_v_uls = max(max_v_uls, v_total_uls)
            max_v_sls = max(max_v_sls, v_total_sls)
        
        self.v_total_uls = v_total_uls
        self.v_total_sls = v_total_sls
        self.max_v_uls = max_v_uls
        self.max_v_sls = max_v_sls
            
        return self.max_v_uls,self.individual_nt_uls,self.max_v_sls,self.individual_nt_sls

    def check_and_report(self):
        """执行全组最不利螺栓校核"""
        self.bolt.set_loads(v_sls=self.max_v_sls, nt_sls=self.individual_nt_sls, v_uls=self.max_v_uls, nt_uls=self.individual_nt_uls)
        self.bolt.set_plate_properties(t_p=self.t_p, f_up=self.f_up)
        
        return self.bolt.check_and_report(filename="Bolt_Group_Report.txt")

class AS4100Fillet:
    def __init__(self,leg_size,electrode='E48/W50x',k_r=1.0,
                 weld_type='other fillet weld and incomplete penetration butt weld',
                 category='SP'):
        """
        初始化角焊缝
        
        Parameters
        ----------
        leg_size : 焊脚尺寸
        electrode : 电极，可选填。默认为 'E48/W50x'.
        k_r : 考虑搭接长度的折减系数，可选填。默认为 1.0.

        Returns
        -------
        None.

        """
        self.s = leg_size
        self.electrode = electrode
        self.f_uw = WELD_STRENGTH[electrode]
        self.phi_w = PHI_WELD[weld_type][category]
        self.k_r = k_r
        
        # 计算有效喉厚 (Effective throat thickness) - AS4100  Clause 9.7.2.1
        # 对于标准的 90° 角焊缝， t_t = s / sqrt(2)
        self.t_t = self.s / math.sqrt(2)
        
        # 荷载初始化
        self.vw_star = None
        
    def get_capacity_per_mm(self):
        """
        获取单位长度角焊缝的承载力 (kN/mm)

        Returns
        -------
        phi_vw : 单位长度角焊缝的承载力。

        """        
        # 0.6 是剪切转换系数
        v_w = 0.6 * self.f_uw * self.k_r * self.t_t / 1000 # kN/mm
        phi_vw = self.phi_w * v_w 
        return phi_vw
    
    def set_load(self,v_per_mm):
        self.vw_star = v_per_mm
        
    def check_and_report(self,filename="Fillet_Report.txt"):
        """
        校核单位长度角焊缝的受力 (kN/mm)

        Parameters
        ----------
        v_per_mm : 单位长度角焊缝的受力 (kN/mm)

        Returns
        -------
        util，phi_vw : 利用比率, 单位长度角焊缝的承载力。

        """
        phi_vw = self.get_capacity_per_mm()
        util = self.vw_star / self.get_capacity_per_mm()
        is_safe = True if util <= 1.0 else False
        report = [
            "============================================================",
            "           AS 4100:2020 FILLETWELD VERIFICATION REPORT            ",
            "============================================================",
            f" Fillet Weld: Leg Size {self.s}mm, Electrode {self.electrode}",
            f" Materials:  f_uw={self.f_uw}MPa",
            f" Conditions: k_r={self.k_r}",
            "------------------------------------------------------------",
            f" (ULS - Cl 9.6.3.10):      Cap={phi_vw:.2f}kN, Util={util:.2%}",
            "------------------------------------------------------------",
            f" FINAL CONCLUSION:  {'PASS' if is_safe else 'FAIL'}",
            "============================================================"
        ]
        with open(filename, "w", encoding="utf-8") as f:
            f.write("\n".join(report))
        print(f"报告已保存至 {filename}")        
        return is_safe
        


# -- 使用示例 --
if __name__ == "__main__":
    # 1. 定义螺栓规格 (M24, 8.8级, 标准孔)
    myBolt = AS4100Bolt(24, '8.8', hole_type='Standard')
    
    # 2. 定义坐标 (例如 2x2 阵列, 间距 100 mm)
    coords = [(0,0), (100,0), (0,100), (100,100)]
    
    # 3. 定义板件厚度和强度 (例如板厚 12 mm，强度 410 Mpa)
    t_p = 12
    f_up = 410
    
    # 4. 定义螺栓群荷载 (ULS 与 SLS)
    Vx_uls = 0 # kN
    Vy_uls = 10 # kN
    Mz_uls = 50 # kN·m
    Nt_uls = 40 # kN
    Vx_sls = Vx_uls / 1.5 # kN
    Vy_sls = Vy_uls / 1.5 # kN
    Mz_sls = Mz_uls / 1.5 # kN·m
    Nt_sls = Nt_uls / 1.5 # kN
    
    # 5. 实例化螺栓群并校核且生成报告
    myGroup = AS4100BoltGroup(myBolt, coords, t_p, f_up)
    [cx,cy] = [myGroup.cx,myGroup.cy] # 获取螺栓群形心
    [v_uls,nt_uls,v_sls,nt_sls] = myGroup.set_loads(Vx_sls, Vy_sls, Mz_sls, Nt_sls,Vx_uls, Vy_uls, Mz_uls, Nt_uls) #初始化荷载且获取最不利的单个螺栓荷载
    is_safe = myGroup.check_and_report() # 校核、生成报告，获取是否通过的结论
    
    
    
    # 1. 定义角焊缝
    myFillet = AS4100Fillet(8)
    
    # 2. 定义角焊缝荷载 (ULS)
    myFillet.set_load(10) # kN/mm
    
    # 3. 校核且生成报告
    is_safe = myFillet.check_and_report()
    