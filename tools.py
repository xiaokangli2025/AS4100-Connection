# -*- coding: utf-8 -*-
"""
Created on Wed Feb  4 18:08:17 2026

@author: xiaokangli
"""

tools = [
    {
     "type": "function",
     "function": {
         "name":"check_blot_connection",
         "description":"执行AS4100螺栓连接验算",
         "parameters":{
             "type":"object",
             "properties":{
                 "bolt_size":{
                     "type":"integer",
                     "enum":[16,20,24,30,36]},
                 "load_v":{
                     "type":"number",
                     "description":"剪力(kN)"}
                 }
             }
         }
     }
    ]