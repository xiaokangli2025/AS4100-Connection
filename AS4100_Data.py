# -*- coding: utf-8 -*-
"""
AS 4100:2020 规范参数数据库

Created on Tue Jan 27 17:04:58 2026

@author: xiaokangli
"""
# 注意：不同版本规范取值不同，应核查！

# 抗力系数 phi (Capacity Factor) - 来源：AS 4100 Table 3.4
PHI_BOLT = 0.8    # 螺栓受剪、受拉、螺栓群
PHI_PLY = 0.9     # 板件承压 (ply in bearing)
PHI_WELD = {
    'complete penetration butt weld':{'SP':0.9,'GP':0.6},
    'longitudinal fillet weld in RHS (t < 3 mm)':{'SP':0.7,'GP':None},
    'other fillet weld and incomplete penetration butt weld':{'SP':0.8,'GP':0.6},
    'plug or slot weld':{'SP':0.8,'GP':0.6},
    'weld group':{'SP':0.8,'GP':0.6}
    }    # 焊缝 (SP:车间焊，GP：现场焊) RHS:空心矩形管


# 螺栓几何数据 - 来源：ISO 898-1 / AS 1252
BOLT_GEOMETRY = {
    16: {'Ac': 157, 'Ao': 201}, 
    20: {'Ac': 245, 'Ao': 314},
    24: {'Ac': 353, 'Ao': 452},
    30: {'Ac': 561, 'Ao': 707},
    36: {'Ac': 817, 'Ao': 1018},
    }

# 最小预拉力 Pti (kN) - 来源：AS 4100 Table 15.2.2.2
PRE_TENSION = {
    '8.8':  {16: 95, 20: 145, 24: 210, 30: 335, 36: 490},
    '10.9': {16: 130, 20: 205, 24: 295, 30: 465, 36: 680}
    }

# 螺栓最小抗拉强度 f_uf (MPa) - 来源：AS 4100 Table 9.2.1
TENSILE_STRENGTH = {
    '8.8': 830,
    '10.9': 1040
    }

# 孔型系数 kh - 来源：AS 4100 Clause 9.2.3.1 & 14.3.2
HOLE_FACTORS = {
    'Standard': 1.0,      # 标准圆孔
    'Short_slotted': 0.85, # 短槽孔
    'Oversized': 0.85,     # 扩圆孔
    'Long_slotted': 0.70   # 长槽孔
    }

# 10.9级螺栓延性折减系数 k_rd - 来源：AS 4100 Clause 9.2.2.1
K_RD_TABLE = {
    '8.8':  {'threads_in': 1.0,  'threads_out': 1.0},
    '10.9': {'threads_in': 0.83, 'threads_out': 1.0}
    }

# # 螺栓布置几何限制 - 来源：AS 4100 Clause 9.5
# GEOMETRY_LIMITS = {
#     'min_pitch_factor': 2.5,  # 最小中心间距 2.5d_f (AS 4100 Clause 9.5.1 & 9.2.2.4)
#     'min_edge_factor': 1.75, # 最小边缘距离，这里保守取 1.75d_f 作为通用检查入口，具体取决于边缘类型。 (AS 4100 Clause 9.5.2 & 9.2.2.4)
#     'max_pitch_factor': 15, # 最大中心间距不超过 15t_p 或 200mm (AS 4100 Clause 9.5.3)
#     'max_edge_factor': 12, # 最大边缘距离不超过 12t_p 或 150mm (AS 4100 Clause 9.5.4)
# }


# 焊缝强度等级 f_uw (MPa) - 来源：AS 4100 Table 9.6.3.10 (A)
# 常用电极型号对应的最小抗拉强度
WELD_STRENGTH = {
    'A E35/W40x': 430,
    'A E42/W50x': 490,
    'A E50/W55x': 550
}





# 角焊缝



# # 小于15mm的角焊缝焊脚尺寸推荐采用：[3,4,5,6,8,10,12]
# # 不同板厚应采用的最小焊脚尺寸： 
# a = {
#      't <= 7':3,
#      '7 < t <= 10':4,
#      '10 < t <= 15':5,
#      't > 15':6
#      }

# # 不同板厚应采用的最大焊脚尺寸： 
# b = {
#      't < 6':'t',
#      '6 >= t':'t-1',
#      }