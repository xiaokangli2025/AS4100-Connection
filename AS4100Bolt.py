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
        mu : 摩擦系数，可选填。默认为0.35 (AS/NZS 5131)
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
        """
        生成验算报告
        
        Parameters
        ----------
        filename : 文件名
        
        Returns
        ----------
        is_safe : 是否安全         
        """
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
    
    @staticmethod
    def generate_matrix_layout(n_total,size,rows=None,cols=None,pitch_x=None,pitch_y=None):
        d = size
        px = pitch_x if pitch_x else 3.0 * d
        py = pitch_y if pitch_y else 3.0 *d 
        
        # 如果未指定行列，尝试生成最接近正方形的矩阵
        if rows is None and cols is None :
            cols = math.ceil(math.sqrt(n_total))
            rows = math.ceil(n_total / cols)
        elif rows and cols is None:
            cols = math.ceil(n_total / rows)
        elif cols and rows is None:
            rows = math.ceil(n_total /cols)
            
        coords = []
        for r in range(rows):
            for c in range(cols):
                if len(coords) < n_total:
                    # 以 (0,0) 为起始点生成
                    coords.append((c * px,r * py))
        return coords
    
    def check_geometry(self,edge_distance=None,filename="Bolt_Group_GeoCheck.txt"):
        """
        螺栓几何布置验算 (AS 4100 Clause 9.5)
        
        Parameters
        ----------
        edge_distance : 用户定义的最小边距 (mm)。若提供，将校验是否满足 1.75d
        
        Returns
        -------
        results : dict 包含校验结果和建议
        """        
        d = self.bolt.size
        min_pitch = 2.5 * d # AS 4100 9.5.1 & 9.2.2.4
        spacing_issues = []
        edge_issues = [] 
        
        # 1. 最小间距校验 （Pitch/Gauge）
        for i in range(self.n):
            for j in range(i + 1, self.n):
                p1, p2 = self.coords[i],self.coords[j]
                dist = math.sqrt((p1[0]-p2[0])**2 + (p1[1]-p2[1])**2)
                if dist < min_pitch:
                    spacing_issues.append(f"螺栓{i}与螺栓{j}间距{dist:.1f}mm < 最小 {min_pitch}mm (2.5d)")
                    
        # 2. 最大间距校验 (防止缝隙腐蚀/局部失稳 AS4100 Clause 14.3.3)
        max_limit = min(15 * self.t_p,200)
        for i in range(self.n):
            # 寻找最近邻居
            distances = [math.sqrt((self.coords[i][0]-c[0])**2 + (self.coords[i][1]-c[1])**2)
                         for j, c in enumerate(self.coords) if i != j]
            if distances and min(distances) > max_limit:
                spacing_issues.append(f"螺栓{i}过于孤立，间距>最大限制 {max_limit}mm")
        
        # 3. 最小与最大边距校验 (若客户提供了边缘坐标信息或直接数值)

        if edge_distance:
            min_edge = 1.75 * d # 最小边缘距离，这里保守取 1.75d_f 作为通用检查入口，具体取决于边缘类型。 (AS 4100 Clause 9.5.2 & 9.2.2.4)
            if edge_distance < min_edge:
                edge_issues.append(f"边距{edge_distance}mm < 最小 min{min_edge}mm (1.75d)")
                
            max_edge = min(12 * self.t_p, 150) # 最大边缘距离 (AS 4100 Clause 9.5.4)
            if edge_distance < max_edge:
                edge_issues.append(f"边距{edge_distance}mm > 最大 max{max_edge}mm (min(12t,150))")
            
        is_geom_safe = len(spacing_issues) == 0 and len(spacing_issues) == 0
        report = [
            "============================================================",
            "           AS 4100:2020 BOLT GROUP GEOMETRY CHECKLIST            ",
            "============================================================",
            f" Is Safe: {is_geom_safe}",
            "------------------------------------------------------------",
            f" Coordinates: {', '.join(str(coord) for coord in self.coords)}",
            f" Spacing Errors: {None if len(spacing_issues) == 0 else spacing_issues}",
            f" Edge Errors: {None if len(edge_issues) == 0 else edge_issues}",
            "============================================================"
        ]
        with open(filename, "w", encoding="utf-8") as f:
            f.write("\n".join(report))
        print(f"报告已保存至 {filename}")        
        return is_geom_safe    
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

    def check_and_report(self,filename="Bolt_Group_Report.txt"):
        """
        执行全组最不利螺栓校核
        
        Parameters
        ----------
        filename : 文件名
        
        Returns
        ----------
        is_safe : 是否安全          
        """
        self.bolt.set_loads(v_sls=self.max_v_sls, nt_sls=self.individual_nt_sls, v_uls=self.max_v_uls, nt_uls=self.individual_nt_uls)
        self.bolt.set_plate_properties(t_p=self.t_p, f_up=self.f_up)
        is_safe = self.bolt.check_and_report(filename=filename)

        return is_safe

