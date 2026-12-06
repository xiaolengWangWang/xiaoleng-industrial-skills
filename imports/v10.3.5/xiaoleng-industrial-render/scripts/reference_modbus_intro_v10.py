#!/usr/bin/env python3
"""MB01: reusable scenes for industrial devices, sequential transactions and data areas."""
import v10_engine as v10

EPISODES=[{
    'num':1,'code':'MB01','slug':'MB01_modbus_intro_v10_3_5','title':'01 Modbus 工业通信基础',
    'cover_l1':'Modbus 基础','cover_l2':'轮询与四大数据区','cover_sub':'开放协议 · 顺序轮询 · 1位与16位',
    'cover_mascot':'mascot_09.png','next_preview':'常用功能码：读写操作怎么选？',
    'scenes':[
        {'mode':'device_showcase','caption':'Modbus 是开放的工业通信协议，PLC、仪表和变频器按统一规则交换数据。',
         'cfg':{'title':'Modbus：开放规范连接工业设备','mascot':'mascot_09.png','summary':'统一应用层通信规则 · 设备支持情况以手册为准','devices':[
             {'kind':'plc','label':'PLC','role':'采集与控制'}, {'kind':'heat_meter','label':'热量表','role':'计量数据'}, {'kind':'vfd','label':'变频器','role':'运行参数'}]}},
        {'mode':'sequential_polling','caption':'串行 Modbus 由主站按站号轮询，从站响应，若未应答则等待超时，再轮询下一站。',
         'cfg':{'title':'串行 Modbus：单主站顺序轮询','mascot':'mascot_13.png','master_kind':'gateway','master_label':'主站采集网关','stations':[
             {'id':1,'kind':'heat_meter','label':'热量表','outcome':'response'}, {'id':2,'kind':'temp_sensor','label':'温度仪表','outcome':'timeout'}, {'id':3,'kind':'vfd','label':'变频器','outcome':'response'}]}},
        {'mode':'register_matrix','caption':'线圈和离散输入是单个位，两类寄存器是十六位。线圈和保持寄存器可读写，另两区只读。',
         'cfg':{'title':'四大逻辑数据区：位宽与读写权限','mascot':'mascot_08.png','entries':[
             {'area':'coil','operation':'write','fc':5,'before':0,'after':1,'example':'示例：水泵启停命令'},
             {'area':'discrete_input','operation':'read','fc':2,'before':0,'after':1,'example':'示例：读取变化后的运行反馈'},
             {'area':'input_register','operation':'read','fc':4,'before':240,'after':265,'example':'示例：读取变化后的测量值'},
             {'area':'holding_register','operation':'write','fc':6,'before':100,'after':200,'example':'示例：写入设定值'}]}},
        {'mode':'audible_outro','caption':'关注小冷，下集讲功能码！'}]}]
KW_AMBER=['Modbus','PLC','十六位','小冷']
KW_CYAN=['轮询','线圈','离散输入','输入寄存器','保持寄存器','超时']
if __name__=='__main__':
    v10.run_series_cli('Modbus','xiaoleng_modbus_intro_v10_3_5',EPISODES,KW_AMBER,KW_CYAN,total_eps=18)
