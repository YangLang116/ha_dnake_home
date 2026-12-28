"""测试用常量与示例数据（取自 192.168.1.5 实测结构）。"""
from __future__ import annotations

from custom_components.dnake_home.core.constant import DOMAIN

GATEWAY_IP = "192.168.1.5"
USERNAME = "admin"
PASSWORD = "123456"

ENTRY_DATA = {
    "gateway_ip": GATEWAY_IP,
    "auth_username": USERNAME,
    "auth_password": PASSWORD,
    "scan_interval": 10,
}

IOT_INFO = {
    "iot_device_name": "a_98037",
    "gw_iot_name": "g_359924",
    "sdk_version": "Z-GT-S01_V2.2.7_20241029",
}

# 名称用 ASCII，避免实体 ID 受中文 slug 规则影响
DEVICES = [
    {"na": "Living AC", "nm": 16385, "ch": 0, "ty": 16665},
    {"na": "Living Heater", "nm": 21, "ch": 3, "ty": 2048},
    {"na": "Fresh Air", "nm": 16389, "ch": 0, "ty": 16926},
    {"na": "Living Light", "nm": 300, "ch": 0, "ty": 256},
    {"na": "Living Cover", "nm": 301, "ch": 0, "ty": 514},
]

STATES = [
    {
        "devNo": 16385,
        "devCh": 0,
        "devType": 16665,
        "powerOn": 0,
        "mode": 2,
        "speed": 1,
        "tempDesire": 24,
        "tempIndoor": 14,
        "swing": 0,
    },
    {
        "devNo": 21,
        "devCh": 3,
        "devType": 2048,
        "powerOn": 1,
        "tempIndoor": 20,
        "tempDesire": 31,
        "panelLocked": 0,
        "errorCode": 0,
        "valve": 1,
        "highTempProtect": 40,
        "lowTempProtectEnable": 0,
    },
    {
        "devNo": 16389,
        "devCh": 0,
        "devType": 16926,
        "speed": 1,
        "powerOn": 1,
        "errorCode": 0,
        "mode": 0,
        "pm25": 12,
    },
    {"devNo": 300, "devCh": 0, "devType": 256, "state": 1},
    {"devNo": 301, "devCh": 0, "devType": 514, "level": 127},
]

__all__ = ["DOMAIN", "ENTRY_DATA", "IOT_INFO", "DEVICES", "STATES"]
