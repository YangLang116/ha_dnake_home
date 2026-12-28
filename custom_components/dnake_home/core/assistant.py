"""Dnake 网关 HTTP 客户端。

协议要点（实测）：
- GET  /smart/iot.info     -> 网关与 IoT 设备标识，后续报文需要 fromDev/toDev
- GET  /smart/speDev.info  -> 设备清单（不含状态）
- POST /route.cgi?api=request -> 统一指令通道，data 中必须带 uuid
"""
from __future__ import annotations

import logging
from typing import Any

import requests

from .constant import Action, Cmd, Power
from .utils import encode_auth, get_uuid

_LOGGER = logging.getLogger(__name__)

REQUEST_TIMEOUT = 8  # 秒；避免网关无响应时长期占用 executor 线程


class DnakeError(Exception):
    """与网关通信失败，或网关返回了非成功结果。"""


class DnakeUnsupportedError(DnakeError):
    """网关拒绝指令（result="no"），通常表示设备不支持该参数。"""


class DnakeClient:
    """单个网关的客户端。每次配置条目（config entry）一个实例。"""

    def __init__(
        self,
        gateway_ip: str,
        auth_name: str,
        auth_psw: str,
        timeout: int = REQUEST_TIMEOUT,
    ) -> None:
        self._base_url = f"http://{gateway_ip}"
        self._timeout = timeout
        self.from_device: str | None = None
        self.to_device: str | None = None
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Basic {encode_auth(auth_name, auth_psw)}",
            }
        )

    def close(self) -> None:
        """释放底层连接池。"""
        self._session.close()

    # ------------------------------------------------------------------ 传输层
    def _get(self, path: str) -> dict[str, Any]:
        try:
            resp = self._session.get(f"{self._base_url}{path}", timeout=self._timeout)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as err:
            raise DnakeError(f"GET {path} 失败: {err}") from err

    def _post(self, data: dict[str, Any]) -> dict[str, Any]:
        payload = dict(data)
        payload["uuid"] = get_uuid()  # 网关要求每条指令都带 uuid
        try:
            resp = self._session.post(
                f"{self._base_url}/route.cgi?api=request",
                json={
                    "fromDev": self.from_device,
                    "toDev": self.to_device,
                    "data": payload,
                },
                timeout=self._timeout,
            )
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as err:
            raise DnakeError(f"POST {data} 失败: {err}") from err

    # ------------------------------------------------------------------ 查询
    def query_iot_info(self) -> dict[str, str | None]:
        """查询网关 IoT 标识。"""
        info = self._get("/smart/iot.info")
        return {
            "iot_device_name": info.get("iotDeviceName"),
            "gw_iot_name": info.get("gwIotName"),
            "sdk_version": info.get("sdkVersion"),
        }

    def query_device_list(self) -> list[dict[str, Any]]:
        """查询设备清单。"""
        devices = self._get("/smart/speDev.info").get("dl")
        if not isinstance(devices, list):
            raise DnakeError("speDev.info 未返回设备列表")
        return devices

    def read_dev_state(self, dev_no: int, dev_ch: int) -> dict[str, Any]:
        """读取单个设备的实时状态。"""
        resp = self._post(
            {"action": Action.ReadDev.value, "devNo": dev_no, "devCh": dev_ch}
        )
        if resp.get("result") != "ok":
            raise DnakeError(f"readDev 失败: devNo={dev_no} devCh={dev_ch} resp={resp}")
        return resp

    def read_all_dev_state(self) -> list[dict[str, Any]]:
        """读取全部设备状态。"""
        resp = self._post({"action": Action.ReadAllDevState.value})
        dev_list = resp.get("devList")
        if resp.get("result") != "ok" or not isinstance(dev_list, list):
            raise DnakeError(f"readAllDevState 失败: {resp}")
        return dev_list

    # ------------------------------------------------------------------ 控制
    def _ctrl(self, cmd: Cmd, dev_no: int, dev_ch: int, **kwargs: Any) -> None:
        resp = self._post(
            {
                "action": Action.CtrlDev.value,
                "cmd": cmd.value,
                "devNo": dev_no,
                "devCh": dev_ch,
                **kwargs,
            }
        )
        result = resp.get("result")
        if result == "ok":
            return
        detail = (
            f"ctrlDev 失败: cmd={cmd.value} devNo={dev_no} devCh={dev_ch} "
            f"kwargs={kwargs} resp={resp}"
        )
        if result == "no":
            raise DnakeUnsupportedError(detail)
        raise DnakeError(detail)

    def turn_to(self, dev_no: int, dev_ch: int, is_open: bool) -> None:
        self._ctrl(Cmd.On if is_open else Cmd.Off, dev_no, dev_ch)

    def stop(self, dev_no: int, dev_ch: int) -> None:
        self._ctrl(Cmd.Stop, dev_no, dev_ch)

    def set_level(self, dev_no: int, dev_ch: int, level: int) -> None:
        self._ctrl(Cmd.Level, dev_no, dev_ch, level=level)

    # 空调
    def set_air_condition_power(self, dev_no: int, dev_ch: int, is_open: bool) -> None:
        self._ctrl(Cmd.AirCondition, dev_no, dev_ch, oper=(Power.On if is_open else Power.Off).value)

    def set_air_condition_temperature(self, dev_no: int, dev_ch: int, temp: int) -> None:
        self._ctrl(Cmd.AirCondition, dev_no, dev_ch, oper="setTemp", param=temp)

    def set_air_condition_hvac_mode(self, dev_no: int, dev_ch: int, mode: int) -> None:
        self._ctrl(Cmd.AirCondition, dev_no, dev_ch, oper="setMode", param=mode)

    def set_air_condition_fan_mode(self, dev_no: int, dev_ch: int, mode: int) -> None:
        self._ctrl(Cmd.AirCondition, dev_no, dev_ch, oper="setFlow", param=mode)

    def set_air_condition_swing_mode(self, dev_no: int, dev_ch: int, mode: int) -> None:
        self._ctrl(Cmd.AirCondition, dev_no, dev_ch, oper="setSwing", param=mode)

    # 新风
    def set_air_fresh_power(self, dev_no: int, dev_ch: int, is_open: bool) -> None:
        self._ctrl(Cmd.AirFresh, dev_no, dev_ch, oper=(Power.On if is_open else Power.Off).value)

    def set_air_fresh_speed(self, dev_no: int, dev_ch: int, speed: int) -> None:
        self._ctrl(Cmd.AirFresh, dev_no, dev_ch, oper="setFlow", param=speed)

    # 地暖
    def set_air_heater_power(self, dev_no: int, dev_ch: int, is_open: bool) -> None:
        self._ctrl(Cmd.AirHeater, dev_no, dev_ch, oper=(Power.On if is_open else Power.Off).value)

    def set_air_heater_temperature(self, dev_no: int, dev_ch: int, temp: int) -> None:
        self._ctrl(Cmd.AirHeater, dev_no, dev_ch, oper="setTemp", param=temp)
