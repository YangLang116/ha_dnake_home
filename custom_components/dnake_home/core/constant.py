from enum import Enum

TITLE = "Dnake Home"
DOMAIN = "dnake_home"
MANUFACTURER = "Dnake"


class Action(Enum):
    # 获取单设备状态
    ReadDev = "readDev"
    # 获取所有设备状态
    ReadAllDevState = "readAllDevState"
    # 控制设备
    CtrlDev = "ctrlDev"


class Cmd(Enum):
    # 灯.etc
    On = "on"
    Off = "off"
    # 窗帘.etc
    Stop = "stop"
    Level = "level"
    # 空调
    AirCondition = "airCondition"
    # 新风
    AirFresh = "airFresh"
    # 地暖
    AirHeater = "airHeater"


class Power(Enum):
    On = "powerOn"
    Off = "powerOff"


# 设备类型（ty）：来自网关 /smart/speDev.info 与 readAllDevState 的实测值
DEV_TYPE_LIGHT = 256            # 灯光
DEV_TYPE_COVER = 514            # 窗帘
DEV_TYPE_AIR_CONDITION = 16665  # 空调
DEV_TYPE_AIR_FRESH = 16926      # 新风
DEV_TYPE_AIR_HEATER = 2048      # 地暖