class AS4100Fillet:
    def __init__(self,leg_size,electrode='A E50/W55x',k_r=1.0,
                 weld_type='other fillet weld and incomplete penetration butt weld',
                 category='SP'):
        """
        初始化角焊缝
        
        Parameters
        ----------
        leg_size : 焊脚尺寸
        electrode : 电极，可选填。默认为 'A E50/W55xx'.
        k_r : 考虑搭接长度的折减系数，可选填。默认为 1.0.
        """
        self.s = leg_size
        self.electrode = electrode
        self.f_uw = WELD_STRENGTH[electrode]
        self.k_r = k_r
        self.category = category # 'SP' 或 'GP'
        self.weld_type = weld_type
        
        type_dict = PHI_WELD.get(weld_type, PHI_WELD['other fillet weld and incomplete penetration butt weld'])
        self.phi_w = type_dict.get(category, 0.6) # 如果没找到，默认取最保守的 GP 值 0.6

        # 计算有效喉厚 (Effective throat thickness) - AS4100  Clause 9.7.2.1  
        self.t_t = self.s / math.sqrt(2) # 对于标准的 90° 角焊缝， t_t = s / sqrt(2)
        
        # 荷载初始化
        self.vw_star = None
        self.phi_vw = None
        
    def set_loads(self,v_per_mm):
        """
        初始化荷载

        Parameters
        ----------
        v_per_mm : 单位长度角焊缝的受力 (kN/mm)
        
        Returns
        ----------
        phi_vw : 单位长度角焊缝的承载力 (kN/mm)  (AS4100 Clause 9.6.3.10)
        """
        self.vw_star = v_per_mm
        v_w = 0.6 * self.f_uw * self.k_r * self.t_t / 1000 # kN/mm
        self.phi_vw = self.phi_w * v_w 
        return self.phi_vw
        
    def check_and_report(self,filename="Fillet_Report.txt"):
        """
        校核单位长度角焊缝的受力 (kN/mm) (AS4100 Clause 9.6.3.10)

        Parameters
        ----------
        v_per_mm : 单位长度角焊缝的受力 (kN/mm)

        Returns
        ----------
        util，phi_vw : 利用比率, 单位长度角焊缝的承载力(kN/mm)。

        """
        util = self.vw_star / self.phi_vw
        is_safe = True if util <= 1.0 else False
        report = [
            "============================================================",
            "           AS 4100:2020 FILLETWELD VERIFICATION REPORT            ",
            "============================================================",
            f" Fillet Weld: Leg Size {self.s}mm, Electrode {self.electrode}",
            f" Materials:  f_uw={self.f_uw}MPa",
            f" Conditions: k_r={self.k_r}",
            "------------------------------------------------------------",
            f" (ULS - Cl 9.6.3.10):      Cap={self.phi_vw:.2f}kN, Util={util:.2%}",
            "------------------------------------------------------------",
            f" FINAL CONCLUSION:  {'PASS' if is_safe else 'FAIL'}",
            "============================================================"
        ]
        with open(filename, "w", encoding="utf-8") as f:
            f.write("\n".join(report))
        print(f"报告已保存至 {filename}")        
        return is_safe

class AS4100FilletGroup:
    def __init__(self,weld_template,segments):
        """
        初始化焊缝群

        Parameters
        ----------
        weld_template : AS4100Fillet 实例 (提供强度参数)
        segments : 焊缝段列表, 格式为 [(x1, y1, x2, y2), ...] 单位 mm
        """
        self.weld = weld_template
        self.segments = segments
        
        # 1. 计算几何特性 (Area, Centroid, Inertia)
        # 焊接被简化为具有长度但厚度忽略不计的线单元。最终关注的是单位长度上的合力。
        self.total_length = 0
        sum_x_l = sum_y_l = 0
        
        for (x1,y1,x2,y2) in segments:
            length = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
            self.total_length += length
            sum_x_l += (x1 + x2) / 2 * length
            sum_y_l += (y1 + y2) / 2 * length
        
        # 形心坐标
        self.cx = sum_x_l / self.total_length
        self.cy = sum_y_l / self.total_length
        
        # 惯性矩计算 (相对于形心)
        self.Ix = self.Iy = 0
        for (x1,y1,x2,y2) in segments:
            L = math.sqrt((x2 -x1)**2 + (y2 - y1)**2)
            xm, ym = (x1 + x2) /2 - self.cx, (y1 + y2) / 2 -self.cy
            dx, dy = x2 - x1, y2 - y1
            
            # 自身惯性矩 + 移轴补偿
            self.Ix += (L * dy**2) / 12 + L * ym**2
            self.Iy += (L * dx**2) / 12 + L * xm**2
            
        self.Jw = self.Ix + self.Iy # 极惯性矩
        
        # 初始化荷载
        self.Vx = None # kN
        self.Vy = None # kN
        self.mz = None # kN/mm
        self.max_v_w = None # kN/mm
    
    def set_loads(self,Vx,Vy,Mz):
        """
        初始化荷载
        xyz采用右手法则
        
        Parameters
        ----------
        Vx : 焊缝群X向剪力 (kN)
        Vy : 焊缝群Y向剪力 (kN)
        Mz : 绕焊缝群的扭矩 (kN·m) 
        
        Returns
        ----------
        max_v_w : 焊缝群最大受力点所受的单位长度剪力 (kN/mm) 
        """
        self.Vx = Vx
        self.Vy = Vy
        self.Mz = Mz
        
        max_v_w = 0
        # 遍历所有端点寻找最大受力点
        endpoints = []
        for s in self.segments:
            endpoints.extend([(s[0],s[1]),(s[2],s[3])])
            
        for x,y in endpoints:
            rx, ry = x - self.cx, y - self.cy
            
            # 直接剪力分量 (kN/mm)
            f_vx = self.Vx / self.total_length
            f_vy = self.Vy / self.total_length
            
            # 扭转引起的剪力分量 (f = M*r / J)
            # 1000用于 kN·m 转 kN·mm
            f_tx = - (self.Mz * 1000) * ry / self.Jw if self.Jw > 0 else 0
            f_ty = (self.Mz * 1000) * rx / self.Jw if self.Jw > 0 else 0
            
            # 矢量合力
            v_resultant = math.sqrt((f_vx + f_tx)**2 + (f_vy + f_ty)**2)
            max_v_w = max(max_v_w,v_resultant)
        
        self.max_v_w = max_v_w
            
        return self.max_v_w        
        
    
    def check_and_report(self,filename="Weld_Group_Report.txt"):
        """
        执行校核并生成报告
        
        Parameters
        ----------
        filename : 文件名
        
        Returns
        ----------
        is_safe : 是否安全  
        """
        self.weld.set_loads(self.max_v_w)
        
        # 借用 weld 实例的 check_and_report 但自定义标题
        is_safe = self.weld.check_and_report(filename=filename)
        return is_safe

# -- 使用示例 --
if __name__ == "__main__":
    
    """螺栓群验算"""
    # 1. 定义螺栓规格 (M24, 8.8级, 标准孔)
    bolt_size = 24
    myBolt = AS4100Bolt(bolt_size, '8.8', hole_type='Standard')
    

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
    # 自动生成螺栓排布
    auto_coords = AS4100BoltGroup.generate_matrix_layout(n_total=6, size=bolt_size)
    myGroup = AS4100BoltGroup(myBolt, auto_coords, t_p, f_up)  


    geo_check = myGroup.check_geometry()
    [bolt_cx,bolt_cy] = [myGroup.cx,myGroup.cy] # 获取螺栓群形心
    [v_uls,nt_uls,v_sls,nt_sls] = myGroup.set_loads(Vx_sls, Vy_sls, Mz_sls, Nt_sls,Vx_uls, Vy_uls, Mz_uls, Nt_uls) #初始化荷载且获取最不利的单个螺栓荷载
    is_safe = myGroup.check_and_report(filename="Bolt_Group_Report.txt") # 校核、生成报告，获取是否通过的结论
    
    
    
    """单条焊缝验算""" 
    # 1. 定义角焊缝
    myFillet = AS4100Fillet(8)
    
    # 2. 定义角焊缝荷载 (ULS)
    myFillet.set_loads(10) # kN/mm
    
    # 3. 校核且生成报告
    is_safe = myFillet.check_and_report()
    
    
    
    """焊缝群验算"""
    # 6. 焊缝群校验示例 (假设一个 100x200 的 [ 型焊缝)
    # 焊缝段: (x1, y1, x2, y2)
    weld_segs = [
        (0, 0, 0, 200),    # 左侧竖缝
        (0, 200, 100, 200),# 顶部横缝
        (0, 0, 100, 0)     # 底部横缝
    ]
    
    # 实例化 6mm E48 级焊缝
    myWeldTemplate = AS4100Fillet(leg_size=6, electrode='A E50/W55x')
    
    # 实例化焊缝群
    myFilletGroup = AS4100FilletGroup(myWeldTemplate, weld_segs)
    [fillet_cx,fillet_cy] = [myFilletGroup.cx,myFilletGroup.cy]
    max_stress = myFilletGroup.set_loads(Vx=10, Vy=50, Mz=5)
    
    # 输入荷载: Vx=10kN, Vy=50kN, Mz=5kN·m
    is_safe_weld= myFilletGroup.check_and_report()
    
    print(f"焊缝群最大单位受力: {max_stress:.4f} kN/mm")